import os, re, sys, subprocess, urllib.request, numpy as np, h5py, concurrent.futures as cf, time
S3="https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com"
MODELS=["ACCESS-CM2","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM","GFDL-ESM4"]
VARS=["tasmax","tasmin","pr","hurs"]
YEARS={"historical":list(range(1995,2015,2)),
       "ssp245":list(range(2021,2041,2))+list(range(2041,2061,2))+list(range(2081,2101,2))}
YEARS["ssp585"]=YEARS["ssp245"]
SUB="/tmp/w/sub"; DL="/tmp/w/dl"
def listing(prefix):
    keys=[];tok=None
    while True:
        u=f"{S3}/?list-type=2&prefix={prefix}"+(f"&continuation-token={urllib.parse.quote(tok)}" if tok else "")
        x=urllib.request.urlopen(u).read().decode()
        keys+=re.findall(r"<Key>([^<]+)</Key>",x)
        m=re.search(r"<NextContinuationToken>([^<]+)<",x)
        if not m: return keys
        tok=m.group(1)
import urllib.parse
def jobs():
    out=[]
    for m in MODELS:
        for s,yrs in YEARS.items():
            base=f"NEX-GDDP-CMIP6/{m}/{s}/"
            for v in VARS:
                ks=[k for k in listing(base) if f"/{v}/" in k] if False else None
            # list all once per model/scenario
            allk=listing(base)
            for v in VARS:
                for y in yrs:
                    c=[k for k in allk if f"/{v}/{v}_day_" in k and re.search(rf"_{y}(_v\d\.\d)?\.nc$",k)]
                    if not c: print("MISSING",m,s,v,y,flush=True); continue
                    c.sort(key=lambda k:(re.search(r"_v(\d\.\d)",k).group(1) if "_v" in k.split("_")[-1] else "0"))
                    out.append((m,s,v,y,c[-1]))
    return out
def work(j):
    m,s,v,y,k=j
    dst=f"{SUB}/{m}_{s}_{v}_{y}.npy"
    if os.path.exists(dst): return
    tmp=f"{DL}/{m}_{s}_{v}_{y}.nc"
    for a in range(3):
        r=subprocess.run(["curl","-sf","-o",tmp,f"{S3}/{k}"])
        if r.returncode==0: break
    else: print("FAIL",k,flush=True); return
    with h5py.File(tmp,"r") as h:
        lat=h["lat"][:];lon=h["lon"][:]
        la=np.where((lat>=-35.5)&(lat<=-29.25))[0]; lo=np.where((lon>=360-66)&(lon<=360-61.5))[0]
        x=h[v][:,la[0]:la[-1]+1,lo[0]:lo[-1]+1].astype("float32")
        if not os.path.exists(f"{SUB}/latlon.npz"): np.savez(f"{SUB}/latlon.npz",lat=lat[la],lon=lon[lo]-360)
    np.save(dst+".tmp.npy",x); os.rename(dst+".tmp.npy",dst); os.remove(tmp)
if __name__=="__main__":
    J=jobs(); k,n=int(sys.argv[1]),int(sys.argv[2]); J=J[k::n]; print("jobs",len(J),flush=True)
    t=time.time()
    with cf.ThreadPoolExecutor(6) as ex:
        for i,_ in enumerate(ex.map(work,J)):
            if i%50==0: print(i,round(time.time()-t),flush=True)
    print("DONE",flush=True)
