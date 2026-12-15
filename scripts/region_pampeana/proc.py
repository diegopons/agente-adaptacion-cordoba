# Región pampeana (y Córdoba, para control): todos los índices por celda y modelo en un solo paso.
# Lee el recorte int16 de Argentina que guarda fetch_ar.py. Misma metodología que los scripts de Córdoba
# (indices.py + aggregate.py, anomalias.py, frio_gdd.py, spei.py), con la corrección de Tmáx/Tmín por
# estaciones INTA aplicada a los datos diarios (campo mensual por modelo de off_estaciones.py).
# Corregidos: días > 35 °C, Tx máx., heladas y sus fechas, período libre, frío, grados-día y temperaturas medias.
# Sin corregir (igual que Córdoba v0.5): ITH, olas de calor (umbral relativo), SPEI y balance P − ETP.
import numpy as np, os, sys, datetime as dt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from spei_fn import acum, fit_ll, spei
SUB="/tmp/p/sub"; OUT="/tmp/p/res"; os.makedirs(OUT,exist_ok=True)
MODELS=["ACCESS-CM2","GFDL-ESM4","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM"]
BOX=(-41.5,-27.75,-68.5,-56.5)  # lat0, lat1, lon0, lon1
ll=np.load(f"{SUB}/latlon.npz"); LATA,LONA=ll["lat"],ll["lon"]
IA=np.where((LATA>=BOX[0])&(LATA<=BOX[1]))[0]; JA=np.where((LONA>=BOX[2])&(LONA<=BOX[3]))[0]
LAT,LON=LATA[IA],LONA[JA]; SL=(slice(None),slice(IA[0],IA[-1]+1),slice(JA[0],JA[-1]+1))
OFF=dict(np.load(os.environ.get("OFF","/tmp/p/off.npz"))) if os.environ.get("CORR","1")=="1" else None
PER={"corto":(2021,2040),"medio":(2041,2060),"largo":(2081,2100)}
SEAS={"djf":[12,1,2],"mam":[3,4,5],"jja":[6,7,8],"son":[9,10,11]}
SC={"tasmax":0.01,"tasmin":0.01,"pr":0.1,"hurs":0.01}
def L(m,s,v,y):
    a=np.load(f"{SUB}/{m}_{s}_{v}_{y}.npy",mmap_mode="r")[SL]
    x=a.astype("float32"); x[a==-32768]=np.nan; return x*SC[v]
def load_year(m,s,y,rh=False):
    tx,tn,pr=L(m,s,"tasmax",y),L(m,s,"tasmin",y),L(m,s,"pr",y)
    q={"tx":tx,"tn":tn,"pr":pr}
    if rh: q["rh"]=L(m,s,"hurs",y)
    n=min(len(v) for v in q.values()); q={k:v[:n] for k,v in q.items()}
    base=dt.date(y,1,1) if not (n==365 and y%4==0) else dt.date(2001,1,1)
    d=[base+dt.timedelta(i) for i in range(n)]
    q["mo"]=np.array([x.month for x in d]); q["dd"]=np.array([x.day for x in d]); q["yr"]=np.full(n,y)
    q["cal"]=np.array([(dt.date(2001,x.month,min(x.day,28 if x.month==2 else 31))-dt.date(2001,1,1)).days for x in d]); q["doy"]=q["cal"]+1
    return q
def corr(q,m):
    if OFF is None: q["txc"],q["tnc"]=q["tx"],q["tn"]; return q
    k=q["mo"]-1; q["txc"]=q["tx"]+OFF[f"{m}|tx"][k]; q["tnc"]=np.minimum(q["tn"]+OFF[f"{m}|tn"][k],q["txc"]); return q
def segment(m,s,a,b):
    Y=[corr(load_year(m,s,y),m) for y in range(a,b+1)]
    return {k:np.concatenate([q[k] for q in Y]) for k in Y[0]}
