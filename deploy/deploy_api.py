"""Deploy the Weybig Developer web API to AWS Lambda with a public function URL.

    python deploy/deploy_api.py          # create or update, then print the live address

The Weybig AWS account (set WEYBIG_AWS_ACCOUNT; the account that also runs the event sign-ups),
region ap-south-1. Function weybig-developer-api, tagged project=weybig-developer.
Also creates, if missing (all tagged project=weybig-developer so the bill shows this platform alone):
  * table weybig-developer: fixed 20 read + 20 write units, inside the account's free 25 + 25
    (the account design (kept privately) section 6), expiry on `expires`, point-in-time backup;
  * budget weybig-developer-monthly: monthly limit in USD, alerts at 50/80/100% and
    forecast 100%, to the same email as the ekko-monthly-guard budget;
  * SNS topic weybig-developer-alarms (email, confirmed once by the account owner) and 5 alarms:
    errors, throttles, a daily request ceiling, database read and write throttling.
Sign-in email uses the same Brevo sender as the event sign-ups; the key is copied from that
function's settings inside AWS and never printed.
"""
import io
import json
import os
from pathlib import Path
import time
import zipfile

import boto3

ACCOUNT = os.environ.get("WEYBIG_AWS_ACCOUNT", "")  # kept off the public repo
NAME = "weybig-developer-api"
ROLE = NAME + "-role"
TAGS = {"project": "weybig-developer"}
MAX_AT_ONCE = 5
TABLE = "weybig-developer"
CAPACITY = 20
BUDGET = "weybig-developer-monthly"
BUDGET_USD = "10"
TOPIC = "weybig-developer-alarms"
SIGNUP_FUNCTION = "scouter-waitlist"
SIGNUP_TABLE = "scouter-waitlist"
DAILY_REQUEST_CEILING = 200000
ROOT = Path(__file__).resolve().parent.parent


def package():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "tool" / "weybig_api.py", "weybig_api.py")
        z.write(ROOT / "tool" / "weybig_catalog.py", "weybig_catalog.py")
        z.write(ROOT / "tool" / "weybig_accounts.py", "weybig_accounts.py")
        z.write(ROOT / "assets" / "catalog.json", "catalog.json")
    return buffer.getvalue()


def role_arn(iam):
    try:
        return iam.get_role(RoleName=ROLE)["Role"]["Arn"]
    except iam.exceptions.NoSuchEntityException:
        trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRole",
                 "Principal": {"Service": "lambda.amazonaws.com"}}]}
        arn = iam.create_role(RoleName=ROLE, AssumeRolePolicyDocument=json.dumps(trust),
                              Tags=[{"Key": k, "Value": v} for k, v in TAGS.items()])["Role"]["Arn"]
        iam.attach_role_policy(RoleName=ROLE,
                               PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
        time.sleep(12)  # a new role takes a few seconds before Lambda can use it
        return arn


def ensure_table(session):
    ddb = session.client("dynamodb")
    try:
        ddb.describe_table(TableName=TABLE)
        return
    except ddb.exceptions.ResourceNotFoundException:
        pass
    ddb.create_table(TableName=TABLE, BillingMode="PROVISIONED",
                     AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"},
                                           {"AttributeName": "sk", "AttributeType": "S"}],
                     KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"},
                                {"AttributeName": "sk", "KeyType": "RANGE"}],
                     ProvisionedThroughput={"ReadCapacityUnits": CAPACITY, "WriteCapacityUnits": CAPACITY},
                     Tags=[{"Key": k, "Value": v} for k, v in TAGS.items()])
    ddb.get_waiter("table_exists").wait(TableName=TABLE)
    ddb.update_time_to_live(TableName=TABLE, TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires"})
    ddb.update_continuous_backups(TableName=TABLE, PointInTimeRecoverySpecification={
        "PointInTimeRecoveryEnabled": True})
    print("created table", TABLE)


def table_policy(session, account):
    session.client("iam").put_role_policy(RoleName=ROLE, PolicyName="weybig-developer-table", PolicyDocument=json.dumps({
        "Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": [
            "dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:DeleteItem", "dynamodb:Query", "dynamodb:UpdateItem"],
            "Resource": f"arn:aws:dynamodb:ap-south-1:{account}:table/{TABLE}"}]}))
    # 14-Dec-2026: read a person's own website registration by email, record a withdrawal or a member leaving.
    # No Scan and no Query: the app can only fetch exact keys it builds from the caller's verified email.
    session.client("iam").put_role_policy(RoleName=ROLE, PolicyName="weybig-developer-signups", PolicyDocument=json.dumps({
        "Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": [
            "dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:DeleteItem"],
            "Resource": f"arn:aws:dynamodb:ap-south-1:{account}:table/{SIGNUP_TABLE}"}]}))


