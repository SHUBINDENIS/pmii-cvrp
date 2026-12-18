import csv,json,vrplib,numpy as np
from pathlib import Path
rows=list(csv.DictReader(open('results.csv')))
assert len(rows)==135
for f in Path("data").glob("*.vrp"):
    x=vrplib.read_instance(f)
    d=np.floor(x["edge_weight"]+0.5).astype(int)
    a=[r for r in rows if r["name"]==f.stem]
    assert [r["stage"] for r in a]==["100","1000","4000"]
    for r in a:
        tours=json.loads(r["routes"])
        assert len(tours)==int(r["k"]) and all(tours)
        assert sorted(sum(tours,[]))==list(range(1,len(d)))
        assert all(x["demand"][t].sum()<=x["capacity"] for t in tours)
        assert sum(d[i,j] for t in tours for i,j in zip([0]+t,t+[0]))==int(r["cost"])
        assert int(r["reference"])==int(f.with_suffix(".sol").read_text().split()[-1])
print("135 solutions OK")
