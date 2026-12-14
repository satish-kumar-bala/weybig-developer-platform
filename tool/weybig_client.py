"""Talks to the Weybig Developer API for the CLI and the MCP server.

The participant's key is kept in ~/.weybig/credentials.json (or $WEYBIG_HOME),
never printed. The API address is the live one unless WEYBIG_API is set.
"""
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

LIVE_API = "https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1"


class ClientError(Exception):
    pass


def api_base():
    return os.environ.get("WEYBIG_API", LIVE_API).rstrip("/")


def home():
    return Path(os.environ.get("WEYBIG_HOME") or Path.home() / ".weybig")


def _read(name):
    path = home() / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write(name, value):
    folder = home()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _remove(name):
    try:
        (home() / name).unlink()
    except OSError:
        pass


def credentials():
    saved = _read("credentials.json")
    return saved if saved and saved.get("api") == api_base() else None


def call(method, path, body=None, signed_in=False):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if signed_in:
        saved = credentials()
        if not saved:
            raise ClientError("Not signed in. Run `weybig login` first.")
        headers["Authorization"] = "Bearer " + saved["key"]
    request = urllib.request.Request(api_base() + path, method=method, headers=headers,
                                     data=None if body is None else json.dumps(body).encode("utf-8"))
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        try:
            message = json.loads(error.read()).get("error")
        except ValueError:
            message = None
        if error.code == 401 and signed_in:
            _remove("credentials.json")
        raise ClientError(message or f"The Weybig API answered HTTP {error.code}.")
    except urllib.error.URLError as error:
        raise ClientError(f"Could not reach the Weybig API ({error.reason}). Check your internet connection.")
    return json.loads(raw) if raw else {}


# ── agent login ─────────────────────────────────────────────────────────────
def login_start(name):
    started = call("POST", "/login/code", {"name": name})
    _write("pending_login.json", {"api": api_base(), "device_code": started["device_code"],
                                  "user_code": started["user_code"],
                                  "until": time.time() + started["expires_in"]})
    return {"code": started["user_code"], "instructions": started["instructions"],
            "expires_in_minutes": started["expires_in"] // 60,
            "next": "When it is typed in the app, run `weybig login --finish`."}


def login_finish(wait_seconds=0, interval=3):
    pending = _read("pending_login.json")
    if not pending or pending.get("api") != api_base():
        raise ClientError("No login is waiting. Run `weybig login` first.")
    deadline = time.time() + wait_seconds
    while True:
        if time.time() > pending["until"]:
            _remove("pending_login.json")
            raise ClientError("This login code has expired. Run `weybig login` again.")
        result = call("POST", "/login/token", {"device_code": pending["device_code"]})
        if result.get("status") == "connected":
            _write("credentials.json", {"api": api_base(), "key": result["key"], "email": result["email"],
                                        "name": result["name"]})
            _remove("pending_login.json")
            return {"connected": True, "email": result["email"], "as": result["name"]}
        if time.time() >= deadline:
            return {"connected": False, "code": pending["user_code"],
                    "waiting_for": "the code to be typed in the app (account icon, Connect an agent)"}
        time.sleep(interval)


def logout():
    if not credentials():
        return {"signed_out": True, "note": "This computer was not signed in."}
    try:
        call("DELETE", "/me/agents/current", signed_in=True)
    finally:
        _remove("credentials.json")
    return {"signed_out": True}


def whoami():
    return call("GET", "/me", signed_in=True)


def agents():
    return call("GET", "/me/agents", signed_in=True)


def disconnect(key_id):
    return call("DELETE", "/me/agents/" + key_id, signed_in=True)


# Step 2: the phone keeps the work. Agents read the copy the phone shares and send changes,
# which the phone saves the next time the app is open.
def work():
    return call("GET", "/me/work", signed_in=True)


def send_change(change):
    return call("POST", "/me/inbox", change, signed_in=True)


# Competitions: entering needs the account's verified email.
def enter(competition):
    return call("POST", "/me/entries", {"competition": competition}, signed_in=True)


def entries():
    return call("GET", "/me/entries", signed_in=True)


# Registrations made on weybig.com, found by the account's verified email (read-only for agents:
# withdrawing, leaving a team or declining is done in the app by the participant).
def registrations():
    return call("GET", "/me/registrations", signed_in=True)


# One competition for the signed-in person (stage, rounds, finalist, results, certificate) and the public results.
# Read-only: taking a round, submitting and appealing are done by the participant in the app.
def competition(competition_id):
    return call("GET", f"/me/competitions/{competition_id}", signed_in=True)


def results(competition_id):
    return call("GET", f"/results/{competition_id}")
