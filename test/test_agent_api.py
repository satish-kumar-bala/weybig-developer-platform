"""Checks the agent API without a running app: python -m unittest discover -s test -p "test_*.py"

Starts the MCP server the way Claude Code, Codex and Antigravity do (a child
process over stdio) and checks the CLI catalog commands.
"""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
MCP = [sys.executable, str(ROOT / "tool" / "weybig_mcp.py")]
CLI = [sys.executable, str(ROOT / "tool" / "weybig.py")]


def session(*messages, env=None):
    """Send JSON-RPC messages to a fresh server and return replies by id."""
    lines = "".join(json.dumps(m) + "\n" for m in messages)
    done = subprocess.run(MCP, input=lines, capture_output=True, text=True, encoding="utf-8",
                          timeout=60, env=env)
    replies = [json.loads(line) for line in done.stdout.splitlines() if line.strip()]
    return {r["id"]: r for r in replies}


def call(name, arguments=None, env=None):
    replies = session(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": name, "arguments": arguments or {}}},
        env=env,
    )
    return replies[2]["result"]


class AgentApi(unittest.TestCase):
    def test_handshake_and_tool_list(self):
        replies = session(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "no/such"},
            {"jsonrpc": "2.0", "id": 4, "method": "ping"},
        )
        self.assertEqual(replies[1]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(replies[1]["result"]["serverInfo"]["name"], "weybig-developer")
        names = {t["name"] for t in replies[2]["result"]["tools"]}
        self.assertEqual(names, {"weybig_overview", "weybig_list", "weybig_get", "weybig_check_links",
                                 "weybig_app_state", "weybig_app_action", "weybig_app_screenshot",
                                 "weybig_login", "weybig_login_finish", "weybig_me", "weybig_agents",
                                 "weybig_disconnect", "weybig_logout", "weybig_cost", "weybig_work",
                                 "weybig_work_change", "weybig_enter", "weybig_entries", "weybig_registrations", "weybig_competition", "weybig_results"})
        self.assertEqual(replies[3]["error"]["code"], -32601)
        self.assertEqual(replies[4]["result"], {})
        self.assertNotIn(None, replies)  # notification got no reply

    def test_catalog_tools_match_the_app_content(self):
        overview = json.loads(call("weybig_overview")["content"][0]["text"])
        self.assertEqual(overview["sections"]["marketing"], 15)
        self.assertEqual(overview["sections"]["basics"], 15)
        self.assertEqual({lab["lab"] for lab in overview["labs"]}, {"retrieval", "automation", "ads"})
        self.assertEqual([c["id"] for c in overview["competitions"]], ["hackathon", "marketing-competition", "six-or-seven-race"])
        topic = json.loads(call("weybig_get", {"section": "marketing", "id": "ads"})["content"][0]["text"])
        self.assertIn("Meta Ad Library", [t["name"] for t in topic["tools"]])
        self.assertTrue(topic["task"])
        help_items = json.loads(call("weybig_list", {"section": "help"})["content"][0]["text"])
        self.assertIn("resource-empty", [h["id"] for h in help_items])

    def test_errors_are_reported_not_crashing(self):
        missing = call("weybig_get", {"section": "marketing", "id": "nope"})
        self.assertTrue(missing["isError"])
        bad_link = call("weybig_check_links", {"ids": ["not-a-resource"]})
        self.assertTrue(bad_link["isError"])
        offline = call("weybig_app_state", env={"WEYBIG_CONTROL_TOKEN": "x" * 20, "WEYBIG_CONTROL_PORT": "9",
                                                 "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")})
        self.assertTrue(offline["isError"])
        self.assertIn("not running", offline["content"][0]["text"])

    def test_cli_catalog_commands(self):
        listed = subprocess.run(CLI + ["list", "marketing"], capture_output=True, text=True, timeout=60)
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual(len(json.loads(listed.stdout)), 15)
        wrong = subprocess.run(CLI + ["get", "marketing", "nope"], capture_output=True, text=True, timeout=60)
        self.assertNotEqual(wrong.returncode, 0)


if __name__ == "__main__":
    unittest.main()
