"""Command-line controls for Weybig Developer.

Two kinds of command:
  * App controls (state, choose, open, set, run, save, back, retry, screenshot)
    drive a running control build. They need WEYBIG_CONTROL_TOKEN.
  * Catalog commands (overview, list, get, check-links) read the app's content
    from assets/catalog.json. They need no running app and no token.
  * Account commands (login, whoami, agents, disconnect, logout) act on your
    Weybig Developer account through the live API. Start with `weybig login`.
"""
import argparse
import json
import os
import re
from pathlib import Path
import sys
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weybig_catalog  # noqa: E402
import weybig_client  # noqa: E402


def app_request(action, payload, port, path=None):
    """Send one action to the control build and return the resulting state."""
    token = os.environ.get("WEYBIG_CONTROL_TOKEN")
    if not token:
        raise RuntimeError("Set WEYBIG_CONTROL_TOKEN to the token used to launch the control app.")
    read = action in ("screenshot", "state")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/{action if read else 'action'}",
        data=None if read else json.dumps({"action": action, **payload}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
    if action == "screenshot":
        if not body.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Expected PNG")
        Path(path).write_bytes(body)
        return str(path)
    return json.loads(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8778)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("state", "run", "save", "back", "retry"):
        commands.add_parser(action)
    commands.add_parser("choose").add_argument("id")
    commands.add_parser("open").add_argument("id")
    edit = commands.add_parser("set")
    fields = ("input", "hypothesis", "findings", "evidence", "email", "code", "agent-code",
              "submission", "link", "ai-use", "appeal")

    def field_name(value):
        if value in fields or re.fullmatch(r"answer-[a-z0-9-]+", value):
            return value
        raise argparse.ArgumentTypeError(f"choose one of {', '.join(fields)} or answer-<question id>")
    edit.add_argument("field", type=field_name,
                      help="One of: " + ", ".join(fields) + ", or answer-<question id> in a timed round")
    edit.add_argument("value")
    commands.add_parser("screenshot").add_argument("path", type=Path)
    commands.add_parser("overview", help="What the app contains (no app needed)")
    commands.add_parser("list", help="Items in a section (no app needed)").add_argument(
        "section", choices=tuple(weybig_catalog.SECTIONS))
    get = commands.add_parser("get", help="One item with its resources (no app needed)")
    get.add_argument("section", choices=tuple(weybig_catalog.SECTIONS))
    get.add_argument("id")
    links = commands.add_parser("check-links", help="Visit every resource address and report problems")
    links.add_argument("ids", nargs="*", help="Resource IDs to check (default: all)")
    login = commands.add_parser("login", help="Connect this computer to your Weybig Developer account")
    login.add_argument("--name", default="Coding agent", help="How this agent is shown in the app")
    login.add_argument("--start", action="store_true", help="Only print the code (for agents)")
    login.add_argument("--finish", action="store_true", help="Finish a login started with --start")
    login.add_argument("--wait", type=int, default=600, help="Seconds to wait for the code to be typed")
    commands.add_parser("logout", help="Disconnect this computer from your account")
    commands.add_parser("whoami", help="Which account this computer is signed in to")
    commands.add_parser("agents", help="Devices and agents connected to your account")
    commands.add_parser("disconnect", help="Disconnect one device or agent").add_argument("id")
    work = commands.add_parser("work", help="Your work on the phone, and changes to send to it (online)")
    changes = work.add_subparsers(dest="change")
    changes.add_parser("show", help="The copy your phone shares, and changes still waiting")
    answer = changes.add_parser("answer", help="Answer a lesson's check question (choice from `get`)")
    answer.add_argument("section", choices=("basics", "marketing"))
    answer.add_argument("id")
    answer.add_argument("choice", type=int)
    draft = changes.add_parser("draft", help="Save a hackathon practice draft (evidence and limitations)")
    draft.add_argument("id")
    text = draft.add_mutually_exclusive_group(required=True)
    text.add_argument("--text")
    text.add_argument("--file", type=Path)
    for kind in ("pause", "resume", "delete"):
        one = changes.add_parser(kind, help=f"{kind.capitalize()} one item's work on the phone")
        one.add_argument("section", choices=("basics", "marketing", "hackathons"))
        one.add_argument("id")
    commands.add_parser("competitions", help="The real competitions and their status (no app needed)")
    commands.add_parser("enter", help="Enter a competition with your account's email").add_argument("id")
    commands.add_parser("entries", help="Competitions you have entered")
    commands.add_parser("registrations", help="Your weybig.com competition registrations, found by your email "
                                               "(withdrawing is done in the app)")
    commands.add_parser("competition", help="One competition for you: stage, rounds, finalist, results, "
                                             "certificate (taking part is done in the app)").add_argument("id")
    commands.add_parser("results", help="A competition's published results (no sign-in)").add_argument("id")
    cost = commands.add_parser("cost", help="Staff: measured AWS cost and usage of this platform")
    cost.add_argument("--month", help="YYYY-MM, default this month")
    args = parser.parse_args()
    try:
        if args.action == "login":
            if args.finish:
                result = weybig_client.login_finish(wait_seconds=0)
            else:
                started = weybig_client.login_start(args.name)
                print(json.dumps(started, indent=2), flush=True)
                if args.start:
                    return
                result = weybig_client.login_finish(wait_seconds=args.wait)
            print(json.dumps(result, indent=2))
            if not result.get("connected"):
                sys.exit(1)
            return
        if args.action in ("logout", "whoami", "agents"):
            print(json.dumps(getattr(weybig_client, args.action)(), indent=2))
            return
        if args.action == "work":
            kind = args.change or "show"
            if kind == "show":
                result = weybig_client.work()
            else:
                change = {"type": "complete" if kind == "answer" else kind, "id": args.id,
                          "section": getattr(args, "section", "hackathons")}
                if kind == "answer":
                    change["choice"] = args.choice
                if kind == "draft":
                    change["text"] = args.text if args.text is not None else args.file.read_text(encoding="utf-8")
                result = weybig_client.send_change(change)
            print(json.dumps(result, indent=2))
            return
        if args.action == "competitions":
            print(json.dumps(weybig_catalog.overview()["competitions"], indent=2))
            return
        if args.action == "enter":
            print(json.dumps(weybig_client.enter(args.id), indent=2))
            return
        if args.action == "entries":
            print(json.dumps(weybig_client.entries(), indent=2))
            return
        if args.action == "registrations":
            print(json.dumps(weybig_client.registrations(), indent=2))
            return
        if args.action == "competition":
            print(json.dumps(weybig_client.competition(args.id), indent=2))
            return
        if args.action == "results":
            print(json.dumps(weybig_client.results(args.id), indent=2))
            return
        if args.action == "cost":
            import weybig_cost
            print(json.dumps(weybig_cost.report(args.month), indent=2))
            return
        if args.action == "disconnect":
            print(json.dumps(weybig_client.disconnect(args.id), indent=2))
            return
        if args.action == "overview":
            result = weybig_catalog.overview()
        elif args.action == "list":
            result = weybig_catalog.list_items(args.section)
        elif args.action == "get":
            result = weybig_catalog.get_item(args.section, args.id)
        elif args.action == "check-links":
            result = weybig_catalog.check_links(args.ids or None)
            print(json.dumps(result, indent=2))
            broken = [r["id"] for r in result if r["verdict"] == "broken"]
            if broken:
                sys.exit(f"Broken: {', '.join(broken)}")
            return
        else:
            payload = {k: v for k, v in vars(args).items() if k not in ("port", "path", "action")}
            result = app_request(args.action, payload, args.port, getattr(args, "path", None))
            if args.action == "screenshot":
                print(result)
                return
        print(json.dumps(result, indent=2))
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode(errors='replace')}")
    except (OSError, ValueError, RuntimeError, weybig_client.ClientError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
