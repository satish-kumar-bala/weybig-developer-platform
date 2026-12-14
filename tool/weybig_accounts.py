"""Participant accounts for the Weybig Developer API: private accounts, agent login and keys.

Plan: the account design (kept privately), step 1.

Two kinds of key, both sent as `Authorization: Bearer <key>`:
  * app key   - the phone app, after email-code or Google sign-in.
  * agent key - a coding agent, after `weybig login` and approval in the app.
An agent key can do what the participant can do, except approve more agents and
delete the account (design decision 3, 12 December 2026).

Storage is one table (pk, sk). Locally and in tests it is MemoryStore; on AWS it
is DynamoStore. Keys and codes are stored only as SHA-256 hashes.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
import urllib.parse
import urllib.request

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,}$")
CODE_MINUTES = 10
CODE_TRIES = 5
CODES_PER_HOUR = 5
LOGIN_MINUTES = 10
NAME_MAX = 60
# Letters that cannot be confused when typed from a phone (no 0/O, 1/I/L).
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def now():
    return int(time.time())


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def clean_email(value):
    email = str(value or "").strip().lower()
    if not EMAIL.match(email):
        raise ApiError(400, "Enter a valid email address.")
    return email


def clean_name(value, default):
    name = re.sub(r"[\x00-\x1f]", "", str(value or "")).strip()[:NAME_MAX]
    return name or default


# ── storage ─────────────────────────────────────────────────────────────────
class MemoryStore:
    """Same behaviour as DynamoStore, kept in memory (local server and tests)."""

    def __init__(self):
        self.items = {}

    def get(self, pk, sk):
        item = self.items.get((pk, sk))
        if item and item.get("expires") and item["expires"] < now():
            return None
        return dict(item) if item else None

    def put(self, item):
        self.items[(item["pk"], item["sk"])] = dict(item)

    def delete(self, pk, sk):
        self.items.pop((pk, sk), None)

    def add(self, pk, sk, field, amount=1):
        item = self.items.setdefault((pk, sk), {"pk": pk, "sk": sk})
        item[field] = item.get(field, 0) + amount

    def query(self, pk, prefix=""):
        return [dict(v) for (p, s), v in sorted(self.items.items())
                if p == pk and s.startswith(prefix) and not (v.get("expires") and v["expires"] < now())]


class DynamoStore:
    """One DynamoDB table with string keys pk and sk; `expires` is the TTL attribute."""

    def __init__(self, table):
        import boto3
        from boto3.dynamodb.conditions import Key
        self.table = boto3.resource("dynamodb").Table(table)
        self.key = Key

    @staticmethod
    def _plain(item):
        from decimal import Decimal
        return {k: int(v) if isinstance(v, Decimal) else v for k, v in item.items()}

    def get(self, pk, sk):
        item = self.table.get_item(Key={"pk": pk, "sk": sk}).get("Item")
        if item and item.get("expires") and int(item["expires"]) < now():
            return None
        return self._plain(item) if item else None

    def put(self, item):
        self.table.put_item(Item=item)

    def delete(self, pk, sk):
        self.table.delete_item(Key={"pk": pk, "sk": sk})

    def add(self, pk, sk, field, amount=1):
        self.table.update_item(Key={"pk": pk, "sk": sk}, UpdateExpression="ADD #f :n",
                               ExpressionAttributeNames={"#f": field}, ExpressionAttributeValues={":n": amount})

    def query(self, pk, prefix=""):
        cond = self.key("pk").eq(pk) & self.key("sk").begins_with(prefix) if prefix else self.key("pk").eq(pk)
        items, start = [], None
        while True:
            kw = {"KeyConditionExpression": cond}
            if start:
                kw["ExclusiveStartKey"] = start
            page = self.table.query(**kw)
            items += page["Items"]
            start = page.get("LastEvaluatedKey")
            if not start:
                break
        return [self._plain(i) for i in items if not (i.get("expires") and int(i["expires"]) < now())]


class MemorySignups:
    """The website sign-up list (one key `pk`), kept in memory for the local server and tests."""

    def __init__(self):
        self.items = {}

    def get(self, pk):
        item = self.items.get(pk)
        return dict(item) if item else None

    def put(self, item):
        self.items[item["pk"]] = dict(item)

    def delete(self, pk):
        self.items.pop(pk, None)

    def put_new(self, item):
        """Write only if the key is new. False if it already exists (someone was first)."""
        if item["pk"] in self.items:
            return False
        self.put(item)
        return True


def _from_dynamo(value):
    """DynamoDB numbers come back as Decimal, also inside lists and maps."""
    from decimal import Decimal
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: _from_dynamo(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_dynamo(v) for v in value]
    return value


def _to_dynamo(value):
    """DynamoDB will not take Python floats: send them as Decimal."""
    from decimal import Decimal
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: _to_dynamo(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_dynamo(v) for v in value]
    return value


class DynamoSignups:
    """The website sign-up list table (scouter-waitlist): partition key `pk` only. The website owns the rows;
    the app only reads a person's own registration and records a withdrawal or a member leaving."""

    def __init__(self, table):
        import boto3
        self.table = boto3.resource("dynamodb").Table(table)

    def get(self, pk):
        item = self.table.get_item(Key={"pk": pk}).get("Item")
        return _from_dynamo(item) if item else None

    def put(self, item):
        self.table.put_item(Item=_to_dynamo(item))

    def delete(self, pk):
        self.table.delete_item(Key={"pk": pk})

    def put_new(self, item):
        from botocore.exceptions import ClientError
        try:
            self.table.put_item(Item=_to_dynamo(item), ConditionExpression="attribute_not_exists(pk)")
            return True
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise


