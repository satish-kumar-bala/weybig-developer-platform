"""Weybig Developer web API: plain HTTP + JSON that any tool or AI agent can call.

Run it on this computer:

    python tool/weybig_api.py            # http://127.0.0.1:8790/v1
    python tool/weybig_api.py --port 9000 --host 0.0.0.0

The same code runs online on AWS Lambda (lambda_handler below), so a hosted
address such as https://api.weybig.com/v1 answers exactly like the local one.

Read-only and public: lessons, challenges, marketing topics, help, competitions
and free resources from assets/catalog.json. No keys, no login.
Endpoints are listed at /v1 and described for tools at /v1/openapi.json.
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from urllib.parse import urlsplit, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weybig_catalog  # noqa: E402
import weybig_accounts  # noqa: E402

VERSION = "1.0.0"
SECTIONS = list(weybig_catalog.SECTIONS)
CORS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
}
SECTION_HELP = {
    "learn": "Technical and marketing lessons",
    "labs": "Hands-on exercises by topic",
    "challenges": "Technical and marketing projects",
    "basics": "Practice lessons (15 subjects)",
    "hackathons": "Practice hackathon challenges",
    "marketing": "Marketing topics",
    "help": "Help topics",
    "competitions": "Live Weybig competitions and how to register",
    "resources": "Free resources and in-app labs",
}


def openapi(base="/v1"):
    item = {"type": "object", "additionalProperties": True}
    error = {"type": "object", "properties": {"error": {"type": "string"}}}

    def ok(desc, schema):
        return {"description": desc, "content": {"application/json": {"schema": schema}}}

    section = {"name": "section", "in": "path", "required": True,
               "schema": {"type": "string", "enum": SECTIONS},
               "description": "; ".join(f"{k}: {v}" for k, v in SECTION_HELP.items())}
    return {
        "openapi": "3.1.0",
        "info": {"title": "Weybig Developer API", "version": VERSION,
                 "description": "Free lessons, hackathon and marketing practice, competitions and free resources "
                                "from the Weybig Developer app. Read-only, no key needed."},
        "servers": [{"url": base}],
        "paths": {
            "/": {"get": {"operationId": "overview", "summary": "What the app contains",
                          "responses": {"200": ok("Sections, competitions, labs and endpoints", item)}}},
            "/{section}": {"get": {"operationId": "listItems", "summary": "Items in a section", "parameters": [section],
                                   "responses": {"200": ok("Items with id, name and title",
                                                           {"type": "object", "properties": {
                                                               "section": {"type": "string"},
                                                               "count": {"type": "integer"},
                                                               "items": {"type": "array", "items": item}}}),
                                                 "404": ok("Unknown section", error)}}},
            "/{section}/{id}": {"get": {"operationId": "getItem", "summary": "One item in full, with its resources",
                                        "parameters": [section, {"name": "id", "in": "path", "required": True,
                                                                 "schema": {"type": "string"}}],
                                        "responses": {"200": ok("The item", item), "404": ok("Not found", error)}}},
            "/resources/{id}/check": {"get": {
                "operationId": "checkResource",
                "summary": "Visit one resource link now: ok, check-in-browser (site blocks scripts) or broken",
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "responses": {"200": ok("Link check result", item), "404": ok("Not a resource with a link", error)}}},
        },
    }


_ACCOUNTS = None
ACCOUNT_ROOTS = {"auth", "login", "me", "results"}
MAX_BODY = 64 * 1024


def accounts():
    global _ACCOUNTS
    if _ACCOUNTS is None:
        _ACCOUNTS = weybig_accounts.from_environment()
    return _ACCOUNTS


def account_route(method, parts, headers, body):
    """Sign-in, agent login and the signed-in participant. Never cached."""
    service = accounts()
    if len(body or b"") > MAX_BODY:
        raise weybig_accounts.ApiError(413, "The request is too large.")
    try:
        data = json.loads(body) if body else {}
    except ValueError:
        raise weybig_accounts.ApiError(400, "The request body must be JSON.")
    if not isinstance(data, dict):
        raise weybig_accounts.ApiError(400, "The request body must be a JSON object.")
    def maybe():
        return service.caller(headers) if headers.get("authorization") else None

    open_routes = {
        ("POST", "auth/email/start"): service.email_start,
        ("POST", "auth/email/verify"): lambda d: service.email_verify(d, maybe()),
        ("POST", "auth/google"): lambda d: service.google(d, maybe()),
        ("POST", "login/code"): service.login_code,
        ("POST", "login/token"): service.login_token,
    }
    joined = "/".join(parts)
    if parts[0] == "results":
        if method != "GET" or len(parts) != 2:
            raise weybig_accounts.ApiError(404, "Use GET /v1/results/{competition id}.")
        return 200, service.results(parts[1])
    if (method, joined) in open_routes:
        return 200, open_routes[(method, joined)](data)
    if not any(p == joined for (_, p) in open_routes) and not joined.startswith("me") and joined != "login/approve":
        raise weybig_accounts.ApiError(404, "Not found. See /v1 for the endpoints.")
    if any(p == joined for (_, p) in open_routes):
        raise weybig_accounts.ApiError(405, "Use POST for this address.")
    caller = service.caller(headers)
    if (method, joined) == ("POST", "login/approve"):
        return 200, service.login_approve(caller, data)
    if (method, joined) == ("GET", "me"):
        return 200, service.me(caller)
    if (method, joined) == ("DELETE", "me"):
        return 200, service.delete_account(caller, data)
    if (method, joined) == ("GET", "me/agents"):
        return 200, service.agents(caller)
    work_routes = {
        ("PUT", "me/snapshot"): lambda: service.put_snapshot(caller, data),
        ("GET", "me/work"): lambda: service.work(caller),
        ("POST", "me/inbox"): lambda: service.send_change(caller, data),
        ("GET", "me/inbox"): lambda: service.inbox(caller),
        ("DELETE", "me/inbox"): lambda: service.ack(caller, data),
        ("POST", "me/entries"): lambda: service.enter(caller, data),
        ("GET", "me/entries"): lambda: service.entries(caller),
        ("GET", "me/registrations"): lambda: service.registrations(caller),
    }
    if (method, joined) in work_routes:
        return 200, work_routes[(method, joined)]()
    if len(parts) >= 3 and parts[:2] == ["me", "competitions"]:
        comp = parts[2]
        if method == "GET" and len(parts) == 3:
            return 200, service.competition(caller, comp)
        if method == "POST" and len(parts) == 4 and parts[3] == "appeal":
            return 200, service.appeal(caller, comp, data)
        if method == "POST" and len(parts) == 6 and parts[3] == "rounds":
            action = {"start": lambda: service.start_round(caller, comp, parts[4]),
                      "answers": lambda: service.answer_round(caller, comp, parts[4], data),
                      "submission": lambda: service.submit_work(caller, comp, parts[4], data)}.get(parts[5])
            if action:
                return 200, action()
    if method == "DELETE" and len(parts) == 3 and parts[:2] == ["me", "registrations"]:
        return 200, service.leave_registration(caller, parts[2])
    if method == "DELETE" and len(parts) == 3 and parts[:2] == ["me", "entries"]:
        return 200, service.withdraw(caller, parts[2])
    if method == "DELETE" and len(parts) == 3 and parts[:2] == ["me", "agents"]:
        return 200, service.disconnect(caller, parts[2])
    raise weybig_accounts.ApiError(404, "Not found. See /v1 for the endpoints.")


def route(method, path, headers=None, body=b""):
    """Answer one request. Returns (status, body as a dict)."""
    if method == "OPTIONS":
        return 204, None
    parts = [unquote(p) for p in path.split("/") if p]
    if not parts or parts[0] != "v1":
        return 404, {"error": "Not found. Start at /v1"}
    parts = parts[1:]
    if parts and parts[0] in ACCOUNT_ROOTS:
        headers = {k.lower(): v for k, v in (headers or {}).items()}
        try:
            return account_route(method, parts, headers, body)
        except weybig_accounts.ApiError as error:
            return error.status, {"error": error.message}
    if parts and parts[0] not in SECTIONS and parts != ["openapi.json"]:
        return 404, {"error": f"Unknown section {parts[0]!r}. Use one of: {', '.join(SECTIONS)}"}
    if method != "GET":
        return 405, {"error": "Only GET is supported for content. It is read-only."}
    data = weybig_catalog.load()
    if not parts:
        body = weybig_catalog.overview(data)
        body["api"] = {"version": VERSION, "openapi": "/v1/openapi.json", "endpoints": [
            "GET /v1", "GET /v1/{section}", "GET /v1/{section}/{id}", "GET /v1/resources/{id}/check",
            "GET /v1/openapi.json", "POST /v1/auth/email/start", "POST /v1/auth/email/verify",
            "POST /v1/auth/google", "POST /v1/login/code", "POST /v1/login/token", "POST /v1/login/approve",
            "GET /v1/me", "DELETE /v1/me", "GET /v1/me/agents", "DELETE /v1/me/agents/{id}",
            "PUT /v1/me/snapshot", "GET /v1/me/work", "POST /v1/me/inbox", "GET /v1/me/inbox",
            "DELETE /v1/me/inbox", "POST /v1/me/entries", "GET /v1/me/entries",
            "DELETE /v1/me/entries/{id}", "GET /v1/me/registrations", "DELETE /v1/me/registrations/{id}",
            "GET /v1/me/competitions/{id}", "POST /v1/me/competitions/{id}/rounds/{round}/start",
            "POST /v1/me/competitions/{id}/rounds/{round}/answers",
            "POST /v1/me/competitions/{id}/rounds/{round}/submission", "POST /v1/me/competitions/{id}/appeal",
            "GET /v1/results/{id}"],
            "sections": SECTION_HELP}
        return 200, body
    if parts == ["openapi.json"]:
        return 200, openapi()
    section = parts[0]
    if section not in SECTIONS:
        return 404, {"error": f"Unknown section {section!r}. Use one of: {', '.join(SECTIONS)}"}
    if len(parts) == 1:
        items = weybig_catalog.list_items(section, data)
        return 200, {"section": section, "count": len(items), "items": items}
    if len(parts) == 2:
        try:
            return 200, weybig_catalog.get_item(section, parts[1], data)
        except ValueError as error:
            return 404, {"error": str(error)}
    if len(parts) == 3 and section == "resources" and parts[2] == "check":
        try:
            return 200, weybig_catalog.check_links([parts[1]], data)[0]
        except ValueError as error:
            return 404, {"error": str(error)}
    return 404, {"error": "Not found. See /v1 for the endpoints."}


def cache_control(path):
    parts = [p for p in path.split("/") if p]
    return "no-store" if len(parts) > 1 and parts[1] in ACCOUNT_ROOTS else "public, max-age=300"


def lambda_handler(event, context=None):
    """AWS Lambda entry (function URL or API Gateway HTTP API, payload 2.0)."""
    http = event.get("requestContext", {}).get("http", {})
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        import base64
        raw = base64.b64decode(raw)
    raw = raw.encode("utf-8") if isinstance(raw, str) else raw
    path = event.get("rawPath", "/")
    status, body = route(http.get("method", "GET"), path, event.get("headers") or {}, raw)
    return {"statusCode": status,
            "headers": {**CORS, "Content-Type": "application/json; charset=utf-8",
                        "Cache-Control": cache_control(path)},
            "body": "" if body is None else json.dumps(body, ensure_ascii=False)}


class Handler(BaseHTTPRequestHandler):
    server_version = "WeybigAPI/" + VERSION

    def answer(self):
        length = min(int(self.headers.get("Content-Length") or 0), MAX_BODY + 1)
        raw = self.rfile.read(length) if length else b""
        path = urlsplit(self.path).path
        headers = dict(self.headers.items())
        status, body = route(self.command, path, headers, raw)
        payload = b"" if body is None else json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        for k, v in CORS.items():
            self.send_header(k, v)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", cache_control(path))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)

    do_GET = do_OPTIONS = do_POST = do_PUT = do_DELETE = answer

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))


def serve(host="127.0.0.1", port=8790):
    server = ThreadingHTTPServer((host, port), Handler)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8790)
    args = parser.parse_args()
    server = serve(args.host, args.port)
    print(f"Weybig Developer API on http://{args.host}:{server.server_port}/v1", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
