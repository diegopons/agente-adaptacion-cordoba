# SPEI-3 y SPEI-12 por celda (NEX-GDDP-CMIP6), calibrado en 1995-2014 de cada modelo.
# Distribución log-logística de 3 parámetros ajustada por PWM insesgados (como el paquete SPEI de Beguería y Vicente-Serrano).
import numpy as np, os, glob, datetime as dt, json
from scipy.special import gamma as G
from scipy.stats import norm
SUB="/tmp/s/sub"; OUT="/tmp/s/spei"; os.makedirs(OUT,exist_ok=True)
LAT=np.load(f"{SUB}/latlon.npz")["lat"]
MODELS=["ACCESS-CM2","GFDL-ESM4","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM"]
SEG={"historical":[(1994,2014)],"ssp245":[(2020,2060),(2080,2100)],"ssp585":[(2020,2060),(2080,2100)]}
PER={"historico":("historical",1995,2014),"corto":(None,2021,2040),"medio":(None,2041,2060),"largo":(None,2081,2100)}
def ra(lat,doy):
    phi=np.deg2rad(lat)[None,:,None]; J=np.asarray(doy)[:,None,None]
    dr=1+0.033*np.cos(2*np.pi*J/365); de=0.409*np.sin(2*np.pi*J/365-1.39)
    ws=np.arccos(np.clip(-np.tan(phi)*np.tan(de),-1,1))
    return 24*60/np.pi*0.082*dr*(ws*np.sin(phi)*np.sin(de)+np.cos(phi)*np.cos(de)*np.sin(ws))
def monthly(m,s,y):
    L=lambda v: np.load(f"{SUB}/{m}_{s}_{v}_{y}.npy")
    tx,tn,pr=L("tasmax")-273.15,L("tasmin")-273.15,L("pr")*86400
    n=min(len(tx),len(tn),len(pr)); tx,tn,pr=tx[:n],tn[:n],pr[:n]
    d0=dt.date(y,1,1); mo=np.array([(d0+dt.timedelta(i)).month for i in range(n)]); doy=np.arange(1,n+1)
    if n==365 and y%4==0:  # calendario sin bisiestos
        mo=np.array([(dt.date(2001,1,1)+dt.timedelta(i)).month for i in range(n)])
    tm=(tx+tn)/2
    et0=0.0023*0.408*ra(LAT,doy)*(tm+17.8)*np.sqrt(np.clip(tx-tn,0,None))  # Hargreaves, igual que indices.py
    return np.stack([(pr-et0)[mo==k].sum(0) for k in range(1,13)])  # (12,y,x) P-ETP mensual
def series(m,s):
    out=[]
    for a,b in SEG[s]:
        D=np.concatenate([monthly(m,s,y) for y in range(a,b+1)])  # meses continuos
        out.append((a,D))
    return out
def acum(D,k):
    c=np.cumsum(D,0); r=np.full_like(D,np.nan); r[k-1:]=c[k-1:]-np.concatenate([np.zeros((1,)+D.shape[1:]),c[:-k]])[:len(D)-k+1]; return r
def fit_ll(x):  # x (n, ...) -> parámetros de la logística generalizada por L-momentos (como lmomco::parglo en el paquete SPEI)
    x=np.sort(x,0); n=x.shape[0]; i=np.arange(1,n+1).reshape((-1,)+(1,)*(x.ndim-1))
    b0=x.mean(0); b1=(x*(i-1)/(n-1)).mean(0); b2=(x*(i-1)*(i-2)/((n-1)*(n-2))).mean(0)
    l1,l2,l3=b0,2*b1-b0,6*b2-6*b1+b0; k=-l3/l2
    k=np.where(np.abs(k)<1e-6,1e-6,k)
    a=l2*np.sin(k*np.pi)/(k*np.pi); xi=l1-a*(1/k-np.pi/np.sin(k*np.pi))
    return xi,a,k
def spei(x,p):
    xi,a,k=p; arg=1-k*(x-xi)/a
    y=-np.log(np.clip(arg,1e-12,None))/k
    F=1/(1+np.exp(-y))
    F=np.where(arg<=0,np.where(k>0,1.0,0.0),F)
    return norm.ppf(np.clip(F,1e-6,1-1e-6))
def maxrun(mask):
    run=np.zeros(mask.shape[1:],int); best=run.copy()
    for t in range(mask.shape[0]): run=np.where(mask[t],run+1,0); best=np.maximum(best,run)
    return best
def run_model(m):
    res={}
    hist=series(m,"historical")[0]; a0,Dh=hist
    par={}
    for k in (3,12):
        Ah=acum(Dh,k); yrs=np.arange(len(Ah))//12+a0; ref=(yrs>=1995)&(yrs<=2014)
        par[k]=[fit_ll(Ah[ref][mm::12]) for mm in range(12)]  # ref empieza en enero de 1995
    def calc(segs,y0,y1):
        o={}
        for k in (3,12):
            for a,D in segs:
                A=acum(D,k); yrs=np.arange(len(A))//12+a
                sel=(yrs>=y0)&(yrs<=y1)
                if sel.sum()==0: continue
                A=A[sel]; S=np.empty_like(A)
                for mm in range(12): S[mm::12]=spei(A[mm::12],par[k][mm])
            if k==12:
                o["spei12_media"]=S.mean(0); o["spei12_freq_seca"]=(S<=-1).mean(0)*100
                o["spei12_freq_severa"]=(S<=-1.5).mean(0)*100; o["spei12_freq_humeda"]=(S>=1).mean(0)*100
                o["spei12_dur_max"]=maxrun(S<=-1).astype(float)
            else:
                o["spei3_freq_seca"]=(S<=-1).mean(0)*100; o["spei3_freq_humeda"]=(S>=1).mean(0)*100
                o["spei3_feb"]=S[1::12].mean(0)  # dic-feb, verano
                o["spei3_mar_mani_freq_seca"]=(S[2::12]<=-1).mean(0)*100  # ene-mar, llenado de maní
        return o
    res["historico"]=calc([hist],1995,2014)
    for s in ("ssp245","ssp585"):
        segs=series(m,s)
        for h,(_,a,b) in PER.items():
            if h!="historico": res[f"{s}_{h}"]=calc(segs,a,b)
    np.savez_compressed(f"{OUT}/{m}.npz",**{f"{p}|{i}":v for p in res for i,v in res[p].items()})
    return m
if __name__=="__main__":
    import sys, concurrent.futures as cf
    ms=sys.argv[1:] or MODELS
    with cf.ProcessPoolExecutor(min(4,len(ms))) as ex:
        for m in ex.map(run_model,ms): print("ok",m,flush=True)
