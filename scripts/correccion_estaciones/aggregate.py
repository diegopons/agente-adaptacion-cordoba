import numpy as np, glob, os, json
IDX=os.environ.get("IDXOUT","/tmp/w/idx"); ll=np.load("/tmp/w/sub/latlon.npz"); LAT,LON=ll["lat"],ll["lon"]
MODELS=sorted({os.path.basename(f).split("_")[0] for f in glob.glob(f"{IDX}/*.npz")})
H={"corto":(2021,2040),"medio":(2041,2060),"largo":(2081,2100)}
BASE=["prcptot","cdd","r20mm","rx1day","rx5day","tx35_djf","tx35","txx","fd","fd_late","frost_before_apr20",
      "thi72","thi79","wb","wb_djfm","gdd10","mani_p_on","mani_tx35_dj","mani_cdd_dj","mani_wb_fm","mani_p10_am","mani_frost_oct"]
def load(m,s,y0,y1):
    fs=sorted(f for f in glob.glob(f"{IDX}/{m}_{s}_*.npz") if y0<=int(f[-8:-4])<=y1)
    return [np.load(f) for f in fs]
res={}  # res[model][scen_hz][index] -> (y,x) mean
for m in MODELS:
    hist=load(m,"historical",1995,2014); res.setdefault(m,{})
    st=lambda L,k: np.stack([r[k] for r in L])
    hv={k:st(hist,k) for k in BASE}
    wet=np.concatenate([r["wet"] for r in hist]); p95=np.nanpercentile(wet,95,axis=0)
    # thresholds for frequencies
    q20_djfm=np.percentile(hv["wb_djfm"],20,axis=0); q20_on=np.percentile(hv["mani_p_on"],20,axis=0)
    q20_fm=np.percentile(hv["mani_wb_fm"],20,axis=0)
    def summarize(L,v,daily):
        o={k:v[k].mean(0) for k in BASE}
        o["r95p"]=np.stack([np.where(d>p95,d,0).sum(0) for d in daily]).mean(0)
        o["freq_sequia_djfm"]=(v["wb_djfm"]<q20_djfm).mean(0)*100
        o["freq_sequia_mani_fm"]=(v["mani_wb_fm"]<q20_fm).mean(0)*100
        o["freq_siembra_seca_mani"]=(v["mani_p_on"]<q20_on).mean(0)*100
        o["frost_before_apr20"]=v["frost_before_apr20"].mean(0)*100
        return o
    hd=[np.nan_to_num(r["wet"]) for r in hist]
    res[m]["historico"]=summarize(hist,hv,hd)
    for s in ["ssp245","ssp585"]:
        for h,(a,b) in H.items():
            L=load(m,s,a,b); v={k:st(L,k) for k in BASE}
            res[m][f"{s}_{h}"]=summarize(L,v,[r["pr_daily"] for r in L])
IDXS=list(res[MODELS[0]]["historico"].keys())
np.savez_compressed(os.environ.get("ENSOUT","/tmp/w/ens.npz"),**{f"{m}|{p}|{k}":res[m][p][k] for m in MODELS for p in res[m] for k in IDXS},lat=LAT,lon=LON)
print(MODELS,len(IDXS),IDXS)
