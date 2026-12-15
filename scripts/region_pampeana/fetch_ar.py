# Descarga NEX-GDDP-CMIP6 y guarda un recorte de toda Argentina en int16 (sirve para la pampeana y para el resto del país)
# pr/tasmax/tasmin: años continuos (SPEI, anomalías); hurs: años impares (ITH)
import os, re, sys, subprocess, urllib.request, urllib.parse, numpy as np, h5py, concurrent.futures as cf, time
S3="https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com"
MODELS=["ACCESS-CM2","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM","GFDL-ESM4"]
CONT={"historical":list(range(1994,2015)),"ssp245":list(range(2020,2061))+list(range(2080,2101))}; CONT["ssp585"]=CONT["ssp245"]
ODD={"historical":list(range(1995,2015,2)),"ssp245":list(range(2021,2041,2))+list(range(2041,2061,2))+list(range(2081,2101,2))}; ODD["ssp585"]=ODD["ssp245"]
SUB="/tmp/p/sub"; DL="/tmp/p/dl"
LAT0,LAT1,LON0,LON1=-55.5,-21.5,-74.0,-53.25
# escala int16: tas -> (K-273.15)*100 ; pr -> mm/d*10 ; hurs -> %*100
SC={"tasmax":(lambda x:(x-273.15)*100),"tasmin":(lambda x:(x-273.15)*100),"pr":(lambda x:x*86400*10),"hurs":(lambda x:x*100)}
def listing(prefix):
    keys=[];tok=None
    while True:
        u=f"{S3}/?list-type=2&prefix={prefix}"+(f"&continuation-token={urllib.parse.quote(tok)}" if tok else "")
        x=urllib.request.urlopen(u).read().decode()
        keys+=re.findall(r"<Key>([^<]+)</Key>",x)
        m=re.search(r"<NextContinuationToken>([^<]+)<",x)
        if not m: return keys
        tok=m.group(1)
def ver(k):
    m=re.search(r"_v(\d)\.(\d)\.nc$",k); return (int(m.group(1)),int(m.group(2))) if m else (0,0)
def jobs():
    out=[]
    for m in MODELS:
        for s in CONT:
            allk=listing(f"NEX-GDDP-CMIP6/{m}/{s}/")
            for v in ["pr","tasmax","tasmin","hurs"]:
                for y in (ODD if v=="hurs" else CONT)[s]:
                    c=[k for k in allk if f"/{v}/{v}_day_" in k and re.search(rf"_{y}(_v\d\.\d)?\.nc$",k)]
                    if not c: print("MISSING",m,s,v,y,flush=True); continue
                    out.append((m,s,v,y,max(c,key=ver)))
    return out
def work(j):
    m,s,v,y,k=j
    dst=f"{SUB}/{m}_{s}_{v}_{y}.npy"
    if os.path.exists(dst): return
    tmp=f"{DL}/{m}_{s}_{v}_{y}.nc"
    for a in range(5):
        r=subprocess.run(["curl","-sf","--retry","3","-o",tmp,f"{S3}/{k}"])
        if r.returncode==0: break
        time.sleep(10)
    else: print("FAIL",k,flush=True); return
    try:
        with h5py.File(tmp,"r") as h:
            lat=h["lat"][:];lon=h["lon"][:]
            la=np.where((lat>=LAT0)&(lat<=LAT1))[0]; lo=np.where((lon>=360+LON0)&(lon<=360+LON1))[0]
            x=h[v][:,la[0]:la[-1]+1,lo[0]:lo[-1]+1].astype("float32")
            if not os.path.exists(f"{SUB}/latlon.npz"): np.savez(f"{SUB}/latlon.npz",lat=lat[la],lon=lon[lo]-360)
    except Exception as e:
        print("BAD",k,e,flush=True); os.remove(tmp); return
    x=np.round(SC[v](x)); x=np.where(np.isfinite(x),x,-32768).clip(-32768,32767).astype("int16")
    np.save(dst+".tmp.npy",x); os.rename(dst+".tmp.npy",dst); os.remove(tmp)
if __name__=="__main__":
    J=jobs(); print("jobs",len(J),flush=True); t=time.time()
    with cf.ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 8) as ex:
        for i,_ in enumerate(ex.map(work,J)):
            if i%50==0: print(i,round(time.time()-t),flush=True)
    print("DONE",flush=True)
