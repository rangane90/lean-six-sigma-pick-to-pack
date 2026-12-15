"""Generate a standalone Lean case from the audited shared footwear-wave export."""
from argparse import ArgumentParser
import json
from math import hypot
from pathlib import Path

DEPOT = (0, 0)
COMPANION = "https://rangane90.github.io/rangane90/workforce/warehouse-case/"

def length(points, depot=DEPOT):
    path = [depot, *points, depot]
    return sum(hypot(a[0]-b[0], a[1]-b[1]) for a,b in zip(path,path[1:]))

def evaluate(wave, depot=DEPOT):
    stops = wave["stops"]
    assert sum(s["units"] for s in stops) == wave["mapped"]
    assert len({s["id"] for s in stops}) == len(stops)
    assert 0 <= wave["mapped"] <= wave["planned"]
    pts = [(float(s["x"]),float(s["y"])) for s in stops]
    before = length(pts,depot)
    remaining = list(range(len(pts)))
    nearest, pos = [], depot
    while remaining:
        i = min(remaining, key=lambda n:(hypot(pts[n][0]-pos[0],pts[n][1]-pos[1]),n))
        nearest.append(i)
        remaining.remove(i)
        pos = pts[i]
    new = length([pts[n] for n in nearest],depot)
    assert sorted(nearest) == list(range(len(pts)))
    return {"id":str(wave["id"]),"planned":wave["planned"],"mapped":wave["mapped"],"points":pts,
            "base":round(before,3),"proposed":round(min(before,new),3),
            "route":nearest if new < before else list(range(len(pts))),"kept":new >= before}

def generate(data):
    stops = [stop for w in data["waves"] for stop in w["stops"]]
    depot = (min(float(s["x"]) for s in stops), min(float(s["y"]) for s in stops)) if stops else DEPOT
    all_rows = [evaluate(w,depot) for w in data["waves"]]
    compared = [r for r in all_rows if len(r["points"]) >= 2]
    base = sum(r["base"] for r in compared)
    proposed = sum(r["proposed"] for r in compared)
    summary = {"waves":len(all_rows),"compared":len(compared),
               "improved":sum(r["proposed"] < r["base"] for r in compared),
               "coverage":sum(r["mapped"] for r in all_rows),
               "planned":sum(r["planned"] for r in all_rows),"base":base,"proposed":proposed}
    return {"summary":summary,"waves":all_rows,"anchor":depot}

if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("waves",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--ids",type=Path,help="JSON array or whitespace-delimited wave IDs to embed in the explorer")
    args=p.parse_args()
    data=generate(json.loads(args.waves.read_text()))
    print(json.dumps(data["summary"],indent=2))
    lookup={w["id"]:w for w in data["waves"]}
    if args.ids:
        raw=args.ids.read_text().strip()
        ids=list(dict.fromkeys(map(str,json.loads(raw) if raw.startswith("[") else raw.split())))
        data["waves"]=[lookup[x] for x in ids]
    else:
        data["waves"]=sorted(data["waves"],key=lambda w:(w["base"]-w["proposed"],w["id"]),reverse=True)[:100]
    serialized=json.dumps(data,ensure_ascii=True,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    html=Path(__file__).with_name("template.html").read_text()
    args.output.write_text(html.replace("__CASE_DATA__",serialized),encoding="utf-8")
