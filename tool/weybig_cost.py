"""Weybig Developer AWS cost and usage, measured (staff only: needs the AWS profile).

    python tool/weybig.py cost            # this month so far
    python tool/weybig.py cost --month 2026-12

Two views, so nothing is hidden by the free tier:
  * bill      - what AWS charges for resources tagged project=weybig-developer
                (Cost Explorer, cached 6 hours: each uncached call costs AWS $0.01);
  * usage     - what the platform actually used (CloudWatch and the table's own counters)
                and what it would cost at list price with no free tier.
Prices: AWS price list for ap-south-1, read 12 December 2026.
"""
import calendar
from datetime import datetime, timedelta, timezone
import json
import os
import time

import weybig_client

ACCOUNT = os.environ.get("WEYBIG_AWS_ACCOUNT", "")  # kept off the public repo
FUNCTION = "weybig-developer-api"
TABLE = "weybig-developer"
BUDGET = "weybig-developer-monthly"
INR_PER_USD = 88  # planning rate; not live
PRICES = {  # USD, ap-south-1, AWS price list read 12-Dec-2026
    "lambda_request": 0.20 / 1e6,
    "lambda_gb_second": 0.0000166667,
    "ddb_wcu_hour": 0.00074,
    "ddb_rcu_hour": 0.000148,
    "ddb_free_units": 25,
    "logs_gb": 0.67,
    "ses_email": 0.16 / 1000,
    "alarm": 0.10,
}
CACHE_HOURS = 6


def _session():
    import boto3
    session = boto3.Session(profile_name="default", region_name="ap-south-1")
    if not ACCOUNT:
        raise weybig_client.ClientError("Set WEYBIG_AWS_ACCOUNT to the Weybig AWS account number first.")
    if session.client("sts").get_caller_identity()["Account"] != ACCOUNT:
        raise weybig_client.ClientError(f"The AWS profile is not account {ACCOUNT}.")
    return session


def _bill(session, start, end):
    cache_name = f"cost_cache_{start}.json"
    cached = weybig_client._read(cache_name)
    if cached and time.time() - cached["at"] < CACHE_HOURS * 3600:
        return cached["bill"]
    ce = session.client("ce", region_name="us-east-1")
    result = ce.get_cost_and_usage(
        TimePeriod={"Start": start, "End": end}, Granularity="MONTHLY", Metrics=["UnblendedCost"],
        Filter={"Tags": {"Key": "project", "Values": ["weybig-developer"]}},
        GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}])
    rows = {}
    for period in result["ResultsByTime"]:
        for g in period["Groups"]:
            rows[g["Keys"][0]] = rows.get(g["Keys"][0], 0) + float(g["Metrics"]["UnblendedCost"]["Amount"])
    bill = {"by_service_usd": {k: round(v, 4) for k, v in rows.items()}, "total_usd": round(sum(rows.values()), 4)}
    weybig_client._write(cache_name, {"at": time.time(), "bill": bill})
    return bill


def _metric(cw, namespace, name, dims, stat, start, end):
    result = cw.get_metric_statistics(Namespace=namespace, MetricName=name, Dimensions=dims, StartTime=start,
                                      EndTime=end, Period=86400, Statistics=[stat])
    return sum(p[stat] for p in result["Datapoints"])


