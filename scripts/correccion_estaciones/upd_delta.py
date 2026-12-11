# Suma a los JSON el efecto de la corrección por estaciones sobre temperaturas absolutas, heladas, frío y grados-día.
# valor_nuevo = valor + mediana(delta de cada modelo); cambio_nuevo = cambio + mediana(delta_periodo - delta_historico).
import numpy as np, json, sys, glob, datetime as dt
OUT=sys.argv[1]; DRY=len(sys.argv)>2
Pw=np.load("/tmp/w/pesos.npz"); D=[k for k in Pw.files if k not in("lat","lon")]
M=["ACCESS-CM2","GFDL-ESM4","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM"]
Z={m:np.load(f"/tmp/w/delta_{m}.npz") for m in M}
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
I=sorted({k.split("|")[1] for k in Z[M[0]].files})
def wmean(x,w):
    ok=np.isfinite(x)&(w>0); return float((x[ok]*w[ok]).sum()/w[ok].sum()) if ok.any() else 0.0
V={d:{m:{p:{i:wmean(Z[m][f"{p}|{i}"],Pw[d]) for i in I} for p in P} for m in M} for d in D}
R=lambda x:None if x is None or not np.isfinite(x) else (round(x,2) if abs(x)<10 else round(x,1))
def fecha(doy):
    if doy is None or not np.isfinite(doy): return None
    return (dt.date(2001,1,1)+dt.timedelta(int(round(doy))-1)).strftime("%d/%m")
for d in sorted(D):
    f=f"{OUT}/amenazas_{d}.json"; J=json.load(open(f))
    for i in I:
        if i not in J["indices"]: continue
        e=J["indices"][i]; dh=np.median([V[d][m]["historico"][i] for m in M])
        if e["historico"] is not None:
            e["historico"]=R(e["historico"]+dh)
            if "historico_fecha" in e: e["historico_fecha"]=fecha(e["historico"])
        for p in P[1:]:
            q=e[p]; dv=np.median([V[d][m][p][i] for m in M]); dc=np.median([V[d][m][p][i]-V[d][m]["historico"][i] for m in M])
            if q.get("valor") is not None: q["valor"]=R(q["valor"]+dv)
            if q.get("cambio") is not None: q["cambio"]=R(q["cambio"]+dc)
            if q.get("rango_cambio"): q["rango_cambio"]=[R(x+dc) if x is not None else None for x in q["rango_cambio"]]
            if "fecha" in q: q["fecha"]=fecha(q["valor"])
    if DRY: print(d[:16],{i:J["indices"][i]["historico"] for i in ["tmax_djf","tmin_jja","helada_ultima_doy","periodo_libre_heladas","horas_frio","gd10_anual"]})
    else: json.dump(J,open(f,"w"),ensure_ascii=False,indent=1)