# ── email ───────────────────────────────────────────────────────────────────
class LogMailer:
    """Local and test mailer: keeps the last code per address instead of sending."""

    def __init__(self):
        self.sent = {}

    def send_code(self, email, code):
        self.sent[email] = code
        sys.stderr.write(f"[sign-in code for {email}: {code}]\n")
        return True


class BrevoMailer:
    def __init__(self, api_key, sender):
        self.api_key, self.sender = api_key, sender

    def send_code(self, email, code):
        body = {
            "sender": {"email": self.sender, "name": "Weybig Developer"},
            "to": [{"email": email}],
            "subject": f"Your Weybig Developer sign-in code: {code}",
            "htmlContent": (
                '<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;color:#10201f">'
                '<h2 style="margin:0 0 12px">Your sign-in code</h2>'
                f'<p style="font-size:32px;letter-spacing:6px;font-weight:bold;margin:20px 0">{code}</p>'
                f"<p>Type it in the Weybig Developer app. It works for {CODE_MINUTES} minutes.</p>"
                '<p style="font-size:13px;color:#5b6b69">If you did not ask to sign in, ignore this email. '
                "Nobody can sign in without this code.</p></div>"),
            "textContent": f"Your Weybig Developer sign-in code is {code}. It works for {CODE_MINUTES} minutes. "
                           "If you did not ask to sign in, ignore this email.",
        }
        request = urllib.request.Request(
            "https://api.brevo.com/v3/smtp/email", data=json.dumps(body).encode(), method="POST",
            headers={"content-type": "application/json", "accept": "application/json", "api-key": self.api_key})
        try:
            with urllib.request.urlopen(request, timeout=10) as r:
                return 200 <= r.status < 300
        except Exception as error:  # noqa: BLE001 - report as a failed send, never crash sign-in
            print("brevo send failed", getattr(error, "code", error))
            return False


def google_identity(id_token, client_ids):
    """Google checks signature and expiry; we check it was issued for our app."""
    if not client_ids:
        raise ApiError(503, "Google sign-in is not switched on yet. Use your email instead.")
    url = "https://oauth2.googleapis.com/tokeninfo?id_token=" + urllib.parse.quote(str(id_token or ""))
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            t = json.loads(r.read())
    except Exception:  # noqa: BLE001
        raise ApiError(401, "Google sign-in failed. Try again, or use your email instead.")
    if t.get("aud") not in client_ids or t.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise ApiError(401, "Google sign-in failed. Try again, or use your email instead.")
    if str(t.get("email_verified")) != "true" or not t.get("email"):
        raise ApiError(401, "Your Google email is not verified.")
    return str(t["email"]).lower(), str(t.get("name") or "")


# ── step 2: the phone keeps the work; agents read a copy and send changes ──────
MAILBOX_DAYS = 7
MAILBOX_MAX = 200
SNAPSHOT_MAX_BYTES = 300 * 1024
DRAFT_MAX = 20000
QUIZ_SECTIONS = ("basics", "marketing")
WORK_SECTIONS = QUIZ_SECTIONS + ("hackathons",)


def _catalog_ids(section):
    import weybig_catalog
    return {item["id"] for item in weybig_catalog.list_items(section)}


def clean_change(body):
    """One change an agent asks for, checked like the screen checks a tap."""
    kind = str(body.get("type") or "")
    section, item = str(body.get("section") or ""), str(body.get("id") or "")
    if kind not in ("complete", "draft", "pause", "resume", "delete"):
        raise ApiError(400, "Unknown change. Use complete, draft, pause, resume or delete.")
    if kind == "draft":
        section = "hackathons"
    if section not in WORK_SECTIONS or (kind == "complete" and section not in QUIZ_SECTIONS):
        raise ApiError(400, "This change does not fit that section.")
    if item not in _catalog_ids(section):
        raise ApiError(404, f"No {section} item with id {item!r}.")
    change = {"type": kind, "section": section, "id": item}
    if kind == "complete":
        import weybig_catalog
        entry = weybig_catalog.get_item(section, item)
        if body.get("choice") != entry.get("answer"):
            raise ApiError(400, "Try again. " + str(entry.get("why") or ""))
        change["choice"] = entry["answer"]
    if kind == "draft":
        text = str(body.get("text") or "")
        if not text.strip():
            raise ApiError(400, "Enter evidence before saving.")
        if len(text) > DRAFT_MAX:
            raise ApiError(413, f"A draft can be at most {DRAFT_MAX} characters.")
        change["text"] = text
    return change


