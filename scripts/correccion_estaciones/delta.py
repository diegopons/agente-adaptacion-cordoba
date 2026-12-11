# Efecto de la corrección por estaciones (Tmáx y Tmín) sobre anomalías absolutas, heladas, frío y grados-día.
# Se estima con los años impares (mismos archivos que indices.py): delta = índice(corregido) - índice(original), por celda y modelo.
import numpy as np, sys, os, concurrent.futures as cf
sys.path.insert(0,"/root/work/pipe")
import anomalias as A, frio_gdd as F
OFF=dict(np.load("/root/work/pipe/offsets_est.npz"))
PER={"historico":("historical",1995),"ssp245_corto":("ssp245",2021),"ssp245_medio":("ssp245",2041),"ssp245_largo":("ssp245",2081),
     "ssp585_corto":("ssp585",2021),"ssp585_medio":("ssp585",2041),"ssp585_largo":("ssp585",2081)}
KEEP=[f"{a}_{b}" for a in ("tmedia","tmax","tmin") for b in ("anual","djf","mam","jja","son")]+["helada_primera_doy","helada_ultima_doy","anios_con_helada","periodo_libre_heladas"]
def seg(m,s,y0,corr):
    Y=[]
    for k,y in enumerate(range(y0,y0+20,2)):
        q=A.load_year(m,s,y); q["yr"]=np.full(len(q["tx"]),y0+k)
        if corr:
            i=q["mo"]-1; q["tx"]=q["tx"]+OFF[f"{m}|tx"][i][:,None,None]; q["tn"]=np.minimum(q["tn"]+OFF[f"{m}|tn"][i][:,None,None],q["tx"])
        Y.append(q)
    return {k:np.concatenate([q[k] for q in Y]) for k in Y[0]}
def run(m):
    out={}
    for p,(s,y0) in PER.items():
        r={}
        for corr in (0,1):
            S=seg(m,s,y0,corr); TH={"tx":np.full((365,)+S["tx"].shape[1:],99.),"tn":np.full((365,)+S["tx"].shape[1:],99.)}
            a=A.indices(S,y0,y0+9,TH); f=F.indices(S,y0,y0+9)
            r[corr]={**{k:a[k] for k in KEEP},**f}
        for k in r[0]: out[f"{p}|{k}"]=(r[1][k]-r[0][k]).astype("float32")
    np.savez_compressed(f"/tmp/w/delta_{m}.npz",**out); return m
if __name__=="__main__":
    with cf.ProcessPoolExecutor(3) as ex:
        for m in ex.map(run,A.MODELS): print("ok",m,flush=True)