def environment(lam):
    """Copy the Brevo sender settings from the sign-up function, without printing them."""
    source = lam.get_function_configuration(FunctionName=SIGNUP_FUNCTION).get("Environment", {}).get("Variables", {})
    env = {"TABLE": TABLE, "SIGNUP_TABLE": SIGNUP_TABLE, "GOOGLE_CLIENT_IDS": ""}
    for name in ("BREVO_API_KEY", "FROM_EMAIL"):
        if source.get(name):
            env[name] = source[name]
    return env


def alert_email(session, account):
    """The address the existing ekko-monthly-guard budget already emails (not printed)."""
    budgets = session.client("budgets", region_name="us-east-1")
    for n in budgets.describe_notifications_for_budget(AccountId=account, BudgetName="ekko-monthly-guard")["Notifications"]:
        for sub in budgets.describe_subscribers_for_notification(AccountId=account, BudgetName="ekko-monthly-guard",
                                                                 Notification=n)["Subscribers"]:
            if sub["SubscriptionType"] == "EMAIL":
                return sub["Address"]
    raise SystemExit("No alert email found on ekko-monthly-guard")


def ensure_budget(session, account, email):
    budgets = session.client("budgets", region_name="us-east-1")
    if any(b["BudgetName"] == BUDGET for b in budgets.describe_budgets(AccountId=account).get("Budgets", [])):
        return
    alerts = [("ACTUAL", 50.0), ("ACTUAL", 80.0), ("ACTUAL", 100.0), ("FORECASTED", 100.0)]
    budgets.create_budget(
        AccountId=account,
        Budget={"BudgetName": BUDGET, "BudgetType": "COST", "TimeUnit": "MONTHLY",
                "BudgetLimit": {"Amount": BUDGET_USD, "Unit": "USD"},
                "CostFilters": {"TagKeyValue": [f"user:project${TAGS['project']}"]}},
        NotificationsWithSubscribers=[{
            "Notification": {"NotificationType": kind, "ComparisonOperator": "GREATER_THAN", "Threshold": level,
                             "ThresholdType": "PERCENTAGE"},
            "Subscribers": [{"SubscriptionType": "EMAIL", "Address": email}]} for kind, level in alerts])
    print("created budget", BUDGET)


def ensure_alarms(session, email):
    sns = session.client("sns")
    topic = sns.create_topic(Name=TOPIC, Tags=[{"Key": k, "Value": v} for k, v in TAGS.items()])["TopicArn"]
    subs = sns.list_subscriptions_by_topic(TopicArn=topic)["Subscriptions"]
    if not any(s["Protocol"] == "email" for s in subs):
        sns.subscribe(TopicArn=topic, Protocol="email", Endpoint=email)
        print("alarm email subscription sent: the account owner must click Confirm in the AWS email once")
    cw = session.client("cloudwatch")
    fn = [{"Name": "FunctionName", "Value": NAME}]
    table = [{"Name": "TableName", "Value": TABLE}]
    alarms = [
        ("errors", "AWS/Lambda", "Errors", fn, "Sum", 300, 5, "5 or more failed requests in 5 minutes"),
        ("throttles", "AWS/Lambda", "Throttles", fn, "Sum", 300, 1, "Requests refused: account limit reached"),
        ("daily-requests", "AWS/Lambda", "Invocations", fn, "Sum", 86400, DAILY_REQUEST_CEILING,
         "More than 200,000 requests in a day: check for abuse and cost"),
        ("db-write-throttle", "AWS/DynamoDB", "WriteThrottleEvents", table, "Sum", 300, 1,
         "Saves are waiting: free write capacity is full"),
        ("db-read-throttle", "AWS/DynamoDB", "ReadThrottleEvents", table, "Sum", 300, 1,
         "Reads are waiting: free read capacity is full"),
    ]
    for short, namespace, metric, dims, stat, period, threshold, text in alarms:
        cw.put_metric_alarm(AlarmName=f"weybig-developer-{short}", AlarmDescription=text, Namespace=namespace,
                            MetricName=metric, Dimensions=dims, Statistic=stat, Period=period, EvaluationPeriods=1,
                            Threshold=threshold, ComparisonOperator="GreaterThanOrEqualToThreshold",
                            TreatMissingData="notBreaching", AlarmActions=[topic],
                            Tags=[{"Key": k, "Value": v} for k, v in TAGS.items()])
    print("alarms set:", len(alarms))