class WorkMailbox:
    """Methods added to Accounts: snapshot (phone to agents) and mailbox (agents to phone)."""

    def _has_agents(self, user):
        return any(r["kind"] == "agent" for r in self.store.query("USER#" + user, "KEY#"))

    def put_snapshot(self, caller, body):
        if caller["kind"] != "app":
            raise ApiError(403, "Only the phone shares its work.")
        work = body.get("work")
        if not isinstance(work, dict):
            raise ApiError(400, "Send the work as an object.")
        if len(json.dumps(work)) > SNAPSHOT_MAX_BYTES:
            raise ApiError(413, "The work is too large to share.")
        if not self._has_agents(caller["user"]):
            # No agent connected: nothing is kept on our side (AWS kept minimal).
            self.store.delete("USER#" + caller["user"], "SNAPSHOT")
            return {"stored": False, "reason": "No agent is connected."}
        self.store.put({"pk": "USER#" + caller["user"], "sk": "SNAPSHOT", "work": json.dumps(work), "at": now(),
                        "expires": now() + MAILBOX_DAYS * 86400})
        self.count("snapshots")
        return {"stored": True}

    def _pending(self, user):
        return [{"change_id": r["sk"][6:], "from": r.get("from", ""), "at": r.get("at", 0), **json.loads(r["change"])}
                for r in self.store.query("USER#" + user, "INBOX#")]

    def work(self, caller):
        snap = self.store.get("USER#" + caller["user"], "SNAPSHOT")
        return {"work": json.loads(snap["work"]) if snap else None, "shared_at": snap["at"] if snap else None,
                "pending": self._pending(caller["user"]),
                "note": "The phone keeps the work. Pending changes reach it when the app is opened."}

    def send_change(self, caller, body):
        change = clean_change(body)
        snap = self.store.get("USER#" + caller["user"], "SNAPSHOT")
        if snap and change["type"] in ("complete", "draft"):
            state = json.loads(snap["work"]).get(change["section"], {}).get(change["id"], {})
            if state.get("paused"):
                raise ApiError(409, "Paused on the phone. Resume it to continue.")
        if len(self.store.query("USER#" + caller["user"], "INBOX#")) >= MAILBOX_MAX:
            raise ApiError(429, "Too many changes are waiting. Open the app on the phone to receive them.")
        change_id = f"{int(time.time() * 1000):013d}-{secrets.token_hex(3)}"
        self.store.put({"pk": "USER#" + caller["user"], "sk": "INBOX#" + change_id, "change": json.dumps(change),
                        "from": caller["name"], "at": now(), "expires": now() + MAILBOX_DAYS * 86400})
        self.count("changes_sent")
        return {"sent": True, "change_id": change_id, "change": change,
                "note": "Sent to the phone. It is saved there when the Weybig Developer app is opened."}

    def inbox(self, caller):
        if caller["kind"] != "app":
            raise ApiError(403, "Only the phone receives changes.")
        return {"changes": self._pending(caller["user"])}

    def ack(self, caller, body):
        if caller["kind"] != "app":
            raise ApiError(403, "Only the phone receives changes.")
        ids = body.get("ids") or []
        if not isinstance(ids, list):
            raise ApiError(400, "Send ids as a list.")
        for change_id in ids[:MAILBOX_MAX]:
            self.store.delete("USER#" + caller["user"], "INBOX#" + str(change_id))
        return {"removed": len(ids[:MAILBOX_MAX])}


