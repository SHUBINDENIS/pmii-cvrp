"""Независимая проверка всех решений из results.csv."""
import csv, json, vrplib, numpy as np
from pathlib import Path
from solve import CHECKPOINTS

rows = list(csv.DictReader(open('results.csv')))
files = sorted(Path('data').glob('*.vrp'))
assert len(rows) == len(files) * len(CHECKPOINTS)
for f in files:
    x = vrplib.read_instance(f)
    d = np.floor(x['edge_weight'] + 0.5).astype(int)
    a = [r for r in rows if r['name'] == f.stem]
    assert [int(r['iterations']) for r in a] == list(CHECKPOINTS)
    for r in a:
        tours = json.loads(r['routes'])
        assert len(tours) == int(r['k']) and all(tours)                     # ровно k непустых маршрутов
        assert sorted(sum(tours, [])) == list(range(1, len(d)))             # каждый клиент ровно один раз
        assert all(x['demand'][t].sum() <= x['capacity'] for t in tours)    # нет перегруза
        assert sum(d[i, j] for t in tours for i, j in zip([0] + t, t + [0])) == int(r['cost'])
        assert int(r['reference']) == int(f.with_suffix('.sol').read_text().split()[-1])
        assert int(r['cost']) >= int(r['reference'])                        # лучше оптимума быть не может
print(len(rows), 'solutions OK')
