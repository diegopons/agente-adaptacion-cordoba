# Horas de frío, unidades de frío (Utah) y grados-día por celda y modelo, a partir de Tmáx/Tmín diarias.
# Temperatura horaria: interpolación de medio coseno entre Tmín (6 h) y Tmáx (15 h), y de Tmáx a la Tmín del día siguiente.
import numpy as np, os, sys
sys.path.insert(0,"/tmp/s/code")
from anomalias import segment, MODELS, PER
OUT="/tmp/s/frio"; os.makedirs(OUT,exist_ok=True)
H=np.arange(24)
def hourly(tx,tn,tn_next):
    # devuelve (24, t, y, x) en bloques para no usar mucha memoria
    out=np.empty((24,)+tx.shape,"float32")
    for h in H:
        if h<6:   # de la Tmáx de ayer a la Tmín de hoy: se aproxima con la Tmáx del mismo día (desplazamiento de 1 día ignorable en sumas estacionales)
            f=(h+24-15)/15; out[h]=tn+(tx-tn)*(1+np.cos(np.pi*f))/2
        elif h<=15:
            f=(h-6)/9;  out[h]=tn+(tx-tn)*(1-np.cos(np.pi*f))/2
        else:
            f=(h-15)/15; out[h]=tn_next+(tx-tn_next)*(1+np.cos(np.pi*f))/2
    return out
def utah(T):
    w=np.zeros_like(T)
    w=np.where((T>1.4)&(T<=2.4),0.5,w); w=np.where((T>2.4)&(T<=9.1),1.0,w); w=np.where((T>9.1)&(T<=12.4),0.5,w)
    w=np.where((T>15.9)&(T<=18.0),-0.5,w); w=np.where(T>18.0,-1.0,w); return w
def indices(S,y0,y1):
    o={}; yr,mo=S["yr"],S["mo"]; ny=y1-y0+1
    tx,tn=S["tx"],S["tn"]; tm=(tx+tn)/2
    # invierno may-ago del año y
    w=np.isin(mo,[5,6,7,8])&(yr>=y0)&(yr<=y1); idx=np.where(w)[0]
    tn_next=tn[np.minimum(idx+1,len(tn)-1)]
    T=hourly(tx[idx],tn[idx],tn_next)
    o["horas_frio"]=(T<7.2).sum(axis=(0,1))/ny
    o["horas_frio_0_7"]=((T>=0)&(T<7.2)).sum(axis=(0,1))/ny
    o["unidades_frio_utah"]=np.clip(utah(T).sum(axis=0),0,None).sum(0)/ny  # Utah modificado: suma diaria negativa se lleva a 0
    sel=(yr>=y0)&(yr<=y1)
    tem=np.where(mo>=9,yr+1,yr); sa=np.isin(mo,[9,10,11,12,1,2,3,4])&(tem>=y0)&(tem<=y1)
    mn=np.isin(mo,[5,6,7,8,9,10,11])&sel
    for b in (5,10):
        g=np.clip(tm-b,0,None)
        o[f"gd{b}_anual"]=g[sel].sum(0)/ny
    o["gd10_sep_abr"]=np.clip(tm-10,0,None)[sa].sum(0)/ny
    o["gd5_may_nov"]=np.clip(tm-5,0,None)[mn].sum(0)/ny
    return o
def run_model(m):
    Hs=segment(m,"historical",1994,2014); R={"historico":indices(Hs,1995,2014)}
    for s in ("ssp245","ssp585"):
        A=segment(m,s,2020,2060); B=segment(m,s,2080,2100)
        for h,(a,b) in PER.items(): R[f"{s}_{h}"]=indices(A if b<=2060 else B,a,b)
    np.savez_compressed(f"{OUT}/{m}.npz",**{f"{p}|{i}":v for p in R for i,v in R[p].items()}); return m
if __name__=="__main__":
    import concurrent.futures as cf
    ms=sys.argv[1:] or MODELS
    with cf.ProcessPoolExecutor(min(3,len(ms))) as ex:
        for m in ex.map(run_model,ms): print("ok",m,flush=True)
