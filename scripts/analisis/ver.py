"""Imprime resultados del perfilado por id: ver.py <json> ID [ID...] [--max N]"""
import json, sys
a = sys.argv[1:]; mx = 70
if '--max' in a: i = a.index('--max'); mx = int(a[i+1]); del a[i:i+2]
d = {r['id']: r for r in json.load(open(a[0], encoding='utf-8'))}
for k in a[1:]:
    r = d[k]; print(f"\n## {k} {r['titulo']}  ({r['segundos']}s)")
    if r['error']: print('ERROR', r['error']); continue
    print(' | '.join(r['columnas']))
    for f in r['filas'][:mx]: print(' | '.join(str(x) for x in f))
    if len(r['filas']) > mx: print(f'... +{len(r["filas"])-mx} filas')
