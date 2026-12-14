"""Step 1 of the account design: sign-in, agent login and keys, four ways.

Runs the real API on a local port with an in-memory store and a mailer that keeps
the code, then drives it over HTTP, through the CLI and through MCP.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tool"))
import weybig_accounts  # noqa: E402
import weybig_api  # noqa: E402


class Accounts(unittest.TestCase):
    counter = __import__("itertools").count(1)
    @classmethod
    def setUpClass(cls):
        cls.mailer = weybig_accounts.LogMailer()
        weybig_api._ACCOUNTS = weybig_accounts.Accounts(weybig_accounts.MemoryStore(), cls.mailer)
        cls.server = weybig_api.serve(port=0)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/v1"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        weybig_api._ACCOUNTS = None

    def call(self, method, path, body=None, key=None):
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as r:
                raw = r.read()
                return r.status, json.loads(raw) if raw else None, r.headers.get("Cache-Control")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null"), e.headers.get("Cache-Control")

    def sign_in(self, email=None, key=None):
        """An account is found by its verified email (needed for agents and competitions)."""
        email = email or f"user{next(self.counter)}@example.com"
        self.assertEqual(self.call("POST", "/auth/email/start", {"email": email})[0], 200)
        status, body, _ = self.call("POST", "/auth/email/verify",
                                    {"email": email, "code": self.mailer.sent[email], "device": "Test phone"}, key)
        self.assertEqual(status, 200, body)
        return body["key"]

    def connect_agent(self, phone, name="Claude Code"):
        _, started, _ = self.call("POST", "/login/code", {"name": name})
        self.assertEqual(self.call("POST", "/login/approve", {"code": started["user_code"]}, phone)[0], 200)
        _, done, _ = self.call("POST", "/login/token", {"device_code": started["device_code"]})
        return done["key"]

    def test_phone_keeps_the_work_agents_send_changes(self):
        store = weybig_api._ACCOUNTS.store
        phone = self.sign_in()
        user = self.call("GET", "/me", key=phone)[1]["user"]
        work = {"basics": {"agents": {"completed": True}}, "hackathons": {"agents": {"paused": True}}}
        # Without an agent, nothing is kept on our side.
        status, body, _ = self.call("PUT", "/me/snapshot", {"work": work}, phone)
        self.assertEqual((status, body["stored"]), (200, False))
        self.assertIsNone(store.get("USER#" + user, "SNAPSHOT"))
        agent = self.connect_agent(phone)
        self.assertEqual(self.call("PUT", "/me/snapshot", {"work": work}, agent)[0], 403)  # only the phone shares
        self.assertTrue(self.call("PUT", "/me/snapshot", {"work": work}, phone)[1]["stored"])
        _, seen, _ = self.call("GET", "/me/work", key=agent)
        self.assertEqual(seen["work"], work)
        # Changes are checked like a tap on the screen.
        bad = [({"type": "complete", "section": "basics", "id": "automation", "choice": 0}, 400),  # wrong answer
               ({"type": "complete", "section": "basics", "id": "nope", "choice": 0}, 404),
               ({"type": "complete", "section": "hackathons", "id": "agents", "choice": 0}, 400),
               ({"type": "draft", "id": "agents", "text": "evidence"}, 409),  # paused on the phone
               ({"type": "draft", "id": "robotics", "text": "   "}, 400),
               ({"type": "draft", "id": "robotics", "text": "x" * 20001}, 413),
               ({"type": "explode", "section": "basics", "id": "agents"}, 400)]
        for change, expected in bad:
            self.assertEqual(self.call("POST", "/me/inbox", change, agent)[0], expected, change)
        ok = [{"type": "complete", "section": "basics", "id": "automation", "choice": 1},
              {"type": "draft", "id": "robotics", "text": "Measured 92% on the test set."},
              {"type": "resume", "section": "hackathons", "id": "agents"}]
        for change in ok:
            self.assertEqual(self.call("POST", "/me/inbox", change, agent)[0], 200, change)
        self.assertEqual(self.call("GET", "/me/inbox", key=agent)[0], 403)  # only the phone receives
        _, inbox, _ = self.call("GET", "/me/inbox", key=phone)
        self.assertEqual([c["type"] for c in inbox["changes"]], ["complete", "draft", "resume"])
        self.assertEqual(inbox["changes"][0]["from"], "Claude Code")
        self.assertEqual(len(self.call("GET", "/me/work", key=agent)[1]["pending"]), 3)
        self.assertEqual(self.call("DELETE", "/me/inbox", {"ids": [c["change_id"] for c in inbox["changes"]]}, phone)[0], 200)
        self.assertEqual(self.call("GET", "/me/inbox", key=phone)[1]["changes"], [])
        # Disconnecting the last agent removes the shared copy and anything waiting.
        self.call("POST", "/me/inbox", ok[1], agent)
        agent_id = next(a["id"] for a in self.call("GET", "/me/agents", key=phone)[1]["agents"] if a["kind"] == "agent")
        self.assertEqual(self.call("DELETE", "/me/agents/" + agent_id, key=phone)[0], 200)
        left = [k for k in store.items if k[0] == "USER#" + user and k[1].startswith(("SNAPSHOT", "INBOX#"))]
        self.assertEqual(left, [])

    def test_agents_and_competitions_need_the_email(self):
        # No account (no email): nothing to connect an agent to, nothing to enter with.
        self.assertEqual(self.call("POST", "/login/approve", {"code": "ABC-DEF"})[0], 401)
        self.assertEqual(self.call("POST", "/me/entries", {"competition": "hackathon"})[0], 401)
        self.assertEqual(self.call("POST", "/auth/device", {})[0], 404)  # no silent accounts any more
        key = self.sign_in("entrant@example.com")
        _, entered, _ = self.call("POST", "/me/entries", {"competition": "hackathon"}, key)
        self.assertEqual((entered["entered"], entered["already"], entered["email"]),
                         ("Weybig Hackathon", False, "entrant@example.com"))
        self.assertTrue(self.call("POST", "/me/entries", {"competition": "hackathon"}, key)[1]["already"])
        self.assertEqual(self.call("POST", "/me/entries", {"competition": "nope"}, key)[0], 404)
        agent = self.connect_agent(key, "Codex")
        self.assertEqual(self.call("POST", "/me/entries", {"competition": "marketing-competition"}, agent)[0], 200)
        _, mine, _ = self.call("GET", "/me/entries", key=agent)
        self.assertEqual(sorted(e["competition"] for e in mine["entries"]), ["hackathon", "marketing-competition"])
        self.assertEqual(self.call("DELETE", "/me/entries/hackathon", key=agent)[0], 403)  # the person withdraws
        self.assertEqual(self.call("DELETE", "/me/entries/hackathon", key=key)[0], 200)
        self.assertEqual(self.call("DELETE", "/me/entries/hackathon", key=key)[0], 404)
        store = weybig_api._ACCOUNTS.store
        self.assertEqual(len([k for k in store.items if k[0].startswith("COMP#")
                              and store.items[k]["email"] == "entrant@example.com"]), 1)
        self.assertEqual(self.call("DELETE", "/me", {"confirm": "entrant@example.com"}, key)[0], 200)
        self.assertEqual([k for k, v in store.items.items() if v.get("email") == "entrant@example.com"], [])

    def test_same_email_same_account_on_two_phones(self):
        phone1 = self.sign_in("mover@example.com")
        phone2 = self.sign_in("mover@example.com")
        user1 = self.call("GET", "/me", key=phone1)[1]["user"]
        self.assertTrue(user1.startswith("u_"))
        self.assertEqual(self.call("GET", "/me", key=phone2)[1]["user"], user1)
        # A phone signed in to one email must sign out before using another.
        self.assertEqual(self.call("POST", "/auth/email/start", {"email": "other@example.com"})[0], 200)
        status, body, _ = self.call("POST", "/auth/email/verify", {"email": "other@example.com",
                                    "code": self.mailer.sent["other@example.com"]}, phone2)
        self.assertEqual(status, 409, body)

    def approve_next_login(self, app_key, code):
        status, body, _ = self.call("POST", "/login/approve", {"code": code}, app_key)
        self.assertEqual(status, 200, body)

    def test_email_sign_in(self):
        self.assertEqual(self.call("POST", "/auth/email/start", {"email": "not-an-email"})[0], 400)
        email = "learner1@example.com"
        status, body, cache = self.call("POST", "/auth/email/start", {"email": " Learner1@Example.com "})
        self.assertEqual((status, body["email"], cache), (200, email, "no-store"))
        code = self.mailer.sent[email]
        # Proving an email without a phone account first is also allowed (a new phone).
        wrong = "000000" if code != "000000" else "111111"
        self.assertEqual(self.call("POST", "/auth/email/verify", {"email": email, "code": wrong})[0], 400)
        status, body, _ = self.call("POST", "/auth/email/verify", {"email": email, "code": code})
        self.assertEqual(status, 200)
        self.assertTrue(body["key"].startswith("wbk_"))
        # A code works once.
        self.assertEqual(self.call("POST", "/auth/email/verify", {"email": email, "code": code})[0], 400)
        status, me, _ = self.call("GET", "/me", key=body["key"])
        self.assertEqual((status, me["email"], me["has_email"], me["signed_in_as"]), (200, email, True, "app"))

    def test_limits(self):
        email = "limits@example.com"
        for _ in range(5):
            self.assertEqual(self.call("POST", "/auth/email/start", {"email": email})[0], 200)
        self.assertEqual(self.call("POST", "/auth/email/start", {"email": email})[0], 429)
        email = "tries@example.com"
        self.call("POST", "/auth/email/start", {"email": email})
        code = self.mailer.sent[email]
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            self.assertEqual(self.call("POST", "/auth/email/verify", {"email": email, "code": wrong})[0], 400)
        self.assertEqual(self.call("POST", "/auth/email/verify", {"email": email, "code": code})[0], 429)

    def test_agent_login_and_rules(self):
        app_key = self.sign_in("learner2@example.com")
        status, started, _ = self.call("POST", "/login/code", {"name": "Claude Code"})
        self.assertEqual(status, 200)
        self.assertRegex(started["user_code"], r"^[A-Z2-9]{3}-[A-Z2-9]{3}$")
        device = {"device_code": started["device_code"]}
        self.assertEqual(self.call("POST", "/login/token", device)[1], {"status": "waiting"})
        self.assertEqual(self.call("POST", "/login/approve", {"code": "AAA-AAA"}, app_key)[0], 404)
        self.approve_next_login(app_key, started["user_code"].lower().replace("-", ""))  # typed loosely
        _, listed, _ = self.call("GET", "/me/agents", key=app_key)
        self.assertIn("Claude Code", [a["name"] for a in listed["agents"]], "shown as soon as it is approved")
        status, token, _ = self.call("POST", "/login/token", device)
        self.assertEqual((status, token["status"], token["email"]), (200, "connected", "learner2@example.com"))
        self.assertTrue(token["user"].startswith("u_"))
        agent_key = token["key"]
        self.assertEqual(self.call("POST", "/login/token", device)[0], 400)  # the key is handed out once
        _, me, _ = self.call("GET", "/me", key=agent_key)
        self.assertEqual((me["signed_in_as"], me["key_name"]), ("agent", "Claude Code"))
        # An agent cannot approve another agent or delete the account (decision 3).
        _, other, _ = self.call("POST", "/login/code", {"name": "Other"})
        self.assertEqual(self.call("POST", "/login/approve", {"code": other["user_code"]}, agent_key)[0], 403)
        self.assertEqual(self.call("DELETE", "/me", {"confirm": "learner2@example.com"}, agent_key)[0], 403)
        _, listing, _ = self.call("GET", "/me/agents", key=app_key)
        names = sorted(a["name"] for a in listing["agents"])
        self.assertEqual(names, ["Claude Code", "Test phone"])
        agent_id = next(a["id"] for a in listing["agents"] if a["kind"] == "agent")
        self.assertEqual(self.call("DELETE", f"/me/agents/{agent_id}", key=app_key)[0], 200)
        self.assertEqual(self.call("GET", "/me", key=agent_key)[0], 401)  # disconnected at once

    def test_delete_account(self):
        email = "leaver@example.com"
        app_key = self.sign_in(email)
        self.assertEqual(self.call("DELETE", "/me", {"confirm": "wrong@example.com"}, app_key)[0], 400)
        self.assertEqual(self.call("DELETE", "/me", {"confirm": email}, app_key)[0], 200)
        self.assertEqual(self.call("GET", "/me", key=app_key)[0], 401)
        rows = [k for k in weybig_api._ACCOUNTS.store.items if email in k[0]]
        self.assertEqual(rows, [], "every row holding the email is removed")
        left = [v for v in weybig_api._ACCOUNTS.store.items.values() if v.get("email") == email]
        self.assertEqual(left, [], "no profile keeps the email")

    def test_bad_requests(self):
        self.assertEqual(self.call("GET", "/me")[0], 401)
        self.assertEqual(self.call("GET", "/me", key="wbk_made_up")[0], 401)
        self.assertEqual(self.call("POST", "/auth/email/start", b"{not json")[0], 400)
        self.assertEqual(self.call("POST", "/auth/email/start", b"[1]")[0], 400)
        self.assertEqual(self.call("GET", "/auth/email/start")[0], 405)
        self.assertEqual(self.call("POST", "/login/token", {"device_code": "nope"})[0], 400)
        self.assertEqual(self.call("POST", "/auth/google", {"id_token": "x"})[0], 503)  # not switched on
        self.assertEqual(self.call("POST", "/nothing/here")[0], 404)

    def cli(self, env, *args):
        return subprocess.run([sys.executable, str(ROOT / "tool" / "weybig.py"), *args], capture_output=True,
                              text=True, env=env, timeout=60)

    def test_cli_journey(self):
        app_key = self.sign_in("cli@example.com")
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, "WEYBIG_API": self.base, "WEYBIG_HOME": folder}
            self.assertNotEqual(self.cli(env, "whoami").returncode, 0)  # not signed in yet
            started = self.cli(env, "login", "--start", "--name", "Codex")
            self.assertEqual(started.returncode, 0, started.stderr)
            code = json.loads(started.stdout)["code"]
            waiting = self.cli(env, "login", "--finish")
            self.assertEqual(waiting.returncode, 1)
            self.assertFalse(json.loads(waiting.stdout)["connected"])
            self.approve_next_login(app_key, code)
            done = self.cli(env, "login", "--finish")
            self.assertEqual(done.returncode, 0, done.stderr)
            saved = json.loads((Path(folder) / "credentials.json").read_text())
            self.assertNotIn(saved["key"], done.stdout + started.stdout)  # the key is never printed
            me = json.loads(self.cli(env, "whoami").stdout)
            self.assertEqual((me["email"], me["key_name"]), ("cli@example.com", "Codex"))
            agents = json.loads(self.cli(env, "agents").stdout)["agents"]
            self.assertEqual(len(agents), 2)
            sent = self.cli(env, "work", "answer", "basics", "automation", "1")
            self.assertEqual(sent.returncode, 0, sent.stderr)
            self.assertNotEqual(self.cli(env, "work", "answer", "basics", "automation", "0").returncode, 0)
            self.assertEqual(self.cli(env, "work", "draft", "robotics", "--text", "Evidence here").returncode, 0)
            self.assertEqual(self.cli(env, "work", "pause", "marketing", "social").returncode, 0)
            self.assertEqual(json.loads(self.cli(env, "enter", "hackathon").stdout)["entered"], "Weybig Hackathon")
            self.assertEqual(len(json.loads(self.cli(env, "entries").stdout)["entries"]), 1)
            self.assertEqual(len(json.loads(self.cli(env, "competitions").stdout)), 3)
            pending = json.loads(self.cli(env, "work").stdout)["pending"]
            self.assertEqual([c["type"] for c in pending], ["complete", "draft", "pause"])
            self.assertEqual(self.cli(env, "logout").returncode, 0)
            self.assertFalse((Path(folder) / "credentials.json").exists())
            self.assertEqual(self.call("GET", "/me", key=saved["key"])[0], 401)
            gone = self.cli(env, "whoami")
            self.assertIn("Not signed in", gone.stderr)

    def test_mcp_journey(self):
        app_key = self.sign_in("mcp@example.com")
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, "WEYBIG_API": self.base, "WEYBIG_HOME": folder}

            def mcp(*calls):
                lines = [{"jsonrpc": "2.0", "id": 0, "method": "initialize",
                          "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": "test", "version": "1"}}}]
                lines += [{"jsonrpc": "2.0", "id": i + 1, "method": "tools/call",
                           "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls)]
                out = subprocess.run([sys.executable, str(ROOT / "tool" / "weybig_mcp.py")], env=env, timeout=120,
                                     input="\n".join(json.dumps(x) for x in lines) + "\n", capture_output=True,
                                     text=True, encoding="utf-8")
                return [json.loads(x)["result"] for x in out.stdout.splitlines()[1:]]

            first = mcp(("weybig_me", {}), ("weybig_login", {"name": "Antigravity"}))
            self.assertTrue(first[0]["isError"])
            code = json.loads(first[1]["content"][0]["text"])["code"]
            self.approve_next_login(app_key, code)
            done = mcp(("weybig_login_finish", {}), ("weybig_me", {}), ("weybig_agents", {}))
            self.assertTrue(json.loads(done[0]["content"][0]["text"])["connected"])
            self.assertEqual(json.loads(done[1]["content"][0]["text"])["key_name"], "Antigravity")
            self.assertEqual(len(json.loads(done[2]["content"][0]["text"])["agents"]), 2)
            work = mcp(("weybig_work_change", {"type": "complete", "section": "marketing", "id": "social",
                                               "choice": 0}),
                       ("weybig_work_change", {"type": "complete", "section": "marketing", "id": "social",
                                               "choice": 3}),
                       ("weybig_work", {}))
            self.assertFalse(work[0].get("isError"))
            self.assertTrue(work[1]["isError"])
            self.assertEqual(len(json.loads(work[2]["content"][0]["text"])["pending"]), 1)
            entered = mcp(("weybig_enter", {"competition": "marketing-competition"}), ("weybig_entries", {}))
            self.assertFalse(entered[0].get("isError"))
            self.assertEqual(len(json.loads(entered[1]["content"][0]["text"])["entries"]), 1)
            out = mcp(("weybig_logout", {}), ("weybig_me", {}))
            self.assertFalse(out[0].get("isError"))
            self.assertTrue(out[1]["isError"])


if __name__ == "__main__":
    unittest.main()


class WebsiteRegistrations(Accounts):
    """Since 13-Dec-2026 people register on weybig.com; in the app the same verified email shows the
    registration, and can withdraw (team leader) or leave the team (a member, = decline)."""

    def setUp(self):
        self.signups = weybig_api._ACCOUNTS.signups
        self.signups.items.clear()

    def website_row(self, comp, email, members=(), **extra):
        row = {"pk": f"{comp}#EMAIL#{email}", "product": comp, "email": email, "firstName": "Asha",
               "position": 7, "verified": True, "createdAt": "2026-12-13T10:00:00Z",
               "team": {"name": "Byte Club", "members": [{"name": n, "email": e} for n, e in members]}, **extra}
        self.signups.put(row)
        for _, e in members:
            if e:
                self.signups.put({"pk": f"{comp}#MEMBER#{e}", "leader": email, "product": comp})
        return row

    def test_leader_sees_and_withdraws(self):
        self.website_row("hackathon", "lead1@example.com", [("Ravi", "ravi1@example.com")])
        key = self.sign_in("lead1@example.com")
        status, body, _ = self.call("GET", "/me/registrations", key=key)
        self.assertEqual(status, 200, body)
        [r] = body["registrations"]
        self.assertEqual((r["competition"], r["role"], r["status"], r["team"], r["members"], r["number"]),
                         ("hackathon", "leader", "registered", "Byte Club", ["Ravi"], 7))
        status, body, _ = self.call("DELETE", "/me/registrations/hackathon", key=key)
        self.assertEqual((status, body["done"], body["already"]), (200, "withdrawn", False))
        row = self.signups.get("hackathon#EMAIL#lead1@example.com")
        self.assertTrue(row["withdrawn"])
        self.assertEqual(row["team"]["name"], "Byte Club")  # nothing else changed on the website row
        self.assertEqual(self.call("GET", "/me/registrations", key=key)[1]["registrations"][0]["status"], "withdrawn")
        self.assertTrue(self.call("DELETE", "/me/registrations/hackathon", key=key)[1]["already"])

    def test_member_sees_team_and_leaves(self):
        self.website_row("six-or-seven-race", "lead2@example.com",
                         [("Meera", "meera2@example.com"), ("Kiran", "kiran2@example.com")])
        key = self.sign_in("meera2@example.com")
        [r] = self.call("GET", "/me/registrations", key=key)[1]["registrations"]
        self.assertEqual((r["competition"], r["role"], r["leader"], r["name"]),
                         ("six-or-seven-race", "member", "Asha", "The 6 or 7 Race"))
        status, body, _ = self.call("DELETE", "/me/registrations/six-or-seven-race", key=key)
        self.assertEqual((status, body["done"]), (200, "left_team"))
        row = self.signups.get("six-or-seven-race#EMAIL#lead2@example.com")
        self.assertEqual([m["name"] for m in row["team"]["members"]], ["Kiran"])
        self.assertFalse(row.get("withdrawn"))
        self.assertIsNone(self.signups.get("six-or-seven-race#MEMBER#meera2@example.com"))
        self.assertEqual(self.call("GET", "/me/registrations", key=key)[1]["registrations"], [])

    def test_each_competition_is_separate(self):
        self.website_row("hackathon", "both3@example.com")
        self.website_row("marketing-competition", "both3@example.com")
        key = self.sign_in("both3@example.com")
        got = {r["competition"] for r in self.call("GET", "/me/registrations", key=key)[1]["registrations"]}
        self.assertEqual(got, {"hackathon", "marketing-competition"})
        self.call("DELETE", "/me/registrations/marketing-competition", key=key)
        self.assertFalse(self.signups.get("hackathon#EMAIL#both3@example.com").get("withdrawn"))

    def test_no_registration_and_stale_member_link(self):
        key = self.sign_in("nobody4@example.com")
        self.assertEqual(self.call("GET", "/me/registrations", key=key)[1]["registrations"], [])
        self.assertEqual(self.call("DELETE", "/me/registrations/hackathon", key=key)[0], 404)
        self.assertEqual(self.call("DELETE", "/me/registrations/not-a-thing", key=key)[0], 404)
        # a member link whose leader later removed them from the team counts for nothing
        self.website_row("hackathon", "lead5@example.com")
        self.signups.put({"pk": "hackathon#MEMBER#gone5@example.com", "leader": "lead5@example.com"})
        key = self.sign_in("gone5@example.com")
        self.assertEqual(self.call("GET", "/me/registrations", key=key)[1]["registrations"], [])

    def test_needs_sign_in(self):
        self.assertEqual(self.call("GET", "/me/registrations")[0], 401)