def activate_cost_tag(session):
    ce = session.client("ce", region_name="us-east-1")
    try:
        ce.update_cost_allocation_tags_status(CostAllocationTagsStatus=[{"TagKey": "project", "Status": "Active"}])
        print("cost tag 'project' active")
    except Exception as error:  # noqa: BLE001 - AWS only knows a tag a few hours after first use
        print("cost tag not active yet (AWS lists a new tag within 24 hours; run this again):",
              str(error)[:120])


def main():
    session = boto3.Session(profile_name="default", region_name="ap-south-1")
    account = session.client("sts").get_caller_identity()["Account"]
    if not ACCOUNT:
        raise SystemExit("Set WEYBIG_AWS_ACCOUNT to the Weybig AWS account number first.")
    if account != ACCOUNT:
        raise SystemExit(f"Refusing: profile points at {account}, not {ACCOUNT}")
    lam = session.client("lambda")
    ensure_table(session)
    role_arn(session.client("iam"))
    table_policy(session, account)
    env = environment(lam)
    code = package()
    try:
        lam.get_function(FunctionName=NAME)
        lam.update_function_code(FunctionName=NAME, ZipFile=code)
        lam.get_waiter("function_updated_v2").wait(FunctionName=NAME)
        lam.update_function_configuration(FunctionName=NAME, Environment={"Variables": env})
        print("updated", NAME)
    except lam.exceptions.ResourceNotFoundException:
        arn = role_arn(session.client("iam"))
        for attempt in range(5):
            try:
                lam.create_function(FunctionName=NAME, Runtime="python3.12", Role=arn,
                                    Handler="weybig_api.lambda_handler", Code={"ZipFile": code},
                                    Timeout=30, MemorySize=256, Tags=TAGS, Environment={"Variables": env},
                                    Description="Weybig Developer read-only web API")
                break
            except lam.exceptions.InvalidParameterValueException:
                time.sleep(8)
        print("created", NAME)
    lam.get_waiter("function_updated_v2").wait(FunctionName=NAME)
    try:
        lam.put_function_concurrency(FunctionName=NAME, ReservedConcurrentExecutions=MAX_AT_ONCE)
    except lam.exceptions.InvalidParameterValueException as error:
        # Measured 12-Dec-2026: this account allows only 10 at once in total, so none can be
        # reserved. The account-wide 10 is then the cap on cost.
        print("concurrency cap not set:", error.response["Error"]["Message"])
    try:
        url = lam.get_function_url_config(FunctionName=NAME)["FunctionUrl"]
    except lam.exceptions.ResourceNotFoundException:
        url = lam.create_function_url_config(FunctionName=NAME, AuthType="NONE")["FunctionUrl"]
        for sid, action in (("public-url", "lambda:InvokeFunctionUrl"), ("public-invoke", "lambda:InvokeFunction")):
            extra = {"FunctionUrlAuthType": "NONE"} if action == "lambda:InvokeFunctionUrl" else {"InvokedViaFunctionUrl": True}
            try:
                lam.add_permission(FunctionName=NAME, StatementId=sid, Action=action, Principal="*", **extra)
            except lam.exceptions.ResourceConflictException:
                pass
    session.client("logs").put_retention_policy(logGroupName=f"/aws/lambda/{NAME}", retentionInDays=30)
    email = alert_email(session, account)
    ensure_budget(session, account, email)
    ensure_alarms(session, email)
    activate_cost_tag(session)
    print("email sender set:", "yes" if "BREVO_API_KEY" in env else "NO - sign-in emails will fail")
    print("live:", url.rstrip("/") + "/v1")


if __name__ == "__main__":
    main()
