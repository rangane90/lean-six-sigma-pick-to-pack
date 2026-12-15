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
        with self.assertRaises(AssertionError): evaluate(w)
if __name__=="__main__":unittest.main()
