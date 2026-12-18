from solve import *
f=Path("data/M-n200-k16.vrp")
d=p.read(f,round_func=lambda x:np.floor(x+0.5).astype(int))
d=d.replace(vehicle_types=[d.vehicle_type(0).replace(num_available=16)])
r=p.solve(d,p.stop.MaxIterations(20000),seed=45,collect_stats=False)
routes=[[a.idx+1 for a in route if a.is_client()] for route in r.best.routes()]
x=vrplib.read_instance(f)
mat=np.floor(x["edge_weight"]+0.5).astype(int)
assert len(routes)==16 and sorted(sum(routes,[]))==list(range(1,200))
assert all(x["demand"][t].sum()<=x["capacity"] for t in routes)
assert sum(mat[i,j] for t in routes for i,j in zip([0]+t,t+[0]))==r.cost()
print(r.cost(),r.runtime)
Path("extra.json").write_text(json.dumps(dict(cost=r.cost(),seconds=r.runtime,routes=routes)))
