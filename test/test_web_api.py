"""Checks the web API over real HTTP: python -m unittest discover -s test -p "test_*.py" """
import json
from pathlib import Path
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tool"))
import weybig_api  # noqa: E402


class WebApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = weybig_api.serve(port=0)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path, method="GET"):
        request = urllib.request.Request(self.base + path, method=method)
        try:
            with urllib.request.urlopen(request, timeout=30) as r:
                raw = r.read()
                return r.status, dict(r.headers), json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), json.loads(e.read() or b"null")

    def test_overview_lists_everything(self):
        status, headers, body = self.get("/v1")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Access-Control-Allow-Origin"], "*")
        self.assertIn("charset=utf-8", headers["Content-Type"])
        self.assertEqual(body["sections"]["marketing"], 15)
        self.assertEqual(body["sections"]["resources"], 43)
        self.assertIn("GET /v1/{section}/{id}", body["api"]["endpoints"])

    def test_every_section_and_item_answers(self):
        for section in weybig_api.SECTIONS:
            status, _, listing = self.get(f"/v1/{section}")
            self.assertEqual(status, 200, section)
            self.assertEqual(listing["count"], len(listing["items"]))
            for item in listing["items"]:
                status, _, full = self.get(f"/v1/{section}/{item['id']}")
                self.assertEqual(status, 200, f"{section}/{item['id']}")
                self.assertEqual(full["id"], item["id"])

    def test_item_includes_resources_and_rupee_text(self):
        status, _, topic = self.get("/v1/marketing/ads")
        self.assertEqual(status, 200)
        self.assertIn("mkt-ad-library", [t["id"] for t in topic["tools"]])
        _, _, comp = self.get("/v1/competitions/marketing-competition")
        self.assertTrue(comp["facts"][0].startswith("₹10,000"))  # UTF-8 kept, not escaped

    def test_errors(self):
        self.assertEqual(self.get("/v1/nope")[0], 404)
        self.assertEqual(self.get("/v1/marketing/nope")[0], 404)
        self.assertEqual(self.get("/v1/resources/weybig-ads-lab/check")[0], 404)  # a lab has no link
        self.assertEqual(self.get("/v1/resources/not-real/check")[0], 404)
        self.assertEqual(self.get("/")[0], 404)
        self.assertEqual(self.get("/v1/marketing", method="POST")[0], 405)
        self.assertEqual(self.get("/v1/marketing", method="DELETE")[0], 405)
        self.assertEqual(self.get("/v1", method="OPTIONS")[0], 204)

    def test_link_check(self):
        status, _, result = self.get("/v1/resources/weybig-ekko/check")
        self.assertEqual(status, 200)
        self.assertIn(result["verdict"], ("ok", "check-in-browser", "broken"))
        self.assertEqual(result["url"], "https://weybig.com/ekko")

    def test_openapi_describes_every_path(self):
        status, _, spec = self.get("/v1/openapi.json")
        self.assertEqual(status, 200)
        self.assertEqual(spec["openapi"], "3.1.0")
        self.assertEqual(set(spec["paths"]), {"/", "/{section}", "/{section}/{id}", "/resources/{id}/check"})
        enum = spec["paths"]["/{section}"]["get"]["parameters"][0]["schema"]["enum"]
        self.assertEqual(enum, weybig_api.SECTIONS)

    def test_aws_lambda_entry_matches_local_server(self):
        event = {"rawPath": "/v1/marketing", "requestContext": {"http": {"method": "GET"}}}
        reply = weybig_api.lambda_handler(event)
        self.assertEqual(reply["statusCode"], 200)
        self.assertEqual(json.loads(reply["body"]), self.get("/v1/marketing")[2])
        missing = weybig_api.lambda_handler({"rawPath": "/v1/x", "requestContext": {"http": {"method": "GET"}}})
        self.assertEqual(missing["statusCode"], 404)


if __name__ == "__main__":
    unittest.main()
