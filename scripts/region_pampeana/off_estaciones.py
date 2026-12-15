# Corrección de Tmáx y Tmín de NEX con estaciones convencionales INTA (SIGA), región pampeana.
# Para cada estación, modelo y mes: corrimiento = media estación − media NEX (celda más cercana), 1995-2014.
# Campo espacial por distancia inversa (w = 1/(d² + 75²), d en km), comparado con la mediana regional
# (método de Córdoba v0.5) por validación cruzada dejando una estación afuera.
import json, numpy as np, datetime as dt, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
os.environ["CORR"]="0"
import proc as P
EST="/tmp/p/est"; MODELS=os.environ.get("MODELS",",".join(P.MODELS)).split(",")
INFO={e["id"]:e for e in json.load(open(f"{EST}/estaciones.json"))}
IDS=[int(os.path.basename(f)[:-5]) for f in os.listdir(EST) if f[:-5].isdigit()]
NUG=75.0
def est_monthly(s):
    D=json.load(open(f"{EST}/{s}.json")); out={}
    for v,k in (("tx","tempAbrigo150Max"),("tn","tempAbrigo150Min")):
        acc={}
        for r in D:
            x=r.get(k)
            if x is None or not (-30<x<50): continue
            y,mo=int(r["fechaHora"][:4]),int(r["fechaHora"][5:7]); acc.setdefault((y,mo),[]).append(x)
        mm=np.full(12,np.nan)
        for mo in range(1,13):
            vals=[np.mean(a) for (y,m),a in acc.items() if m==mo and len(a)>=20]
            if len(vals)>=10: mm[mo-1]=np.mean(vals)
        out[v]=mm
    return out
def nex_monthly(m):
    acc={"tx":np.zeros((12,len(P.LAT),len(P.LON))),"tn":np.zeros((12,len(P.LAT),len(P.LON)))}; n=np.zeros(12)
    for y in range(1995,2015):
        q=P.load_year(m,"historical",y)
        for mo in range(1,13):
            k=q["mo"]==mo; acc["tx"][mo-1]+=q["tx"][k].mean(0); acc["tn"][mo-1]+=q["tn"][k].mean(0); n[mo-1]+=1
    return {v:a/n[:,None,None] for v,a in acc.items()}
def cell(lat,lon,valid):
    d=(P.LAT[:,None]-lat)**2+((P.LON[None,:]-lon)*np.cos(np.deg2rad(lat)))**2; d[~valid]=1e9
    return np.unravel_index(np.argmin(d),d.shape)
def km(la1,lo1,la2,lo2):
    return 111.2*np.sqrt((la1-la2)**2+((lo1-lo2)*np.cos(np.deg2rad((la1+la2)/2)))**2)
if __name__=="__main__":
    ES={s:est_monthly(s) for s in IDS}
    ok=[s for s in IDS if np.isfinite(ES[s]["tx"]).sum()==12 and np.isfinite(ES[s]["tn"]).sum()==12]
    print("estaciones válidas",len(ok),"de",len(IDS),[s for s in IDS if s not in ok])
    NX={m:nex_monthly(m) for m in MODELS}
    valid=np.isfinite(NX[MODELS[0]]["tx"][0])
    O={}  # O[m][v] -> (nest,12)
    for m in MODELS:
        O[m]={}
        for v in ("tx","tn"):
            a=[]
            for s in ok:
                i,j=cell(INFO[s]["latitud"],INFO[s]["longitud"],valid); a.append(ES[s][v]-NX[m][v][:,i,j])
            O[m][v]=np.array(a)
    la=np.array([INFO[s]["latitud"] for s in ok]); lo=np.array([INFO[s]["longitud"] for s in ok])
    # validación cruzada (error de la media anual y de verano/invierno), mediana de modelos
    cv={"idw":{"tx":[],"tn":[]},"mediana":{"tx":[],"tn":[]},"sin_corregir":{"tx":[],"tn":[]}}
    for k in range(len(ok)):
        oth=[x for x in range(len(ok)) if x!=k]; d=km(la[k],lo[k],la[oth],lo[oth]); w=1/(d**2+NUG**2); w/=w.sum()
        for v in ("tx","tn"):
            e_idw=np.median([np.abs(O[m][v][k]-(w[:,None]*O[m][v][oth]).sum(0)).mean() for m in MODELS])
            e_med=np.median([np.abs(O[m][v][k]-np.median(O[m][v][oth],0)).mean() for m in MODELS])
            e_raw=np.median([np.abs(O[m][v][k]).mean() for m in MODELS])
            cv["idw"][v].append(e_idw); cv["mediana"][v].append(e_med); cv["sin_corregir"][v].append(e_raw)
    for met in cv: print(met,{v:round(float(np.mean(cv[met][v])),2) for v in cv[met]})
    # campo por distancia inversa sobre la grilla
    GL,GO=np.meshgrid(P.LAT,P.LON,indexing="ij"); out={}
    d=km(GL[...,None],GO[...,None],la,lo); w=1/(d**2+NUG**2); w/=w.sum(-1,keepdims=True)
    for m in MODELS:
        for v in ("tx","tn"):
            out[f"{m}|{v}"]=np.einsum("yxs,sm->myx",w,O[m][v]).astype("float32")
    if os.path.exists("/tmp/p/off.npz"):  # conserva los modelos ya calculados
        old=dict(np.load("/tmp/p/off.npz")); old.update(out); out={k:v for k,v in old.items() if k not in ("lat","lon")}
    np.savez_compressed("/tmp/p/off.npz",**out,lat=P.LAT,lon=P.LON)
    tab={str(s):{"nombre":INFO[s]["nombre"],"provincia":INFO[s]["provincia"],"lat":INFO[s]["latitud"],"lon":INFO[s]["longitud"],
        "tx_dic_feb_estacion":round(float(np.mean(ES[s]["tx"][[11,0,1]])),2),"tn_jun_ago_estacion":round(float(np.mean(ES[s]["tn"][[5,6,7]])),2),
        "corr_tx_anual":round(float(np.median([O[m]["tx"][k].mean() for m in MODELS])),2),
        "corr_tx_dic_feb":round(float(np.median([O[m]["tx"][k][[11,0,1]].mean() for m in MODELS])),2),
        "corr_tn_anual":round(float(np.median([O[m]["tn"][k].mean() for m in MODELS])),2),
        "corr_tn_jun_ago":round(float(np.median([O[m]["tn"][k][[5,6,7]].mean() for m in MODELS])),2)} for k,s in enumerate(ok)}
    res={"metodo":f"Corrimiento mensual por modelo (media estación − media NEX en la celda más cercana, 1995-2014), interpolado con distancia inversa w = 1/(d² + {NUG:.0f}²), d en km.",
         "validacion_cruzada_error_medio_C":{met:{v:round(float(np.mean(cv[met][v])),2) for v in cv[met]} for met in cv},
         "estaciones":tab}
    json.dump(res,open("/tmp/p/estaciones_pampeana_vs_nex.json","w"),ensure_ascii=False,indent=1)
    for s,t in tab.items(): print(f"{t['nombre'][:28]:28s} Tx {t['corr_tx_anual']:+.2f} (dic-feb {t['corr_tx_dic_feb']:+.2f})  Tn {t['corr_tn_anual']:+.2f} (jun-ago {t['corr_tn_jun_ago']:+.2f})")