def ra(doy):
    phi=np.deg2rad(LAT)[None,:,None]; J=np.asarray(doy)[:,None,None]
    dr=1+0.033*np.cos(2*np.pi*J/365); de=0.409*np.sin(2*np.pi*J/365-1.39)
    ws=np.arccos(np.clip(-np.tan(phi)*np.tan(de),-1,1))
    return 24*60/np.pi*0.082*dr*(ws*np.sin(phi)*np.sin(de)+np.cos(phi)*np.cos(de)*np.sin(ws))
def et0(tx,tn,doy):
    tm=(tx+tn)/2; return 0.0023*0.408*ra(doy)*(tm+17.8)*np.sqrt(np.clip(tx-tn,0,None))
def maxrun(mask):
    run=np.zeros(mask.shape[1:],int); best=run.copy()
    for t in range(mask.shape[0]): run=np.where(mask[t],run+1,0); best=np.maximum(best,run)
    return best
nanm=lambda a,ax=0: np.where(np.isnan(a).all(ax),np.nan,np.nansum(a,ax))
# ---------- A) índices anuales (años impares, con humedad) como indices.py + aggregate.py ----------
def year_idx(m,s,y):
    q=corr(load_year(m,s,y,rh=True),m)
    tx,tn,pr,rh,mo,doy=q["txc"],q["tnc"],q["pr"],q["rh"],q["mo"],q["doy"]; md=mo*100+q["dd"]
    txr,tnr=q["tx"],q["tn"]; tmr=(txr+tnr)/2; tm=(tx+tn)/2
    e0=et0(txr,tnr,doy); wbd=pr-e0
    thi=(1.8*tmr+32)-(0.55-0.0055*rh)*(1.8*tmr-26)
    sel=lambda ms: np.isin(mo,ms); r={}
    r["prcptot"]=pr.sum(0); r["cdd"]=maxrun(pr<1); r["r20mm"]=(pr>=20).sum(0)
    r["rx1day"]=pr.max(0); r["rx5day"]=np.lib.stride_tricks.sliding_window_view(pr,5,axis=0).sum(-1).max(0)
    r["tx35_djf"]=(tx[sel([12,1,2])]>35).sum(0); r["tx35"]=(tx>35).sum(0); r["txx"]=tx.max(0)
    r["fd"]=(tn<0).sum(0); r["fd_late"]=(tn[md>=915]<0).sum(0)
    au=(mo>=3)&(mo<=6); first=np.where((tn[au]<0).any(0),np.argmax(tn[au]<0,0)+doy[au][0],999)
    r["frost_before_apr20"]=(first<=doy[md==420][0]).astype(float)
    r["thi72"]=(thi>=72).sum(0); r["thi79"]=(thi>=79).sum(0)
    r["wb"]=wbd.sum(0); r["wb_djfm"]=wbd[sel([12,1,2,3])].sum(0)
    r["gdd10"]=np.clip(tm-10,0,None).sum(0)
    r["mani_p_on"]=pr[sel([10,11])].sum(0); r["mani_tx35_dj"]=(tx[sel([12,1])]>35).sum(0)
    r["mani_cdd_dj"]=maxrun(pr[sel([12,1])]<1); r["mani_wb_fm"]=wbd[sel([2,3])].sum(0)
    r["mani_p10_am"]=(pr[sel([4,5])]>10).sum(0); r["mani_frost_oct"]=(tn[md>=1001]<0).sum(0)
    r["trigo_tx30_on"]=(tx[sel([10,11])]>30).sum(0)  # trigo: calor en espigazón y llenado (oct-nov)
    nan=np.isnan(pr).all(0)
    for k in r: r[k]=np.where(nan,np.nan,r[k].astype("float32"))
    return r,pr
BASE=["prcptot","cdd","r20mm","rx1day","rx5day","tx35_djf","tx35","txx","fd","fd_late","frost_before_apr20",
      "thi72","thi79","wb","wb_djfm","gdd10","mani_p_on","mani_tx35_dj","mani_cdd_dj","mani_wb_fm","mani_p10_am","mani_frost_oct","trigo_tx30_on"]
