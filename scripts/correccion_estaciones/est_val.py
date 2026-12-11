import json, numpy as np, datetime as dt, statistics as st
E=json.load(open("/tmp/siga/est.json")); E={e["id"]:e for e in E}
NEX=np.load("/tmp/w/nex_hist_grid.npz"); E5=np.load("/tmp/w/era5_idx.npz"); P=np.load("/tmp/w/pesos.npz"); LAT,LON=P["lat"],P["lon"]
MODELS=["ACCESS-CM2","GFDL-ESM4","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM"]
res={}
for s in [30,31,62,35,663,64]:
    D=json.load(open(f"/tmp/w/est/{s}.json")); e=E[s]
    d={x["fechaHora"][:10]:x for x in D}
    tx=[];tn=[];hr=[];mo=[];yr=[]
    for y in range(1995,2015,2):
        day=dt.date(y,1,1)
        while day.year==y:
            x=d.get(day.isoformat(),{})
            tx.append(x.get("tempAbrigo150Max",np.nan) if x.get("tempAbrigo150Max") is not None else np.nan)
            tn.append(x.get("tempAbrigo150Min",np.nan) if x.get("tempAbrigo150Min") is not None else np.nan)
            hr.append(x.get("HMedia81420",np.nan) if x.get("HMedia81420") is not None else np.nan)
            mo.append(day.month); yr.append(y); day+=dt.timedelta(1)
    tx,tn,hr,mo=map(lambda a:np.array(a,float),(tx,tn,hr,mo))
    hr[hr<=0]=np.nan
    i=int(np.argmin(abs(LAT-e["latitud"]))); j=int(np.argmin(abs(LON-e["longitud"])))
    djf=np.isin(mo,[12,1,2]); ok=~np.isnan(tx)
    tm=(tx+tn)/2; thi=(1.8*tm+32)-(0.55-0.0055*hr)*(1.8*tm-26)
    ny=10
    r={"nombre":e["nombre"],"lat":e["latitud"],"lon":e["longitud"],"celda":[float(LAT[i]),float(LON[j])],
       "cobertura_tx":round(float(ok.mean()),3),
       "est":{"tx_djf":np.nanmean(tx[djf]),"tx35_djf":np.nansum(tx[djf]>35)/np.mean(~np.isnan(tx[djf]))/ny,
              "fd":np.nansum(tn<0)/np.mean(~np.isnan(tn))/ny,"tn_jja":np.nanmean(tn[np.isin(mo,[6,7,8])]),
              "hr_djf":np.nanmean(hr[djf]),"thi72":np.nansum(thi>=72)/np.mean(~np.isnan(thi))/ny,
              "tx_mes":[float(np.nanmean(tx[mo==k])) for k in range(1,13)],"tn_mes":[float(np.nanmean(tn[mo==k])) for k in range(1,13)],"hr_mes":[float(np.nanmean(hr[mo==k])) for k in range(1,13)]}}
    K=["tx_djf","tx35_djf","fd","tn_jja","hr_djf","thi72"]
    r["nex"]={k:st.median(float(NEX[f"{m}|{k}"][i,j]) for m in MODELS) for k in K}
    r["nex"]["tx_mes"]=[st.median(float(NEX[f"{m}|tx_mes"][k,i,j]) for m in MODELS) for k in range(12)]
    r["era5"]={k:float(E5[k][i,j]) for k in K}
    res[s]=r
    print(f"{e['nombre'][:24]:24s} cob={r['cobertura_tx']}"," ".join(f"{k}: est {r['est'][k]:.1f} nex {r['nex'][k]:.1f} e5 {r['era5'][k]:.1f} |" for k in K))
json.dump(res,open("/tmp/w/est_val.json","w"),default=float,indent=1)
