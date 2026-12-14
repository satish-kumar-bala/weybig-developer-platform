import unittest,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tool"))
import weybig_api,weybig_catalog,weybig_mcp

class TopicStages(unittest.TestCase):
    def test_stage_topics_match_legacy_catalog_and_mcp(self):
        d=weybig_catalog.load()
        expected=[("technical",e["topic"],e["name"]) for e in d["events"] if e["enabled"]]+[("marketing",m["id"],m["name"]) for m in d["marketing"]]
        self.assertEqual(len(expected),30)
        for stage in ("learn","labs","challenges"):
            status,response=weybig_api.route("GET","/v1/"+stage)
            self.assertEqual(status,200)
            items=response["items"]
            self.assertEqual([(i["group"],i["id"],i["name"]) for i in items],expected)
            for _,key,name in expected:
                code,detail=weybig_api.route("GET",f"/v1/{stage}/{key}")
                self.assertEqual(code,200)
                self.assertEqual(detail["name"],name)
                self.assertIn({"learn":"question","labs":"labGuide","challenges":"brief"}[stage],detail)
                reply=weybig_mcp.call("weybig_get",dict(section=stage,id=key))
                self.assertEqual(json.loads(reply["content"][0]["text"]),detail)
