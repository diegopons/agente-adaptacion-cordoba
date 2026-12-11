import numpy as np, os, sys, datetime as dt, glob, concurrent.futures as cf
SUB="/tmp/w/sub"; OUT=os.environ.get("IDXOUT","/tmp/w/idx")
CORR=os.environ.get("CORR")=="1"
OFF=dict(np.load("/root/work/pipe/offsets_est.npz")) if CORR else None; os.makedirs(OUT,exist_ok=True)
ll=np.load(f"{SUB}/latlon.npz"); LAT=ll["lat"]
def doy_dates(y,n):
    d0=dt.date(y,1,1); return [d0+dt.timedelta(i) for i in range(n)]
def maxrun(mask):  # mask (t,y,x) bool -> longest run along t
    run=np.zeros(mask.shape[1:],int); best=run.copy()
    for t in range(mask.shape[0]):
        run=np.where(mask[t],run+1,0); best=np.maximum(best,run)
    return best
def ra(lat,doy):
    phi=np.deg2rad(lat)[None,:,None]; J=np.asarray(doy)[:,None,None]
    dr=1+0.033*np.cos(2*np.pi*J/365); de=0.409*np.sin(2*np.pi*J/365-1.39)
    ws=np.arccos(np.clip(-np.tan(phi)*np.tan(de),-1,1))
    return 24*60/np.pi*0.082*dr*(ws*np.sin(phi)*np.sin(de)+np.cos(phi)*np.cos(de)*np.sin(ws))  # MJ m-2 d-1
def one(m,s,y):
    f=f"{OUT}/{m}_{s}_{y}.npz"
    if os.path.exists(f): return
    L=lambda v: np.load(f"{SUB}/{m}_{s}_{v}_{y}.npy")
    try: tx,tn,pr,rh=L("tasmax")-273.15,L("tasmin")-273.15,L("pr")*86400,L("hurs")
    except FileNotFoundError: return
    n=min(len(tx),len(tn),len(pr),len(rh)); tx,tn,pr,rh=tx[:n],tn[:n],pr[:n],rh[:n]
    D=doy_dates(y,n); mo=np.array([d.month for d in D]); dd=np.array([d.day for d in D]); doy=np.arange(1,n+1)
    if CORR:
        k=mo-1
        tx=tx+OFF[f"{m}|tx"][k][:,None,None]; tn=tn+OFF[f"{m}|tn"][k][:,None,None]
        tn=np.minimum(tn,tx); rh=np.clip(rh+OFF[f"{m}|hr"][k][:,None,None],0,100)
    md=mo*100+dd
    tm=(tx+tn)/2
    et0=0.0023*0.408*ra(LAT,doy)*(tm+17.8)*np.sqrt(np.clip(tx-tn,0,None))
    thi=(1.8*tm+32)-(0.55-0.0055*rh)*(1.8*tm-26)
    sel=lambda ms: np.isin(mo,ms)
    r={}
    r["prcptot"]=pr.sum(0); r["cdd"]=maxrun(pr<1); r["r20mm"]=(pr>=20).sum(0)
    r["rx1day"]=pr.max(0); r["rx5day"]=np.lib.stride_tricks.sliding_window_view(pr,5,axis=0).sum(-1).max(0)
    r["tx35_djf"]=(tx[sel([12,1,2])]>35).sum(0); r["tx35"]=(tx>35).sum(0); r["txx"]=tx.max(0)
    r["fd"]=(tn<0).sum(0); r["fd_late"]=(tn[(md>=915)]<0).sum(0)
    au=(mo>=3)&(mo<=6); first=np.where((tn[au]<0).any(0),np.argmax(tn[au]<0,0)+doy[au][0],999)
    r["frost_before_apr20"]=(first<=doy[md==420][0]).astype(float)
    r["thi72"]=(thi>=72).sum(0); r["thi79"]=(thi>=79).sum(0)
    r["wb"]=(pr-et0).sum(0); r["wb_djfm"]=(pr-et0)[sel([12,1,2,3])].sum(0)
    r["gdd10"]=np.clip(tm-10,0,None).sum(0)
    # monthly P-ETP for drought frequency later
    r["wbm"]=np.stack([(pr-et0)[mo==k].sum(0) for k in range(1,13)])
    r["prm"]=np.stack([pr[mo==k].sum(0) for k in range(1,13)])
    # mani
    r["mani_p_on"]=pr[sel([10,11])].sum(0); r["mani_tx35_dj"]=(tx[sel([12,1])]>35).sum(0)
    r["mani_cdd_dj"]=maxrun(pr[sel([12,1])]<1); r["mani_wb_fm"]=(pr-et0)[sel([2,3])].sum(0)
    r["mani_p10_am"]=(pr[sel([4,5])]>10).sum(0); r["mani_frost_oct"]=(tn[md>=1001]<0).sum(0)
    # wet-day series for p95 (hist only)
    if s=="historical": r["wet"]=np.where(pr>=1,pr,np.nan).astype("float32")
    r["pr_daily"]=pr.astype("float32") if s!="historical" else np.zeros(1)
    np.savez_compressed(f,**r)
if __name__=="__main__":
    fs=[x for x in glob.glob(f"{SUB}/*_hurs_*.npy") if os.environ.get("SCENS","_") in x]
    keys=sorted({tuple(os.path.basename(x)[:-4].split("_hurs_")[0].rsplit("_",1))+(int(x[:-4].rsplit("_",1)[1]),) for x in fs})
    with cf.ProcessPoolExecutor(3) as ex: list(ex.map(one,*zip(*keys)))
    print(len(keys),"done")