def block_A(m):
    def per(s,a,b):
        R=[year_idx(m,s,y) for y in range(a,b+1,2)]
        return {k:np.stack([r[k] for r,_ in R]) for k in BASE},[p for _,p in R]
    hv,hp=per("historical",1995,2014)
    wet=np.concatenate([np.where(p>=1,p,np.nan) for p in hp]); p95=np.nanpercentile(wet,95,axis=0); del wet
    q20={k:np.nanpercentile(hv[k],20,axis=0) for k in ("wb_djfm","mani_p_on","mani_wb_fm")}
    def summ(v,daily):
        o={k:np.nanmean(v[k],0) for k in BASE}
        o["r95p"]=np.stack([np.where(d>p95,d,0).sum(0) for d in daily]).mean(0)
        o["freq_sequia_djfm"]=(v["wb_djfm"]<q20["wb_djfm"]).mean(0)*100
        o["freq_sequia_mani_fm"]=(v["mani_wb_fm"]<q20["mani_wb_fm"]).mean(0)*100
        o["freq_siembra_seca_mani"]=(v["mani_p_on"]<q20["mani_p_on"]).mean(0)*100
        o["frost_before_apr20"]=np.nanmean(v["frost_before_apr20"],0)*100
        return o
    res={"historico":summ(hv,hp)}
    for s in ("ssp245","ssp585"):
        for h,(a,b) in PER.items():
            v,p=per(s,a,b); res[f"{s}_{h}"]=summ(v,p)
    return res
# ---------- B) anomalías, heladas (corregidas) y olas de calor (sin corregir) como anomalias.py ----------
def thresholds(H):
    ref=(H["yr"]>=1995)&(H["yr"]<=2014); out={}
    for v in ("tx","tn"):
        X=H[v][ref]; c=H["cal"][ref]; T=np.empty((365,)+X.shape[1:],"float32")
        for d in range(365):
            w=np.abs(((c-d+182)%365)-182)<=7; T[d]=np.percentile(X[w],90,axis=0)
        out[v]=T
    return out
def anom(S,y0,y1,TH):
    o={}; yr,mo=S["yr"],S["mo"]; sel=(yr>=y0)&(yr<=y1); ny=y1-y0+1
    tx,tn=S["txc"],S["tnc"]; tm=(tx+tn)/2
    for nm,X in (("tmedia",tm),("tmax",tx),("tmin",tn)): o[f"{nm}_anual"]=X[sel].mean(0)
    o["lluvia_anual"]=S["pr"][sel].sum(0)/ny
    sy=np.where(mo==12,yr+1,yr)
    for ss,ms in SEAS.items():
        m_=np.isin(mo,ms)&(sy>=y0)&(sy<=y1)
        for nm,X in (("tmedia",tm),("tmax",tx),("tmin",tn)): o[f"{nm}_{ss}"]=X[m_].mean(0)
        o[f"lluvia_{ss}"]=S["pr"][m_].sum(0)/ny
    fr=tn<0; F,Lh,N=[],[],[]
    for y in range(y0,y1+2):
        k=yr==y
        if not k.any(): F.append(None); Lh.append(None); continue
        f=fr[k]; doy=S["doy"][k]; has=f.any(0)
        F.append(np.where(has,doy[np.argmax(f,0)],np.nan)); Lh.append(np.where(has,doy[len(doy)-1-np.argmax(f[::-1],0)],np.nan))
        if y<=y1: N.append(has)
    with np.errstate(all="ignore"):
        o["helada_primera_doy"]=np.nanmean(np.stack(F[:ny]),0); o["helada_ultima_doy"]=np.nanmean(np.stack(Lh[:ny]),0)
    o["anios_con_helada"]=np.stack(N).mean(0)*100
    lib=[]
    for i in range(ny):
        if F[i+1] is None: continue
        last=np.nan_to_num(Lh[i],nan=0); nxt=np.where(np.isnan(F[i+1]),last+365,F[i+1]+365)
        lib.append(np.minimum(nxt-last,365))
    o["periodo_libre_heladas"]=np.stack(lib).mean(0)
    # olas de calor con datos sin corregir y umbral del propio modelo
    hot=(S["tx"]>TH["tx"][S["cal"]])&(S["tn"]>TH["tn"][S["cal"]])&np.isin(mo,[10,11,12,1,2,3])[:,None,None]
    tem=np.where(mo>=10,yr+1,yr); hot=hot&((tem>=y0)&(tem<=y1))[:,None,None]
    run=np.zeros(hot.shape[1:],int); nev=np.zeros_like(run); nd=np.zeros_like(run)
    for t in range(len(hot)):
        h=hot[t]; end=(~h)&(run>=3); nev+=end; nd+=np.where(end,run,0); run=np.where(h,run+1,0)
    end=run>=3; nev+=end; nd+=np.where(end,run,0)
    o["olas_calor_n"]=nev/ny; o["olas_calor_dias"]=nd/ny
    with np.errstate(all="ignore"): o["olas_calor_duracion"]=np.where(nev>0,nd/np.maximum(nev,1),np.nan)
    o["tx_p90_enero"]=TH["tx"][0:31].mean(0)
    nan=np.isnan(S["pr"]).all(0)
    return {k:np.where(nan,np.nan,v).astype("float32") for k,v in o.items()}
