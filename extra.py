"""Дополнительный опыт: худшая задача из results.csv, тот же ILS с тем же seed, но 50 000 итераций.
Seed тот же, поэтому первые 10 000 итераций совпадают с основным запуском,
и разница объясняется только числом итераций. В общие средние не входит."""
import csv, json, time
from solve import run, CHECKPOINTS

rows = [r for r in csv.DictReader(open('results.csv')) if int(r['iterations']) == CHECKPOINTS[-1]]
worst = max(rows, key=lambda r: float(r['gap']))['name']
out = run(f'data/{worst}.vrp', checkpoints=(10000, 20000, 50000))
for r in out:
    print(*r[:8])
json.dump([dict(zip('name clients k iterations reference cost gap seconds'.split(), r[:8])) | {'routes': json.loads(r[8])}
           for r in out], open('extra.json', 'w'), ensure_ascii=False)
