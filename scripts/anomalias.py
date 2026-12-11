# Anomalías de temperatura y lluvia, heladas (fechas y período libre) y olas de calor, por celda y modelo.
# Usa los 20 años continuos de cada período (mismos archivos que spei.py).
import numpy as np, os, datetime as dt, sys
SUB="/tmp/s/sub"; OUT="/tmp/s/anom"; os.makedirs(OUT,exist_ok=True)
MODELS=["ACCESS-CM2","GFDL-ESM4","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM"]
SEG={"historical":[(1994,2014)],"ssp245":[(2020,2060),(2080,2100)],"ssp585":[(2020,2060),(2080,2100)]}
PER={"corto":(2021,2040),"medio":(2041,2060),"largo":(2081,2100)}
SEAS={"djf":[12,1,2],"mam":[3,4,5],"jja":[6,7,8],"son":[9,10,11]}
def load_year(m,s,y):
    L=lambda v: np.load(f"{SUB}/{m}_{s}_{v}_{y}.npy")
    tx,tn,pr=L("tasmax")-273.15,L("tasmin")-273.15,L("pr")*86400
    n=min(len(tx),len(tn),len(pr)); tx,tn,pr=tx[:n],tn[:n],pr[:n]
    base=dt.date(y,1,1) if not (n==365 and y%4==0) else dt.date(2001,1,1)
    d=[base+dt.timedelta(i) for i in range(n)]
    mo=np.array([x.month for x in d]); dd=np.array([x.day for x in d])
    cal=np.array([(dt.date(2001,x.month,min(x.day,28 if x.month==2 else 31))-dt.date(2001,1,1)).days for x in d])  # día calendario 0..364 (29/2 -> 28/2)
    return dict(tx=tx,tn=tn,pr=pr,mo=mo,yr=np.full(n,y),cal=cal,doy=cal+1)
def segment(m,s,a,b):
    Y=[load_year(m,s,y) for y in range(a,b+1)]
    return {k:np.concatenate([q[k] for q in Y]) for k in Y[0]}
def thresholds(H):  # p90 de Tx y Tn por día calendario, ventana de 15 días, 1995-2014
    ref=(H["yr"]>=1995)&(H["yr"]<=2014); out={}
    for v in ("tx","tn"):
        X=H[v][ref]; c=H["cal"][ref]; T=np.empty((365,)+X.shape[1:],"float32")
        for d in range(365):
            w=np.abs(((c-d+182)%365)-182)<=7; T[d]=np.percentile(X[w],90,axis=0)
        out[v]=T
    return out
def indices(S,y0,y1,TH):
    o={}; yr,mo=S["yr"],S["mo"]; sel=(yr>=y0)&(yr<=y1); ny=y1-y0+1
    tm=(S["tx"]+S["tn"])/2
    for nm,X in (("tmedia",tm),("tmax",S["tx"]),("tmin",S["tn"])):
        o[f"{nm}_anual"]=X[sel].mean(0)
    o["lluvia_anual"]=S["pr"][sel].sum(0)/ny
    for ss,ms in SEAS.items():
        # dic cuenta para el verano del año siguiente
        sy=np.where(mo==12,yr+1,yr); m_=np.isin(mo,ms)&(sy>=y0)&(sy<=y1)
        for nm,X in (("tmedia",tm),("tmax",S["tx"]),("tmin",S["tn"])): o[f"{nm}_{ss}"]=X[m_].mean(0)
        o[f"lluvia_{ss}"]=S["pr"][m_].sum(0)/ny
    # heladas (Tmín < 0 °C)
    fr=S["tn"]<0; F,L,N=[],[],[]
    for y in range(y0,y1+2):
        k=yr==y
        if not k.any(): F.append(None); L.append(None); continue
        f=fr[k]; doy=S["doy"][k]; has=f.any(0)
        F.append(np.where(has,doy[np.argmax(f,0)],np.nan)); L.append(np.where(has,doy[len(doy)-1-np.argmax(f[::-1],0)],np.nan))
        if y<=y1: N.append(has)
    F_=np.stack([x for x in F[:ny]]); L_=np.stack([x for x in L[:ny]])
    with np.errstate(all="ignore"):
        o["helada_primera_doy"]=np.nanmean(F_,0); o["helada_ultima_doy"]=np.nanmean(L_,0)
    o["anios_con_helada"]=np.stack(N).mean(0)*100
    # período libre: de la última helada del año y a la primera del año y+1 (365 si no hay helada en y+1)
    lib=[]
    for i in range(ny):
        if F[i+1] is None: continue
        last=np.nan_to_num(L[i],nan=0); nxt=np.where(np.isnan(F[i+1]),last+365,F[i+1]+365)
        lib.append(np.minimum(nxt-last,365))
    o["periodo_libre_heladas"]=np.stack(lib).mean(0)
    # olas de calor (tipo SMN): >= 3 días seguidos con Tx y Tn > p90 del día, entre oct y mar; temporada oct(y-1)-mar(y)
    hot=(S["tx"]>TH["tx"][S["cal"]])&(S["tn"]>TH["tn"][S["cal"]])&np.isin(mo,[10,11,12,1,2,3])[:,None,None]
    tem=np.where(mo>=10,yr+1,yr); inT=(tem>=y0)&(tem<=y1)
    run=np.zeros(hot.shape[1:],int); nev=np.zeros_like(run); ndays=np.zeros_like(run)
    hot=hot&inT[:,None,None]
    for t in range(len(hot)):
        h=hot[t]; end=(~h)&(run>=3); nev+=end; ndays+=np.where(end,run,0); run=np.where(h,run+1,0)
    end=run>=3; nev+=end; ndays+=np.where(end,run,0)
    o["olas_calor_n"]=nev/ny; o["olas_calor_dias"]=ndays/ny
    with np.errstate(all="ignore"): o["olas_calor_duracion"]=np.where(nev>0,ndays/np.maximum(nev,1),np.nan)
    o["tx_p90_enero"]=TH["tx"][0:31].mean(0)
    return o
def run_model(m):
    H=segment(m,"historical",1994,2014); TH=thresholds(H)
    R={"historico":indices(H,1995,2014,TH)}
    for s in ("ssp245","ssp585"):
        A=segment(m,s,2020,2060); B=segment(m,s,2080,2100)
        for h,(a,b) in PER.items(): R[f"{s}_{h}"]=indices(A if b<=2060 else B,a,b,TH)
    np.savez_compressed(f"{OUT}/{m}.npz",**{f"{p}|{i}":v for p in R for i,v in R[p].items()}); return m
if __name__=="__main__":
    import concurrent.futures as cf
    ms=sys.argv[1:] or MODELS
    with cf.ProcessPoolExecutor(min(4,len(ms))) as ex:
        for m in ex.map(run_model,ms): print("ok",m,flush=True)