# ---------- C) frío y grados-día (corregidos) como frio_gdd.py ----------
def hourly(tx,tn,tn_next):
    out=np.empty((24,)+tx.shape,"float32")
    for h in range(24):
        if h<6: f=(h+24-15)/15; out[h]=tn+(tx-tn)*(1+np.cos(np.pi*f))/2
        elif h<=15: f=(h-6)/9; out[h]=tn+(tx-tn)*(1-np.cos(np.pi*f))/2
        else: f=(h-15)/15; out[h]=tn_next+(tx-tn_next)*(1+np.cos(np.pi*f))/2
    return out
def utah(T):
    w=np.zeros_like(T)
    w=np.where((T>1.4)&(T<=2.4),0.5,w); w=np.where((T>2.4)&(T<=9.1),1.0,w); w=np.where((T>9.1)&(T<=12.4),0.5,w)
    w=np.where((T>15.9)&(T<=18.0),-0.5,w); w=np.where(T>18.0,-1.0,w); return w
def frio(S,y0,y1):
    o={}; yr,mo=S["yr"],S["mo"]; ny=y1-y0+1; tx,tn=S["txc"],S["tnc"]; tm=(tx+tn)/2
    hf=0; hf07=0; ut=0
    for y in range(y0,y1+1):  # por año para no usar tanta memoria
        idx=np.where(np.isin(mo,[5,6,7,8])&(yr==y))[0]
        T=hourly(tx[idx],tn[idx],tn[np.minimum(idx+1,len(tn)-1)])
        hf=hf+(T<7.2).sum(axis=(0,1)); hf07=hf07+((T>=0)&(T<7.2)).sum(axis=(0,1)); ut=ut+np.clip(utah(T).sum(axis=0),0,None).sum(0)
    o["horas_frio"]=hf/ny; o["horas_frio_0_7"]=hf07/ny; o["unidades_frio_utah"]=ut/ny
    sel=(yr>=y0)&(yr<=y1); tem=np.where(mo>=9,yr+1,yr)
    sa=np.isin(mo,[9,10,11,12,1,2,3,4])&(tem>=y0)&(tem<=y1); mn=np.isin(mo,[5,6,7,8,9,10,11])&sel
    for b in (5,10): o[f"gd{b}_anual"]=np.clip(tm-b,0,None)[sel].sum(0)/ny
    o["gd10_sep_abr"]=np.clip(tm-10,0,None)[sa].sum(0)/ny; o["gd5_may_nov"]=np.clip(tm-5,0,None)[mn].sum(0)/ny
    nan=np.isnan(S["pr"]).all(0)
    return {k:np.where(nan,np.nan,v).astype("float32") for k,v in o.items()}
