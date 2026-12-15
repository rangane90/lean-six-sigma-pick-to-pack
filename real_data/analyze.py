"""Generate a standalone Lean case from the audited shared footwear-wave export."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import hypot, isfinite
import re
from pathlib import Path

DEPOT = (0, 0)
WAVE_ID = re.compile(r"[A-Za-z0-9._-]{1,32}\Z")

def length(points, depot=DEPOT):
    path = [depot, *points, depot]
    return sum(hypot(a[0]-b[0], a[1]-b[1]) for a,b in zip(path,path[1:]))

def validated(wave):
    key, planned, mapped, stops = (wave[k] for k in ("id", "planned", "mapped", "stops"))
    if not isinstance(key, str) or not WAVE_ID.fullmatch(key):
        raise ValueError(f"Invalid wave ID: {key!r}")
    if type(mapped) is not int or type(planned) is not int or not 0 <= mapped <= planned:
        raise ValueError(f"Invalid mapped or planned quantity in wave {key}")
    ids, points, units = set(), [], 0
    for stop in stops:
        name, amount = stop["id"], stop["units"]
        if not isinstance(name, str) or not name.strip() or name in ids:
            raise ValueError(f"Invalid or duplicate stop ID in wave {key}")
        if type(amount) is not int or amount < 0:
            raise ValueError(f"Invalid stop quantity in wave {key}")
        try:
            x, y = float(stop["x"]), float(stop["y"])
        except (ValueError, TypeError, OverflowError):
            raise ValueError(f"Nonfinite stop coordinate in wave {key}") from None
        if not (isfinite(x) and isfinite(y)):
            raise ValueError(f"Nonfinite stop coordinate in wave {key}")
        ids.add(name)
        points.append((x, y))
        units += amount
    if units != mapped:
        raise ValueError(f"Stop quantities do not reconcile to mapped units in wave {key}")
    return key, planned, mapped, points


def evaluate(wave, depot=DEPOT):
    return evaluate_points(*validated(wave), depot)


def evaluate_points(key, planned, mapped, pts, depot):
    before = length(pts,depot)
    remaining = list(range(len(pts)))
    nearest, pos = [], depot
    while remaining:
        i = min(remaining, key=lambda n:(hypot(pts[n][0]-pos[0],pts[n][1]-pos[1]),n))
        nearest.append(i)
        remaining.remove(i)
        pos = pts[i]
    new = length([pts[n] for n in nearest],depot)
    return {"id":key,"planned":planned,"mapped":mapped,"points":pts,
            "base":round(before,3),"proposed":round(min(before,new),3),
            "route":nearest if new < before else list(range(len(pts))),"kept":new >= before}

def generate(data):
    records = [validated(w) for w in data["waves"]]
    if len(records) != len({w[0] for w in records}):
        raise ValueError("Duplicate wave ID in shared snapshot")
    depot = tuple(min((p[i] for *_, points in records for p in points), default=DEPOT[i]) for i in range(2))
    all_rows = [evaluate_points(*w, depot) for w in records]
    if "summary" in data:
        summary = data["summary"]
        if (len(all_rows) != sum(summary[k] for k in ("sharedWaves", "orderOnlyWaves", "pickOnlyWaves"))
                or sum(r["planned"] for r in all_rows) != summary["pickUnits"]
                or sum(r["mapped"] for r in all_rows) != summary["mappedPickUnits"]):
            raise ValueError("Wave counts or quantities do not reconcile to the shared snapshot summary")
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
    snapshot = args.waves.read_bytes()
    data=generate(json.loads(snapshot))
    data["snapshotSha256"] = sha256(snapshot).hexdigest()
    print(json.dumps(data["summary"],indent=2))
    lookup={w["id"]:w for w in data["waves"]}
    if args.ids:
        raw=args.ids.read_text(encoding="utf-8").strip()
        ids=list(map(str,json.loads(raw) if raw.startswith("[") else raw.split()))
        if not ids or len(ids) != len(set(ids)) or not all(i in lookup for i in ids):
            p.error("--ids must contain a nonempty list of distinct snapshot wave IDs")
        data["waves"]=[lookup[x] for x in ids]
        data["pairedWaves"] = ids
    else:
        data["waves"]=sorted(data["waves"],key=lambda w:(w["base"]-w["proposed"],w["id"]),reverse=True)[:100]
        data["pairedWaves"] = []
    serialized=json.dumps(data,ensure_ascii=True,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    html=Path(__file__).with_name("template.html").read_text(encoding="utf-8")
    args.output.write_text(html.replace("__CASE_DATA__",serialized),encoding="utf-8",newline="\n")
