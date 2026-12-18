import csv,json,statistics as st
rows=list(csv.DictReader(open('results.csv')))
for stage in ('100','1000','4000'):
 a=[r for r in rows if r['stage']==stage]
 def stats(a):
  if a: print(len(a),round(st.mean(float(r['gap']) for r in a),3),round(st.mean(float(r['seconds']) for r in a),3),sum(float(r['gap'])==0 for r in a))
 stats(a)
for g in 'EFMP': stats([r for r in a if r['name'][0]==g])
for l,h in [(0,49),(50,99),(100,200)]: stats([r for r in a if l<=int(r['clients'])<=h])
for r in sorted(a,key=lambda r:-float(r['gap']))[:5]:print(list(r.values())[:-1])
print([(r['name'],r['stage']) for r in rows if len(json.loads(r['routes']))!=int(r['k']) or float(r['gap'])<0])