def report(month=None):
    now = datetime.now(timezone.utc)
    year, mon = (int(x) for x in (month or now.strftime("%Y-%m")).split("-"))
    start = datetime(year, mon, 1, tzinfo=timezone.utc)
    last = calendar.monthrange(year, mon)[1]
    end = min(now, datetime(year, mon, last, tzinfo=timezone.utc) + timedelta(days=1))
    session = _session()
    cw = session.client("cloudwatch")
    fn = [{"Name": "FunctionName", "Value": FUNCTION}]
    table = [{"Name": "TableName", "Value": TABLE}]
    requests = _metric(cw, "AWS/Lambda", "Invocations", fn, "Sum", start, end)
    duration_ms = _metric(cw, "AWS/Lambda", "Duration", fn, "Sum", start, end)
    errors = _metric(cw, "AWS/Lambda", "Errors", fn, "Sum", start, end)
    throttles = _metric(cw, "AWS/Lambda", "Throttles", fn, "Sum", start, end)
    writes = _metric(cw, "AWS/DynamoDB", "ConsumedWriteCapacityUnits", table, "Sum", start, end)
    reads = _metric(cw, "AWS/DynamoDB", "ConsumedReadCapacityUnits", table, "Sum", start, end)
    write_throttles = _metric(cw, "AWS/DynamoDB", "WriteThrottleEvents", table, "Sum", start, end)
    lam = session.client("lambda")
    memory_gb = lam.get_function_configuration(FunctionName=FUNCTION)["MemorySize"] / 1024
    logs = session.client("logs").describe_log_groups(logGroupNamePrefix=f"/aws/lambda/{FUNCTION}")["logGroups"]
    log_gb = sum(g.get("storedBytes", 0) for g in logs) / 1e9
    ddb = session.client("dynamodb").describe_table(TableName=TABLE)["Table"]
    units = ddb["ProvisionedThroughput"]
    counts = {}
    item = session.client("dynamodb").get_item(TableName=TABLE, Key={"pk": {"S": f"STATS#{year:04d}-{mon:02d}"},
                                                                     "sk": {"S": "COUNTS"}}).get("Item", {})
    for k, v in item.items():
        if "N" in v:
            counts[k] = int(v["N"])
    hours = (end - start).total_seconds() / 3600
    # Capacity is charged from when the table exists, not from the start of the month.
    table_hours = (end - max(start, ddb["CreationDateTime"])).total_seconds() / 3600
    gb_seconds = duration_ms / 1000 * memory_gb
    list_price = {
        "lambda_requests": requests * PRICES["lambda_request"],
        "lambda_compute": gb_seconds * PRICES["lambda_gb_second"],
        "database_capacity": max(table_hours, 0) * (units["WriteCapacityUnits"] * PRICES["ddb_wcu_hour"]
                                      + units["ReadCapacityUnits"] * PRICES["ddb_rcu_hour"]),
        "logs": log_gb * PRICES["logs_gb"],
        "alarms": 5 * PRICES["alarm"] * hours / (24 * last),
        "emails_if_sent_by_ses": counts.get("emails_sent", 0) * PRICES["ses_email"],
    }
    list_total = sum(list_price.values())
    try:
        bill = _bill(session, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
    except Exception as error:  # noqa: BLE001 - the tag can take up to a day to appear in billing
        bill = {"note": f"Not available yet: {str(error)[:160]}"}
    try:
        b = session.client("budgets", region_name="us-east-1").describe_budget(AccountId=ACCOUNT, BudgetName=BUDGET)
        spend = b["Budget"].get("CalculatedSpend", {})
        budget = {"limit_usd": float(b["Budget"]["BudgetLimit"]["Amount"]),
                  "actual_usd": float(spend.get("ActualSpend", {}).get("Amount", 0)),
                  "forecast_usd": float(spend.get("ForecastedSpend", {}).get("Amount", 0))}
    except Exception as error:  # noqa: BLE001
        budget = {"note": f"Not available: {str(error)[:160]}"}
    return {
        "month": f"{year:04d}-{mon:02d}",
        "measured_to": end.strftime("%Y-%m-%d %H:%M UTC"),
        "aws_bill_for_this_platform": bill,
        "budget": budget,
        "usage": {
            "api_requests": int(requests), "failed_requests": int(errors), "refused_at_limit": int(throttles),
            "compute_gb_seconds": round(gb_seconds, 2),
            "database_write_units": int(writes), "database_read_units": int(reads),
            "database_saves_waited": int(write_throttles),
            "database_capacity": {"write": units["WriteCapacityUnits"], "read": units["ReadCapacityUnits"],
                                  "free_per_account": PRICES["ddb_free_units"]},
            "logs_stored_gb": round(log_gb, 4),
            **counts,
        },
        "list_price_without_free_tier_usd": {k: round(v, 4) for k, v in list_price.items()},
        "list_price_total": {"usd": round(list_total, 2), "inr_approx": round(list_total * INR_PER_USD)},
        "notes": [
            "The AWS bill above is what is charged. The list price shows the value used, before free tiers.",
            "Database capacity stays inside the account's free 25 + 25 units while other tables are on-demand.",
            "Sign-in emails go through Brevo (free up to 300 a day); the SES line shows the cost if moved to SES.",
            f"INR uses a planning rate of {INR_PER_USD} per USD.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
