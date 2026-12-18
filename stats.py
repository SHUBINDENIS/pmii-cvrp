"""Сводные таблицы: число задач, средний gap %, среднее время с, число совпадений с эталоном."""
import csv, statistics as st
from solve import CHECKPOINTS

rows = list(csv.DictReader(open('results.csv')))


def show(label, a):
    if a:
        print(f"{label:<10} {len(a):>3} {st.mean(float(r['gap']) for r in a):7.2f} %"
              f" {st.mean(float(r['seconds']) for r in a):7.2f} с {sum(float(r['gap']) == 0 for r in a):>4}")


print('итерации')
for c in CHECKPOINTS:
    show(str(c), [r for r in rows if int(r['iterations']) == c])
last = [r for r in rows if int(r['iterations']) == CHECKPOINTS[-1]]
print('серии')
for g in 'EFMP':
    show(g, [r for r in last if r['name'][0] == g])
print('клиентов')
for lo, hi in [(0, 49), (50, 99), (100, 200)]:
    show(f'{lo}-{hi}', [r for r in last if lo <= int(r['clients']) <= hi])
print('худшие')
for r in sorted(last, key=lambda r: -float(r['gap']))[:5]:
    print(r['name'], r['clients'], r['cost'], r['reference'], r['gap'], r['seconds'])