# ── the service ─────────────────────────────────────────────────────────────
class Accounts(WorkMailbox):
    """Design, 12 December 2026: the app is used with no sign-in; the phone keeps the work.
    An account (private id u_..., found by its verified email) is needed only to connect an agent
    or to enter a competition, and both need the email.
    """

    def __init__(self, store, mailer, google_client_ids=(), signups=None):
        self.store, self.mailer, self.google_client_ids = store, mailer, tuple(google_client_ids)
        self.signups = signups if signups is not None else MemorySignups()

    def count(self, what):
        """Monthly usage counters for the cost report (one small write each)."""
        self.store.add("STATS#" + time.strftime("%Y-%m", time.gmtime()), "COUNTS", what)

    # keys
    def _issue_key(self, user, kind, name):
        key = "wbk_" + secrets.token_urlsafe(32)
        key_id = secrets.token_hex(6)
        record = {"user": user, "kind": kind, "name": name, "id": key_id, "created": now(), "last_used": 0}
        self.store.put({"pk": "KEY#" + digest(key), "sk": "KEY", **record})
        self.store.put({"pk": "USER#" + user, "sk": "KEY#" + key_id, "hash": digest(key), **record})
        return key, key_id

    def _drop_key(self, user, key_id):
        row = self.store.get("USER#" + user, "KEY#" + key_id)
        if row:
            self.store.delete("KEY#" + row["hash"], "KEY")
            self.store.delete("USER#" + user, "KEY#" + key_id)
        return row

    def caller(self, headers):
        auth = (headers or {}).get("authorization") or ""
        if not auth.lower().startswith("bearer "):
            raise ApiError(401, "Not connected: run `weybig login`, or open Account in the app.")
        record = self.store.get("KEY#" + digest(auth[7:].strip()), "KEY")
        if not record:
            raise ApiError(401, "This key is not valid any more. Run `weybig login` again.")
        if now() - int(record.get("last_used") or 0) > 3600:  # at most one write an hour per key
            record["last_used"] = now()
            self.store.put({"pk": "KEY#" + digest(auth[7:].strip()), "sk": "KEY", **record})
            listing = self.store.get("USER#" + record["user"], "KEY#" + record["id"])
            if listing:
                listing["last_used"] = record["last_used"]
                self.store.put(listing)
        return record

    def _profile(self, user):
        return self.store.get("USER#" + user, "PROFILE") or {}

    def _new_user(self, email="", name=""):
        user = "u_" + secrets.token_hex(10)
        self.store.put({"pk": "USER#" + user, "sk": "PROFILE", "user": user, "email": email,
                        "name": name[:NAME_MAX], "created": now()})
        if email:
            self.store.put({"pk": "EMAIL#" + email, "sk": "OWNER", "user": user})
        self.count("new_accounts")
        return user

    # email: the account is found by its verified email
    def email_start(self, body):
        email = clean_email(body.get("email"))
        hour = self.store.get("RATE#" + email, "CODES") or {"pk": "RATE#" + email, "sk": "CODES", "count": 0,
                                                            "expires": now() + 3600}
        if hour["count"] >= CODES_PER_HOUR:
            raise ApiError(429, "Too many codes asked for this email. Wait an hour and try again.")
        code = "".join(secrets.choice("0123456789") for _ in range(6))
        hour["count"] += 1
        self.store.put(hour)
        self.store.put({"pk": "LOGIN#" + email, "sk": "CODE", "hash": digest(email + ":" + code), "tries": 0,
                        "expires": now() + CODE_MINUTES * 60})
        if not self.mailer.send_code(email, code):
            self.count("emails_failed")
            raise ApiError(502, "We could not send the email just now. Try again in a minute.")
        self.count("emails_sent")
        return {"sent": True, "email": email, "expires_in": CODE_MINUTES * 60}

    def _check_code(self, email, code):
        code = re.sub(r"\D", "", str(code or ""))
        pending = self.store.get("LOGIN#" + email, "CODE")
        if not pending:
            raise ApiError(400, "This code has expired. Ask for a new one.")
        if pending["tries"] >= CODE_TRIES:
            self.store.delete("LOGIN#" + email, "CODE")
            raise ApiError(429, "Too many wrong codes. Ask for a new one.")
        if not hmac.compare_digest(pending["hash"], digest(email + ":" + code)):
            pending["tries"] += 1
            self.store.put(pending)
            raise ApiError(400, "That code is not right. Check the email and try again.")
        self.store.delete("LOGIN#" + email, "CODE")

    def _use_email(self, email, device, caller=None, name=""):
        """The proven email joins this phone's account, or this phone moves to that email's account."""
        owner = (self.store.get("EMAIL#" + email, "OWNER") or {}).get("user")
        self.count("emails_verified")
        if caller and caller["kind"] == "app" and not owner:
            profile = self._profile(caller["user"])
            if profile.get("email"):
                raise ApiError(409, "This account already has an email. Sign out first to use another one.")
            profile["email"] = email
            self.store.put(profile)
            self.store.put({"pk": "EMAIL#" + email, "sk": "OWNER", "user": caller["user"]})
            return {"status": "email-added", "user": caller["user"], "email": email}
        user = owner or self._new_user(email, name)
        key, _ = self._issue_key(user, "app", clean_name(device, "Weybig app"))
        if caller and caller["kind"] == "app" and caller["user"] != user:
            self._drop_key(caller["user"], caller["id"])
            return {"status": "switched", "key": key, "user": user, "email": email,
                    "note": "This phone now uses the account for this email."}
        return {"status": "signed-in", "key": key, "user": user, "email": email}

    def email_verify(self, body, caller=None):
        email = clean_email(body.get("email"))
        self._check_code(email, body.get("code"))
        return self._use_email(email, body.get("device"), caller)

    def google(self, body, caller=None):
        email, name = google_identity(body.get("id_token"), self.google_client_ids)
        return self._use_email(email, body.get("device"), caller, name)

    # agent login (device code, like `gh auth login`)
    def login_code(self, body):
        user_code = "".join(secrets.choice(CODE_LETTERS) for _ in range(6))
        user_code = user_code[:3] + "-" + user_code[3:]
        device_code = secrets.token_urlsafe(32)
        record = {"device": digest(device_code), "name": clean_name(body.get("name"), "Coding agent"),
                  "approved_by": "", "expires": now() + LOGIN_MINUTES * 60}
        self.store.put({"pk": "AGENTCODE#" + user_code, "sk": "PENDING", **record})
        self.store.put({"pk": "AGENTWAIT#" + digest(device_code), "sk": "PENDING", "user_code": user_code,
                        "expires": record["expires"]})
        return {"device_code": device_code, "user_code": user_code, "expires_in": LOGIN_MINUTES * 60,
                "interval": 3,
                "instructions": f"Open the Weybig Developer app, tap the account icon, then Connect an agent, "
                                f"and type {user_code}."}

    def login_approve(self, caller, body):
        if caller["kind"] != "app":
            raise ApiError(403, "Connect agents from the Weybig Developer app, not from another agent.")
        if not self._profile(caller["user"]).get("email"):
            raise ApiError(403, "Add your email in the app first. An email is needed to connect an agent.")
        user_code = re.sub(r"[^A-Z0-9]", "", str(body.get("code") or "").upper())
        user_code = user_code[:3] + "-" + user_code[3:]
        pending = self.store.get("AGENTCODE#" + user_code, "PENDING")
        if not pending or pending["approved_by"]:
            raise ApiError(404, "That code is not right or has expired. Run `weybig login` again for a new one.")
        # Issue the agent's key now, so the app's list shows it at once. The key itself waits
        # (at most LOGIN_MINUTES) in the agent's pending record and is handed over exactly once.
        key, _ = self._issue_key(caller["user"], "agent", pending["name"])
        self.count("agents_connected")
        pending["approved_by"] = caller["user"]
        self.store.put(pending)
        wait = self.store.get("AGENTWAIT#" + pending["device"], "PENDING")
        if wait:
            wait["key"] = key
            self.store.put(wait)
        return {"connected": pending["name"]}

    def login_token(self, body):
        device_code = str(body.get("device_code") or "")
        wait = self.store.get("AGENTWAIT#" + digest(device_code), "PENDING")
        if not wait:
            raise ApiError(400, "This login has expired. Run `weybig login` again.")
        pending = self.store.get("AGENTCODE#" + wait["user_code"], "PENDING")
        if not pending or pending["device"] != digest(device_code):
            raise ApiError(400, "This login has expired. Run `weybig login` again.")
        if not pending["approved_by"]:
            return {"status": "waiting"}
        self.store.delete("AGENTCODE#" + wait["user_code"], "PENDING")
        self.store.delete("AGENTWAIT#" + digest(device_code), "PENDING")
        user = pending["approved_by"]
        return {"status": "connected", "key": wait["key"], "user": user,
                "email": self._profile(user).get("email", ""), "name": pending["name"]}

    # competitions: entering needs the verified email (every account has one)
    def _competition(self, comp_id):
        import weybig_catalog
        for comp in weybig_catalog.overview()["competitions"]:
            if comp["id"] == comp_id:
                return comp
        raise ApiError(404, f"No competition with id {comp_id!r}.")

    def enter(self, caller, body):
        comp = self._competition(str(body.get("competition") or ""))
        profile = self._profile(caller["user"])
        if not profile.get("email"):
            raise ApiError(403, "Add your email first. An email is needed to enter a competition.")
        if not str(comp.get("status", "")).lower().startswith("registration open"):
            raise ApiError(409, f"{comp['name']} is not open for entries ({comp.get('status')}).")
        existing = self.store.get("USER#" + caller["user"], "ENTRY#" + comp["id"])
        if existing:
            return {"entered": comp["name"], "already": True, "email": profile["email"]}
        row = {"competition": comp["id"], "name": comp["name"], "email": profile["email"], "entered": now(),
               "by": caller["name"]}
        self.store.put({"pk": "USER#" + caller["user"], "sk": "ENTRY#" + comp["id"], **row})
        self.store.put({"pk": "COMP#" + comp["id"], "sk": "USER#" + caller["user"], **row})
        self.count("entries")
        return {"entered": comp["name"], "already": False, "email": profile["email"]}

    def entries(self, caller):
        return {"entries": [{"competition": r["competition"], "name": r["name"], "entered": r["entered"]}
                            for r in self.store.query("USER#" + caller["user"], "ENTRY#")]}

    def withdraw(self, caller, comp_id):
        if caller["kind"] != "app":
            raise ApiError(403, "Withdraw from the Weybig Developer app, not from an agent.")
        if not self.store.get("USER#" + caller["user"], "ENTRY#" + comp_id):
            raise ApiError(404, "You have not entered that competition.")
        self.store.delete("USER#" + caller["user"], "ENTRY#" + comp_id)
        self.store.delete("COMP#" + comp_id, "USER#" + caller["user"])
        return {"withdrawn": comp_id}


    # registrations made on weybig.com (13-Dec-2026: people register on the website, not in the app;
    # in the app the same verified email shows the registration and can withdraw, leave a team or decline)
    @staticmethod
    def _competitions():
        import weybig_catalog
        return weybig_catalog.overview()["competitions"]

    def _event_ids(self):
        return [c["id"] for c in self._competitions()]

    def _found(self, comp_id, email):
        """(role, leader row) for this email in one competition's website list, or (None, None)."""
        lead = self.signups.get(f"{comp_id}#EMAIL#{email}")
        if lead:
            return "leader", lead
        link = self.signups.get(f"{comp_id}#MEMBER#{email}")
        if link and link.get("leader"):
            lead = self.signups.get(f"{comp_id}#EMAIL#{link['leader']}")
            if lead and any(m.get("email") == email for m in (lead.get("team") or {}).get("members") or []):
                return "member", lead
        return None, None

    def registrations(self, caller):
        profile = self._profile(caller["user"])
        email = profile.get("email", "")
        if not email:
            raise ApiError(403, "Add your email first. Use the same email you registered with on weybig.com.")
        names = {c["id"]: c["name"] for c in self._competitions()}
        out = []
        for comp_id in self._event_ids():
            role, lead = self._found(comp_id, email)
            if not lead:
                continue
            team = lead.get("team") or {}
            out.append({
                "competition": comp_id, "name": names.get(comp_id, comp_id), "role": role,
                "status": "withdrawn" if lead.get("withdrawn") else "registered",
                "confirmed": bool(lead.get("verified")), "number": lead.get("position", 0),
                "team": team.get("name", ""),
                "leader": lead.get("firstName", "") if role == "member" else "",
                "members": [m.get("name", "") for m in team.get("members") or []],
                "registered": lead.get("createdAt", ""),
            })
        self.count("registration_checks")
        return {"email": email, "registrations": out}

    def leave_registration(self, caller, comp_id):
        """The team leader withdraws the whole registration; a team member leaves the team (= declines)."""
        if caller["kind"] != "app":
            raise ApiError(403, "Withdraw from the Weybig Developer app, not from an agent.")
        if comp_id not in self._event_ids():
            raise ApiError(404, f"No competition with id {comp_id!r}.")
        email = self._profile(caller["user"]).get("email", "")
        role, lead = self._found(comp_id, email)
        if not lead:
            raise ApiError(404, "There is no registration with your email for that competition.")
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if role == "leader":
            if lead.get("withdrawn"):
                return {"competition": comp_id, "done": "withdrawn", "already": True}
            lead.update({"withdrawn": True, "withdrawnAt": stamp, "withdrawnVia": "app", "updatedAt": stamp})
            self.signups.put(lead)
            self.count("withdrawals")
            return {"competition": comp_id, "done": "withdrawn", "already": False}
        team = dict(lead.get("team") or {})
        team["members"] = [m for m in team.get("members") or [] if m.get("email") != email]
        lead.update({"team": team, "updatedAt": stamp})
        self.signups.put(lead)
        self.signups.delete(f"{comp_id}#MEMBER#{email}")
        self.count("team_leaves")
        return {"competition": comp_id, "done": "left_team", "already": False}

    # competition rounds (14-Dec-2026). The website owns registrations and the admin page (weybig.com/admin/competitions)
    # owns the setup: stage, rounds and questions, finalists, judging and results. The app takes part. The rows are
    # shared with the website backend by exact key (see competitions.mjs there); a team is keyed by its leader's email.
    GRACE_SECONDS = 60  # answers sent this long after the timer ends still count (slow networks)

    @staticmethod
    def _ts(value):
        """ISO time -> epoch seconds, or None when not set."""
        import datetime
        if not value:
            return None
        try:
            return int(datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp())
        except ValueError:
            return None

    @staticmethod
    def _iso(epoch):
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))

    def _setup(self, comp_id):
        return self.signups.get(f"{comp_id}#COMP") or {}

    def _team_of(self, caller, comp_id):
        if comp_id not in self._event_ids():
            raise ApiError(404, f"No competition with id {comp_id!r}.")
        email = self._profile(caller["user"]).get("email", "")
        if not email:
            raise ApiError(403, "Sign in with the email you registered with on weybig.com.")
        role, lead = self._found(comp_id, email)
        if not lead:
            raise ApiError(404, "There is no registration with your email for this competition. "
                                "Register on weybig.com, or ask your team leader to add this email.")
        return email, role, lead

    def _round_state(self, rnd):
        t, opens, closes = now(), self._ts(rnd.get("opensAt")), self._ts(rnd.get("closesAt"))
        if not opens or t < opens:
            return "not_open"
        if closes and t >= closes:
            return "closed"
        return "open"

    def _may_take_part(self, setup, rnd, lead):
        if lead.get("withdrawn"):
            return "Your team has withdrawn from this competition."
        if not (lead.get("verified") or lead.get("via") == "google"):
            return "The team leader has not confirmed the registration email yet. Ask them to open the email from Weybig."
        if rnd.get("who") == "finalists" and lead["email"] not in (setup.get("finalists") or []):
            return "This round is only for the finalists."
        return ""

    def _open_round(self, caller, comp_id, rid, kind):
        if caller["kind"] != "app":
            raise ApiError(403, "Take part from the Weybig Developer app, not from an agent.")
        email, role, lead = self._team_of(caller, comp_id)
        setup = self._setup(comp_id)
        rnd = self.signups.get(f"{comp_id}#ROUND#{rid}") if rid in (setup.get("rounds") or []) else None
        if not rnd or rnd.get("kind") != kind:
            raise ApiError(404, "There is no such round in this competition.")
        refusal = self._may_take_part(setup, rnd, lead)
        if refusal:
            raise ApiError(403, refusal)
        return email, lead, setup, rnd

    @staticmethod
    def _public_results(res):
        if not res or not res.get("published"):
            return None
        return {"published": res.get("publishedAt", ""), "note": res.get("note", ""),
                "places": [{"place": x["place"], "team": x.get("name", ""), "people": x.get("people", []),
                            "prize": x.get("prize", "")} for x in res.get("places", [])]}

    def competition(self, caller, comp_id):
        """Everything about one competition for this person: stage, rounds and their own part, finalist or not,
        results, their appeal and their participation certificate."""
        email, role, lead = self._team_of(caller, comp_id)
        setup = self._setup(comp_id)
        team = lead["email"]
        rounds = []
        for rid in setup.get("rounds") or []:
            rnd = self.signups.get(f"{comp_id}#ROUND#{rid}")
            if not rnd:
                continue
            state = self._round_state(rnd)
            item = {"id": rid, "title": rnd.get("title", rid), "kind": rnd.get("kind"), "who": rnd.get("who", "all"),
                    "instructions": rnd.get("instructions", ""), "opens": rnd.get("opensAt", ""),
                    "closes": rnd.get("closesAt", ""), "state": state,
                    "can_take_part": not self._may_take_part(setup, rnd, lead),
                    "why_not": self._may_take_part(setup, rnd, lead)}
            if rnd.get("kind") == "quiz":
                item.update({"minutes": rnd.get("minutes", 0),
                             "questions": rnd.get("draw") or len(rnd.get("questions") or [])})
                att = self.signups.get(f"{comp_id}#ATTEMPT#{rid}#{team}")
                mine = None
                if att:
                    mine = {"started": att.get("startedAt", ""), "started_by": att.get("startedBy", ""),
                            "deadline": self._iso(att["deadline"]), "finished": bool(att.get("submittedAt"))}
                    if state == "closed" and att.get("submittedAt"):
                        mine.update({"score": att.get("score", 0), "max": att.get("max", 0)})
                item["mine"] = mine
            else:
                item.update({"ask_link": bool(rnd.get("askLink")), "ask_ai_use": bool(rnd.get("askAiUse"))})
                sub = self.signups.get(f"{comp_id}#SUB#{rid}#{team}")
                item["mine"] = None if not sub else {
                    "submitted": sub.get("submittedAt", ""), "by": sub.get("by", ""), "receipt": sub.get("receipt", ""),
                    "text": sub.get("text", ""), "link": sub.get("link", ""), "ai_use": sub.get("aiUse", ""),
                    "edits": sub.get("edits", 0)}
            rounds.append(item)
        finalists = setup.get("finalists") or []
        results = self._public_results(self.signups.get(f"{comp_id}#RESULTS"))
        mine_place = None
        if results:
            raw = self.signups.get(f"{comp_id}#RESULTS") or {}
            mine_place = next(({"place": x["place"], "prize": x.get("prize", "")}
                               for x in raw.get("places", []) if x.get("team") == team), None)
        appeal = self.signups.get(f"{comp_id}#APPEAL#{team}")
        name = self._profile(caller["user"]).get("name", "") or (
            lead.get("firstName", "") if role == "leader" else next(
                (m.get("name", "") for m in (lead.get("team") or {}).get("members") or [] if m.get("email") == email), ""))
        certificate = None
        if results and not lead.get("withdrawn"):
            certificate = {"id": digest(f"{comp_id}|{email}")[:10].upper(), "name": name,
                           "team": (lead.get("team") or {}).get("name", ""),
                           "competition": dict((c["id"], c["name"]) for c in self._competitions())[comp_id],
                           "date": results["published"][:10], "place": mine_place}
        self.count("competition_views")
        return {"competition": comp_id, "stage": setup.get("stage", "registration_open"),
                "dates": setup.get("dates", {}), "place": setup.get("place", ""), "rules": setup.get("rules", ""),
                "prizes": setup.get("prizes", []), "role": role, "team": (lead.get("team") or {}).get("name", ""),
                "withdrawn": bool(lead.get("withdrawn")), "rounds": rounds,
                "finalist": (team in finalists) if finalists else None,
                "results": results, "my_place": mine_place,
                "appeal": None if not appeal else {"text": appeal.get("text", ""), "sent": appeal.get("at", ""),
                                                   "answer": appeal.get("answer", "")},
                "certificate": certificate}

    def start_round(self, caller, comp_id, rid):
        """Start (or come back to) the team's timed round. One attempt per team; the server keeps the time."""
        import random
        email, lead, setup, rnd = self._open_round(caller, comp_id, rid, "quiz")
        key = f"{comp_id}#ATTEMPT#{rid}#{lead['email']}"
        att = self.signups.get(key)
        if not att:
            if self._round_state(rnd) != "open":
                raise ApiError(409, "This round is not open now.")
            pool = rnd.get("questions") or []
            draw = rnd.get("draw") or len(pool)
            picked = random.sample(pool, min(draw, len(pool)))
            t = now()
            deadline = t + int(rnd.get("minutes", 20)) * 60
            closes = self._ts(rnd.get("closesAt"))
            if closes:
                deadline = min(deadline, closes)
            att = {"pk": key, "team": lead["email"], "rid": rid, "startedAt": self._iso(t), "startedEpoch": t,
                   "deadline": deadline, "startedBy": email, "qids": [q["id"] for q in picked]}
            if not self.signups.put_new(att):
                att = self.signups.get(key)  # a teammate started it at the same moment
            else:
                self.count("rounds_started")
        if att.get("submittedAt"):
            raise ApiError(409, "Your team has already finished this round.")
        by_id = {q["id"]: q for q in rnd.get("questions") or []}
        questions = [{"id": q["id"], "type": q["type"], "text": q["text"], "options": q.get("options", []),
                      "points": q.get("points", 1)} for q in (by_id.get(i) for i in att["qids"]) if q]
        return {"competition": comp_id, "round": rid, "title": rnd.get("title", rid),
                "instructions": rnd.get("instructions", ""), "deadline": self._iso(att["deadline"]),
                "seconds_left": max(0, att["deadline"] - now()), "started_by": att.get("startedBy", ""),
                "questions": questions}

    @staticmethod
    def _right(q, given):
        if given is None or given == "":
            return False
        try:
            if q["type"] == "choice":
                return int(given) == int(q["answer"])
            if q["type"] == "number":
                return abs(float(given) - float(q["answer"])) <= float(q.get("tolerance", 0)) + 1e-9
        except (TypeError, ValueError):
            return False
        norm = lambda v: " ".join(str(v).lower().split())
        return norm(given) in {norm(a) for a in q.get("answer") or []}

    def answer_round(self, caller, comp_id, rid, data):
        """Send the team's answers once. Scored at once; the score is shown after the round closes."""
        email, lead, setup, rnd = self._open_round(caller, comp_id, rid, "quiz")
        key = f"{comp_id}#ATTEMPT#{rid}#{lead['email']}"
        att = self.signups.get(key)
        if not att:
            raise ApiError(409, "Start the round first.")
        if att.get("submittedAt"):
            raise ApiError(409, "Your team has already finished this round.")
        answers = data.get("answers")
        if not isinstance(answers, dict):
            raise ApiError(400, "Send the answers as {question id: answer}.")
        t = now()
        late = t > att["deadline"] + self.GRACE_SECONDS
        by_id = {q["id"]: q for q in rnd.get("questions") or []}
        kept = {i: str(answers.get(i, ""))[:200] for i in att["qids"]}
        score = 0 if late else sum(by_id[i].get("points", 1) for i in att["qids"] if i in by_id and self._right(by_id[i], kept[i]))
        att.update({"answers": kept, "score": score, "late": late, "submittedBy": email,
                    "max": sum(by_id[i].get("points", 1) for i in att["qids"] if i in by_id),
                    "submittedAt": self._iso(t), "timeMs": max(0, t - att.get("startedEpoch", t)) * 1000})
        self.signups.put(att)
        self.count("rounds_finished")
        if late:
            return {"finished": True, "late": True,
                    "message": "Time was up before the answers arrived, so they could not count."}
        return {"finished": True, "late": False, "score_shown": rnd.get("closesAt", "") or "when the round closes"}

    def submit_work(self, caller, comp_id, rid, data):
        """The team's submission for a judged round: kept with a timestamped receipt; changes allowed until it closes."""
        import hashlib
        email, lead, setup, rnd = self._open_round(caller, comp_id, rid, "submission")
        if self._round_state(rnd) != "open":
            raise ApiError(409, "This round is not open for submissions now.")
        text = str(data.get("text", "")).strip()[:8000]
        link = str(data.get("link", "")).strip()[:500]
        ai_use = str(data.get("ai_use", "")).strip()[:2000]
        if not text:
            raise ApiError(400, "Describe what you made.")
        if link and not re.match(r"^https://[^\s]+$", link):
            raise ApiError(400, "The link must start with https://")
        if rnd.get("askAiUse") and not ai_use:
            raise ApiError(400, "Say how you used AI (or write that you did not).")
        key = f"{comp_id}#SUB#{rid}#{lead['email']}"
        old = self.signups.get(key) or {}
        stamp = self._iso(now())
        receipt = hashlib.sha256(f"{comp_id}|{rid}|{lead['email']}|{stamp}|{text}|{link}|{ai_use}".encode()).hexdigest()[:12].upper()
        self.signups.put({"pk": key, "team": lead["email"], "rid": rid, "text": text, "link": link, "aiUse": ai_use,
                          "by": email, "submittedAt": stamp, "receipt": receipt, "edits": (old.get("edits", -1) + 1)})
        self.count("submissions")
        return {"submitted": stamp, "receipt": receipt, "replaced_earlier": bool(old)}

    def appeal(self, caller, comp_id, data):
        """One appeal per team, after the results are out."""
        if caller["kind"] != "app":
            raise ApiError(403, "Send an appeal from the Weybig Developer app.")
        email, role, lead = self._team_of(caller, comp_id)
        if lead.get("withdrawn"):
            raise ApiError(403, "Your team has withdrawn from this competition.")
        if not self._public_results(self.signups.get(f"{comp_id}#RESULTS")):
            raise ApiError(409, "Appeals open when the results are published.")
        text = str(data.get("text", "")).strip()[:2000]
        if not text:
            raise ApiError(400, "Write what you would like us to look at again.")
        item = {"pk": f"{comp_id}#APPEAL#{lead['email']}", "team": lead["email"], "text": text, "by": email,
                "at": self._iso(now())}
        if not self.signups.put_new(item):
            raise ApiError(409, "Your team has already sent its one appeal.")
        self.count("appeals")
        return {"sent": item["at"]}

    def results(self, comp_id):
        """Published results of one competition (no sign-in needed)."""
        if comp_id not in self._event_ids():
            raise ApiError(404, f"No competition with id {comp_id!r}.")
        found = self._public_results(self.signups.get(f"{comp_id}#RESULTS"))
        return {"competition": comp_id, "published": bool(found), **(found or {"places": []})}

    # the participant behind a key
    def me(self, caller):
        profile = self._profile(caller["user"])
        return {"user": caller["user"], "email": profile.get("email", ""), "has_email": bool(profile.get("email")),
                "name": profile.get("name", ""), "signed_in_as": caller["kind"], "key_name": caller["name"],
                "key_id": caller["id"]}

    def agents(self, caller):
        rows = self.store.query("USER#" + caller["user"], "KEY#")
        return {"agents": [{"id": r["id"], "name": r["name"], "kind": r["kind"], "created": r["created"],
                            "last_used": r.get("last_used", 0), "this_one": r["id"] == caller["id"]}
                           for r in rows]}

    def disconnect(self, caller, key_id):
        key_id = caller["id"] if key_id == "current" else key_id
        row = self._drop_key(caller["user"], key_id)
        if not row:
            raise ApiError(404, "No connected agent or device with that id.")
        if not self._has_agents(caller["user"]):
            # The last agent is gone: the phone's shared copy and waiting changes are no longer needed.
            self.store.delete("USER#" + caller["user"], "SNAPSHOT")
            for r in self.store.query("USER#" + caller["user"], "INBOX#"):
                self.store.delete(r["pk"], r["sk"])
        return {"disconnected": row["name"]}

    def delete_account(self, caller, body):
        if caller["kind"] != "app":
            raise ApiError(403, "Delete your account from the Weybig Developer app, not from an agent.")
        email = self._profile(caller["user"]).get("email", "")
        expected = email or "delete"
        if str(body.get("confirm") or "").strip().lower() != expected:
            raise ApiError(400, "To delete your account, confirm with your email address." if email
                           else "To delete this account, confirm with the word DELETE.")
        for row in self.store.query("USER#" + caller["user"]):
            if row["sk"].startswith("KEY#"):
                self.store.delete("KEY#" + row["hash"], "KEY")
            if row["sk"].startswith("ENTRY#"):
                self.store.delete("COMP#" + row["competition"], "USER#" + caller["user"])
            self.store.delete(row["pk"], row["sk"])
        if email:
            # Short-lived sign-in records and the email lookup also hold the address.
            self.store.delete("EMAIL#" + email, "OWNER")
            self.store.delete("RATE#" + email, "CODES")
            self.store.delete("LOGIN#" + email, "CODE")
        self.count("accounts_deleted")
        return {"deleted": True, "email": email}



def from_environment():
    """AWS: TABLE, SIGNUP_TABLE, BREVO_API_KEY, FROM_EMAIL, GOOGLE_CLIENT_IDS. Locally: in memory, codes printed."""
    table = os.environ.get("TABLE")
    store = DynamoStore(table) if table else MemoryStore()
    key, sender = os.environ.get("BREVO_API_KEY"), os.environ.get("FROM_EMAIL")
    mailer = BrevoMailer(key, sender) if key and sender else LogMailer()
    clients = [c for c in os.environ.get("GOOGLE_CLIENT_IDS", "").split(",") if c]
    signup_table = os.environ.get("SIGNUP_TABLE")
    signups = DynamoSignups(signup_table) if signup_table else MemorySignups()
    return Accounts(store, mailer, clients, signups)
