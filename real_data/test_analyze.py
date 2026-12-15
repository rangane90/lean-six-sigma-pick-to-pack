import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from analyze import DEPOT, length, evaluate, generate

def wave(points):
    return {"id":"12345","planned":len(points)+1,"mapped":len(points),"stops":[
        {"id":str(i),"x":x,"y":y,"units":1} for i,(x,y) in enumerate(points)]}
class RouteTests(unittest.TestCase):
    def test_closed(self):
        self.assertEqual(length([(3,4)]),10)
        self.assertEqual(length([]),0)
    def test_same_stops_and_better(self):
        r=evaluate(wave([(5,0),(1,0),(4,0),(2,0)]))
        self.assertEqual(sorted(r["route"]),[0,1,2,3])
        self.assertLess(r["proposed"],r["base"])
        self.assertAlmostEqual(r["proposed"],length([r["points"][i] for i in r["route"]]),places=3)
    def test_fallback(self):
        r=evaluate(wave([(1,0),(3,0)]))
        self.assertTrue(r["kept"])
        self.assertEqual(r["proposed"],r["base"])
    def test_no_map(self):
        s=generate({"waves":[wave([])]})["summary"]
        self.assertEqual((s["compared"],s["planned"],s["coverage"]),(0,1,0))
    def test_conservation(self):
        w=wave([(1,2)]);w["mapped"]=0
        with self.assertRaisesRegex(ValueError, "do not reconcile"): evaluate(w)

    def test_bad_coordinate_and_duplicate_stop_rejected(self):
        for points, change, error in [
            ([(1,2)], lambda w: w["stops"][0].update(x=float("nan")), "Nonfinite"),
            ([(1,2),(4,2)], lambda w: w["stops"][1].update(id="0"), "duplicate stop"),
            ([(1,2)], lambda w: w["stops"][0].update(units=True), "Invalid stop quantity"),
        ]:
            with self.subTest(error=error):
                w=wave(points)
                change(w)
                with self.assertRaisesRegex(ValueError,error): evaluate(w)

    def test_duplicate_waves_and_summary_mismatch(self):
        w=wave([(1,2)])
        with self.assertRaisesRegex(ValueError, "Duplicate wave"):
            generate({"waves":[w,w]})
        with self.assertRaisesRegex(ValueError, "shared snapshot summary"):
            generate({"waves":[w], "summary":{"sharedWaves":1,"orderOnlyWaves":0,"pickOnlyWaves":0,
                     "pickUnits":8,"mappedPickUnits":1}})

    def test_portable_template_read_and_invalid_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            (path/"waves.json").write_text(json.dumps({"waves":[wave([(1,2),(4,2)])]}), encoding="utf-8")
            (path/"ids.json").write_text('["12345"]',encoding="utf-8")
            cmd=[sys.executable,"-X","utf8=0",str(Path(__file__).with_name("analyze.py")),
                 str(path/"waves.json"),str(path/"case.html"),"--ids",str(path/"ids.json")]
            env=dict(os.environ,LC_ALL="C",PYTHONCOERCECLOCALE="0",PYTHONUTF8="0")
            subprocess.run(cmd,check=True,env=env,capture_output=True)
            out=(path/"case.html").read_text(encoding="utf-8")
            self.assertIn('"pairedWaves":["12345"]',out)
            self.assertIn("·",out)
            (path/"ids.json").write_text('["12345","12345"]',encoding="utf-8")
            proc=subprocess.run(cmd,check=False,env=env,capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertIn(b"distinct snapshot wave IDs",proc.stderr)

    def test_committed_explorer_routes_and_source_hash(self):
        artifact=Path(__file__).with_name("index.html").read_text(encoding="utf-8")
        data=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',artifact).group(1))
        self.assertRegex(data["snapshotSha256"],r"^[a-f0-9]{64}$")
        self.assertEqual(data["pairedWaves"],[w["id"] for w in data["waves"]])
        self.assertEqual(len(data["waves"]),7)
        self.assertEqual(data["summary"]["planned"],215192)
        self.assertEqual(data["summary"]["coverage"],191583)
        for wave in data["waves"]:
            self.assertEqual(sorted(wave["route"]),list(range(len(wave["points"]))))
            self.assertLessEqual(wave["proposed"],wave["base"])
        self.assertIn("https://rangane90.github.io/rangane90/workforce/warehouse-case/",artifact)

if __name__=="__main__":unittest.main()
