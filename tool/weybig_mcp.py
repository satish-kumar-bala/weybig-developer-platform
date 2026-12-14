"""Weybig Developer MCP server for coding agents (Claude Code, Codex, Antigravity...).

Runs over stdio with no dependencies beyond Python 3.9+:

    python tool/weybig_mcp.py

Catalog tools read the app's lessons, challenges, marketing topics, help and
free resources, and check resource links. They need no running app.
App tools drive a running control build (see CONTROLS.md) and need the
WEYBIG_CONTROL_TOKEN environment variable; WEYBIG_CONTROL_PORT is optional.
Setup for each agent: docs/AGENT_API.md.
"""
import base64
import json
import os
from pathlib import Path
import sys
import tempfile
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weybig_client  # noqa: E402
import weybig_catalog  # noqa: E402
from weybig import app_request  # noqa: E402

SERVER = {"name": "weybig-developer", "version": "0.1.0"}
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
SECTION = {"type": "string", "enum": list(weybig_catalog.SECTIONS),
           "description": "basics = Practice lessons, hackathons = practice challenges, marketing = marketing "
                          "topics, help = help topics, competitions = live events, resources = free resources and labs"}

TOOLS = [
    {"name": "weybig_overview",
     "description": "What the Weybig Developer app contains: section sizes, the live competitions and the hands-on labs.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_list",
     "description": "List the items in one section of the app, with their IDs.",
     "inputSchema": {"type": "object", "properties": {"section": SECTION}, "required": ["section"]}},
    {"name": "weybig_get",
     "description": "Get one item in full: a lesson, challenge brief, marketing topic, help topic, competition or "
                    "resource. Its free resources are included.",
     "inputSchema": {"type": "object", "properties": {"section": SECTION, "id": {"type": "string"}},
                     "required": ["section", "id"]}},
    {"name": "weybig_check_links",
     "description": "Visit resource addresses and report each as ok, check-in-browser (the site refuses scripts) "
                    "or broken. Give resource IDs, or none to check every link (takes about 20 seconds).",
     "inputSchema": {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}}}}},
    {"name": "weybig_app_state",
     "description": "Current screen of the running Weybig app (control build): its title, items, fields and results.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_app_action",
     "description": "Do one thing in the running app, like a person tapping it, and get the resulting screen. "
                    "choose <id>: tap a tab (basics, hackathons, marketing, help), an item, an answer (answer-0), "
                    "a resource, copy-<resource>, report-<resource>, help-<topic>, register, draft, pause, resume, "
                    "delete, confirm, cancel. open <lab>: retrieval, automation or ads. set <field> <value>: "
                    "hypothesis, input, findings or evidence; on the account screen email, code or agent-code. Account "
                    "screen: choose account, send-code, verify, change-email, connect, refresh, disconnect-<id>, "
                    "sign-out, delete-account. Competition page: choose register-<id>, signin-<id>, "
                    "leave-<id>, round-<round>, appeal-<id>, rules, instagram. In a timed round: choose "
                    "<question id>-<option number>, set answer-<question id> <text>, choose send, then done. "
                    "In a submission: set submission, link, ai-use, then choose submit. run, save, back, retry.",
     "inputSchema": {"type": "object", "properties": {
         "action": {"type": "string", "enum": ["choose", "open", "set", "run", "save", "back", "retry"]},
         "id": {"type": "string"},
         "field": {"type": "string", "description": "hypothesis, input, findings, evidence, email, code, "
                   "agent-code, submission, link, ai-use, appeal, or answer-<question id> in a timed round",
                   "pattern": "^(hypothesis|input|findings|evidence|email|code|agent-code|submission|link|ai-use|"
                              "appeal|answer-[a-z0-9-]+)$",
                   "examples": ["hypothesis", "input", "findings", "evidence", "email", "code", "agent-code",
                                "submission", "link", "ai-use", "appeal"]},
         "value": {"type": "string"}}, "required": ["action"]}},
    {"name": "weybig_login",
     "description": "Start connecting this computer to the participant's Weybig Developer account. Returns a "
                    "short code: tell the participant to open the Weybig Developer app, tap the account icon, "
                    "then Connect an agent, and type it. Then call weybig_login_finish.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string",
                     "description": "How this agent is shown in the app, for example Claude Code"}}}},
    {"name": "weybig_login_finish",
     "description": "Finish the login after the participant typed the code. Waits up to 60 seconds; call again "
                    "if it is still waiting.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_me",
     "description": "Which Weybig Developer account this computer is signed in to.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_agents",
     "description": "Devices and agents connected to the participant's account, with their ids.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_disconnect",
     "description": "Disconnect one device or agent from the account by its id (from weybig_agents).",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "weybig_work",
     "description": "The participant's work as their phone last shared it (lessons completed, practice drafts, "
                    "paused items, saved labs), plus changes sent but not yet saved on the phone. The phone "
                    "keeps the work; nothing is stored online unless an agent is connected.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_work_change",
     "description": "Send one change to the participant's phone; it is saved there the next time the app is "
                    "open. type complete: answer a basics or marketing lesson's question (choice is the index "
                    "from weybig_get; a wrong answer is refused, like on screen). type draft: save a hackathon "
                    "practice draft (text = evidence and limitations). pause, resume, delete: one item's work.",
     "inputSchema": {"type": "object", "properties": {
         "type": {"type": "string", "enum": ["complete", "draft", "pause", "resume", "delete"]},
         "section": {"type": "string", "enum": ["basics", "marketing", "hackathons"]},
         "id": {"type": "string"},
         "choice": {"type": "integer"},
         "text": {"type": "string"}}, "required": ["type", "id"]}},
    {"name": "weybig_enter",
     "description": "Enter one of the real competitions (ids from weybig_overview, competitions) with the "
                    "account's verified email. Ask the participant before entering them.",
     "inputSchema": {"type": "object", "properties": {"competition": {"type": "string"}},
                     "required": ["competition"]}},
    {"name": "weybig_entries",
     "description": "Competitions the participant has entered.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_registrations",
     "description": "The participant's competition registrations made on weybig.com (Hackathon, Marketing "
                    "Competition, The 6 or 7 Race), found by the account's verified email: team, members, "
                    "leader or member, registered or withdrawn. Read-only: withdrawing is done in the app.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_competition",
     "description": "One competition for the participant: stage, rounds (open, closed, their team's part), "
                    "finalist or not, results, appeal and certificate. Read-only: rounds are taken, work is "
                    "submitted and appeals are sent by the participant in the app.",
     "inputSchema": {"type": "object", "properties": {"competition": {"type": "string"}},
                     "required": ["competition"]}},
    {"name": "weybig_results",
     "description": "A competition's published results: places, teams, first names and prizes.",
     "inputSchema": {"type": "object", "properties": {"competition": {"type": "string"}},
                     "required": ["competition"]}},
    {"name": "weybig_logout",
     "description": "Disconnect this computer from the participant's account.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "weybig_cost",
     "description": "Staff only (needs the Weybig AWS profile): measured AWS cost and usage of the Weybig "
                    "Developer platform for a month: the AWS bill, the budget, requests, saves, emails and the "
                    "list-price value before free tiers.",
     "inputSchema": {"type": "object", "properties": {"month": {"type": "string", "description": "YYYY-MM"}}}},
    {"name": "weybig_app_screenshot",
     "description": "A PNG screenshot of the running app's current screen.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def text(value):
    return {"content": [{"type": "text", "text": json.dumps(value, indent=2, ensure_ascii=False)}]}


def port():
    return int(os.environ.get("WEYBIG_CONTROL_PORT", "8778"))


def call(name, args):
    if name == "weybig_overview":
        return text(weybig_catalog.overview())
    if name == "weybig_list":
        return text(weybig_catalog.list_items(args["section"]))
    if name == "weybig_get":
        return text(weybig_catalog.get_item(args["section"], args["id"]))
    if name == "weybig_check_links":
        return text(weybig_catalog.check_links(args.get("ids") or None))
    if name == "weybig_app_state":
        return text(app_request("state", {}, port()))
    if name == "weybig_app_action":
        action = args["action"]
        payload = {k: args[k] for k in ("id", "field", "value") if k in args}
        return text(app_request(action, payload, port()))
    if name == "weybig_login":
        return text(weybig_client.login_start(args.get("name") or "Coding agent"))
    if name == "weybig_login_finish":
        return text(weybig_client.login_finish(wait_seconds=int(args.get("wait_seconds", 60))))
    if name == "weybig_me":
        return text(weybig_client.whoami())
    if name == "weybig_agents":
        return text(weybig_client.agents())
    if name == "weybig_disconnect":
        return text(weybig_client.disconnect(args["id"]))
    if name == "weybig_work":
        return text(weybig_client.work())
    if name == "weybig_work_change":
        return text(weybig_client.send_change(args))
    if name == "weybig_enter":
        return text(weybig_client.enter(args["competition"]))
    if name == "weybig_entries":
        return text(weybig_client.entries())
    if name == "weybig_registrations":
        return text(weybig_client.registrations())
    if name == "weybig_competition":
        return text(weybig_client.competition(args["competition"]))
    if name == "weybig_results":
        return text(weybig_client.results(args["competition"]))
    if name == "weybig_logout":
        return text(weybig_client.logout())
    if name == "weybig_cost":
        import weybig_cost
        return text(weybig_cost.report(args.get("month")))
    if name == "weybig_app_screenshot":
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "screen.png"
            app_request("screenshot", {}, port(), path)
            data = base64.b64encode(path.read_bytes()).decode()
        return {"content": [{"type": "image", "data": data, "mimeType": "image/png"}]}
    raise KeyError(name)


def handle(message):
    method, params = message.get("method"), message.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {"protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
                "capabilities": {"tools": {}}, "serverInfo": SERVER,
                "instructions": "Weybig Developer: free lessons, hackathon and marketing practice, labs and free "
                                "resources. Start with weybig_overview."}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        name = params.get("name")
        if name not in {t["name"] for t in TOOLS}:
            raise LookupError(f"Unknown tool {name}")
        try:
            return call(name, params.get("arguments") or {})
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")
            return {"isError": True, "content": [{"type": "text", "text": f"App answered HTTP {error.code}: {detail}"}]}
        except urllib.error.URLError:
            return {"isError": True, "content": [{"type": "text", "text":
                    "The Weybig control app is not running on this computer. Start it as CONTROLS.md describes."}]}
        except (KeyError, ValueError, RuntimeError, OSError, weybig_client.ClientError) as error:
            return {"isError": True, "content": [{"type": "text", "text": str(error)}]}
    raise LookupError(f"Method not found: {method}")


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    out = sys.stdout
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            out.write(json.dumps(reply) + "\n")
            out.flush()
            continue
        if "id" not in message:  # A notification such as notifications/initialized.
            continue
        try:
            reply = {"jsonrpc": "2.0", "id": message["id"], "result": handle(message)}
        except LookupError as error:
            reply = {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": str(error)}}
        except Exception as error:  # Keep the server alive for the next request.
            reply = {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32603, "message": str(error)}}
        out.write(json.dumps(reply) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
