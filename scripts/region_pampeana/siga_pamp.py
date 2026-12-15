# Baja datos diarios 1995-2014 de estaciones convencionales INTA (SIGA, API pública) de la región pampeana
import json, urllib.request, time, os, sys
U="https://siga.inta.gob.ar/fWUuD5VjGN1Y6eMh.php?param_type=diario&param_value={}/01-01-{}/31-12-{}"
IDS=[int(x) for x in sys.argv[1:]] or [34,63,663,35,37,66,64,36,65,9,33,38,32,53,54,49,48,50,30,31,62]
OUT="/tmp/p/est"
for s in IDS:
    if os.path.exists(f"{OUT}/{s}.json"): continue
    out=[]
    for y in range(1995,2015):
        for a in range(4):
            try: out+=json.loads(urllib.request.urlopen(U.format(s,y,y),timeout=180).read() or b"[]"); break
            except Exception as e: print(s,y,e,flush=True); time.sleep(10)
        time.sleep(1)
    out=[{k:r.get(k) for k in ("fechaHora","tempAbrigo150Max","tempAbrigo150Min","precDiaPlub","HMedia81420")} for r in out]
    json.dump(out,open(f"{OUT}/{s}.json","w")); print(s,len(out),flush=True)
