# Actualiza en los JSON de amenazas los índices de temperatura recalculados con NEX corregido por estaciones,
# y recalcula las clases de calor, estrés térmico y heladas (mismo método que deptos.py).
import numpy as np, json, sys, os
ENS=sys.argv[1]; OUT=sys.argv[2]; DRY=len(sys.argv)>3
z=np.load(ENS); Pw=np.load("/tmp/w/pesos.npz"); D=[k for k in Pw.files if k not in("lat","lon")]
assert np.allclose(z["lat"],Pw["lat"])
M=sorted({k.split("|")[0] for k in z.files if "|" in k})
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
TEMP=["tx35_djf","tx35","txx","fd","fd_late","frost_before_apr20","gdd10","mani_tx35_dj","mani_frost_oct"]
V={d:{m:{p:{i:float(np.nansum(z[f"{m}|{p}|{i}"]*Pw[d])) for i in TEMP} for p in P} for m in M} for d in D}
def ens(d,p,i):
    a=np.array([V[d][m][p][i] for m in M]); h=np.array([V[d][m]["historico"][i] for m in M]); c=a-h
    return dict(med=float(np.median(a)),cambio=float(np.median(c)),p10=float(np.percentile(c,10)),p90=float(np.percentile(c,90)),acuerdo=int(max((c>0).sum(),(c<0).sum())))
E={d:{p:{i:ens(d,p,i) for i in TEMP} for p in P} for d in D}
TH={"calor":[("tx35_djf",1)],"heladas":[("fd_late",1),("frost_before_apr20",1)]}
def score(d,p,t):
    s=[]
    for i,sg in TH[t]:
        allv=np.array([E[dd][pp][i]["med"]*sg for dd in D for pp in P]); v=E[d][p][i]["med"]*sg
        s.append((allv<v).mean()+0.5*(allv==v).mean())
    return float(np.mean(s))
S={d:{p:{t:score(d,p,t) for t in TH} for p in P} for d in D}
CL=["muy baja","baja","media","alta","muy alta"]
cortes={t:np.percentile([S[d][p][t] for d in D for p in P],[20,40,60,80]) for t in TH}
R=lambda x:round(x,1)
for d in sorted(D):
    f=f"{OUT}/amenazas_{d}.json"; J=json.load(open(f))
    for i in TEMP:
        e=J["indices"][i]; e["historico"]=R(E[d]["historico"][i]["med"])
        for p in P[1:]:
            x=E[d][p][i]; e[p].update({"valor":R(x["med"]),"cambio":R(x["cambio"]),"rango_cambio":[R(x["p10"]),R(x["p90"])],"modelos_de_acuerdo":f'{x["acuerdo"]}/5'})
    for t in TH:
        for p in P: J["amenazas"][t][p]=CL[int(np.searchsorted(cortes[t],S[d][p][t],side="right"))]
    if DRY: print(f"{d[:16]:16s}", " ".join(f"{i}={J['indices'][i]['historico']}" for i in ["tx35_djf","fd","fd_late","gdd10"]), {t:J["amenazas"][t]["historico"]+">"+J["amenazas"][t]["ssp585_largo"] for t in TH})
    else: json.dump(J,open(f,"w"),ensure_ascii=False,indent=1)
