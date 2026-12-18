"""Решает все задачи из data/ своим ILS (ils.py) и пишет results.csv.

Для каждой задачи один запуск ILS с seed 42. В контрольных точках CHECKPOINTS
записываем лучшее допустимое решение на этот момент и время с начала запуска.
Задачи решаются параллельно в нескольких процессах; время каждой задачи своё.
Запуск только части задач: python solve.py E-n22 M-n200
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # иначе numpy в каждом процессе занимает много памяти
import csv, json, sys, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np, vrplib
from ils import Instance, ils

CHECKPOINTS = (500, 2000, 10000)
SEED = 42
WORKERS = 6  # сколько задач решается одновременно


def run(path, checkpoints=CHECKPOINTS, seed=SEED):
    file = Path(path)
    raw = vrplib.read_instance(file)
    dist = np.floor(raw['edge_weight'] + 0.5).astype(int)  # каждое ребро округляем до целого
    k = int(file.stem.split('-k')[1])
    ref = int(file.with_suffix('.sol').read_text().split()[-1])  # эталон: только для оценки
    start = time.perf_counter()
    inst = Instance(dist, raw['demand'], raw['capacity'], k)
    rows = []
    for it, cost, routes in ils(inst, checkpoints, seed):
        rows.append([file.stem, inst.n - 1, k, it, ref, cost, round(100 * (cost / ref - 1), 5),
                     round(time.perf_counter() - start, 3), json.dumps(routes)])
    return rows


if __name__ == '__main__':
    files = sorted(str(f) for f in Path('data').glob('*.vrp'))
    if len(sys.argv) > 1:
        files = [f for f in files if any(a in f for a in sys.argv[1:])]
    with open('results.csv', 'w', newline='') as out, ProcessPoolExecutor(WORKERS) as pool:
        w = csv.writer(out)
        w.writerow('name clients k iterations reference cost gap seconds routes'.split())
        for rows in pool.map(run, files):
            w.writerows(rows)
            out.flush()
            print(*rows[-1][:8], flush=True)
