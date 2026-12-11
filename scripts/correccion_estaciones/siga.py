import json, urllib.request, time, os
U="https://siga.inta.gob.ar/VJaYmLWdaTdWaGIN.php?param_type=diario&param_value={}/01-01-{}/31-12-{}"
for s in [30,31,62,35,663,64]:
    out=[]
    for y in range(1995,2015):
        for a in range(3):
            try: out+=json.loads(urllib.request.urlopen(U.format(s,y,y),timeout=120).read() or b"[]"); break
            except Exception as e: print(s,y,e,flush=True); time.sleep(5)
        time.sleep(1)
    json.dump(out,open(f"/tmp/w/est/{s}.json","w")); print(s,len(out),flush=True)