# ---------- D) SPEI (sin corregir) como spei.py ----------
def monthly_wb(S):
    e0=et0(S["tx"],S["tn"],S["doy"]); wb=S["pr"]-e0
    ys=np.unique(S["yr"]); out=[]
    for y in ys:
        k=S["yr"]==y
        for mm in range(1,13): out.append(wb[k&(S["mo"]==mm)].sum(0))
    return int(ys[0]),np.stack(out)
def spei_block(segs_h,segs_f):
    a0,Dh=segs_h; par={}
    for k in (3,12):
        Ah=acum(Dh,k); yrs=np.arange(len(Ah))//12+a0; ref=(yrs>=1995)&(yrs<=2014)
        par[k]=[fit_ll(Ah[ref][mm::12]) for mm in range(12)]
    def calc(segs,y0,y1):
        o={}
        for k in (3,12):
            for a,D in segs:
                A=acum(D,k); yrs=np.arange(len(A))//12+a; sel=(yrs>=y0)&(yrs<=y1)
                if sel.sum()==0: continue
                A=A[sel]; S=np.empty_like(A)
                for mm in range(12): S[mm::12]=spei(A[mm::12],par[k][mm])
            if k==12:
                o["spei12_media"]=S.mean(0); o["spei12_freq_seca"]=(S<=-1).mean(0)*100
                o["spei12_freq_severa"]=(S<=-1.5).mean(0)*100; o["spei12_freq_humeda"]=(S>=1).mean(0)*100
                o["spei12_dur_max"]=maxrun(S<=-1).astype(float)
            else:
                o["spei3_freq_seca"]=(S<=-1).mean(0)*100; o["spei3_freq_humeda"]=(S>=1).mean(0)*100
                o["spei3_feb"]=S[1::12].mean(0); o["spei3_mar_mani_freq_seca"]=(S[2::12]<=-1).mean(0)*100
        return o
    res={"historico":calc([segs_h],1995,2014)}
    for s,segs in segs_f.items():
        for h,(a,b) in PER.items(): res[f"{s}_{h}"]=calc(segs,a,b)
    return res
def run_model(m):
    f=f"{OUT}/{m}.npz"
    if os.path.exists(f): return m
    R={}
    H=segment(m,"historical",1994,2014); TH=thresholds(H)
    R["historico"]={**anom(H,1995,2014,TH),**frio(H,1995,2014)}
    wh=monthly_wb(H); del H
    wf={}
    for s in ("ssp245","ssp585"):
        A=segment(m,s,2020,2060)
        for h in ("corto","medio"): a,b=PER[h]; R[f"{s}_{h}"]={**anom(A,a,b,TH),**frio(A,a,b)}
        wa=monthly_wb(A); del A
        B=segment(m,s,2080,2100); a,b=PER["largo"]; R[f"{s}_largo"]={**anom(B,a,b,TH),**frio(B,a,b)}
        wf[s]=[wa,monthly_wb(B)]; del B
    SP=spei_block(wh,wf)
    AA=block_A(m)
    for p in R: R[p].update(SP[p]); R[p].update(AA[p])
    np.savez_compressed(f,**{f"{p}|{i}":np.asarray(v,"float32") for p in R for i,v in R[p].items()},lat=LAT,lon=LON)
    return m
if __name__=="__main__":
    import concurrent.futures as cf
    ms=sys.argv[1:] or MODELS
    with cf.ProcessPoolExecutor(min(int(os.environ.get("NP","3")),len(ms))) as ex:
        for m in ex.map(run_model,ms): print("ok",m,flush=True)
