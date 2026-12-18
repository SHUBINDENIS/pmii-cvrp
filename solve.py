from pathlib import Path
import pyvrp as p, vrplib, numpy as np, time, json, csv

def run(file):
    name=file.stem
    k=int(name.split('-k')[1])
    raw=vrplib.read_instance(file)
    mat=np.floor(raw['edge_weight']+0.5).astype(int)
    d=p.read(file,round_func=lambda x:np.floor(x+0.5).astype(int))
    d=d.replace(vehicle_types=[d.vehicle_type(0).replace(num_available=k)])
    best=float('inf')
    start=time.perf_counter()
    for j,budget in enumerate([100,1000,4000]):
        result=p.solve(d,p.stop.MaxIterations(budget),seed=42+j,collect_stats=False)
        if result.is_feasible() and result.cost()<best:
            paths=[[a.idx+1 for a in route if a.is_client()] for route in result.best.routes()]
            assert sorted(sum(paths,[]))==list(range(1,raw['dimension']))
            assert len(paths)<=k and all(raw['demand'][r].sum()<=raw['capacity'] for r in paths)
            cost=sum(int(mat[i,h]) for r in paths for i,h in zip([0]+r,r+[0]))
            assert cost==result.cost()
            while len(paths)<k:
                delta,m,h=min((int(mat[u,0]+mat[0,v]-mat[u,v]),m,h)
                              for m,t in enumerate(paths)
                              for h,(u,v) in enumerate(zip(t,t[1:]),1))
                t=paths.pop(m)
                paths.extend([t[:h],t[h:]])
                cost+=delta
            if cost<best:
                best=cost
                routes=paths
        elapsed=time.perf_counter()-start
        ref=int(file.with_suffix('.sol').read_text().split()[-1])
        yield [name,len(mat)-1,k,budget,ref,best,round(100*(best/ref-1),5),round(elapsed,5),json.dumps(routes if best<float('inf') else [])]

if __name__=='__main__':
    with open('results.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow('name clients k stage reference cost gap seconds routes'.split())
        for f in sorted(Path('data').glob('*.vrp')):
            try:
                w.writerows(run(f))
                out.flush()
            except Exception:
                import traceback
                traceback.print_exc()
