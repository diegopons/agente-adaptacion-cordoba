import numpy as np, shapefile, json, os, unicodedata, re
from pyproj import Transformer
from shapely.geometry import shape, box
from shapely.ops import transform
z=np.load("/tmp/w/ens.npz"); LAT,LON=z["lat"],z["lon"]; LON=np.where(LON>180,LON-360,LON)
keys=[k for k in z.files if "|" in k]
M=sorted({k.split("|")[0] for k in keys}); I=sorted({k.split("|")[2] for k in keys})
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
tr=Transformer.from_crs(open("/tmp/geo/d.prj").read(),"EPSG:4326",always_xy=True).transform
r=shapefile.Reader("/tmp/geo/d",encoding="latin1")
NOM={"11":"Capital","12":"Calamuchita","13":"Colón","14":"Cruz del Eje","15":"General Roca","16":"General San Martín","17":"Ischilín","18":"Juárez Celman","19":"Marcos Juárez","20":"Minas","21":"Pocho","22":"Presidente Roque Sáenz Peña","23":"Punilla","24":"Río Cuarto","25":"Río Primero","26":"Río Seco","27":"Río Segundo","28":"San Alberto","29":"San Javier","30":"San Justo","31":"Santa María","32":"Sobremonte","33":"Tercero Arriba","34":"Totoral","35":"Tulumba","36":"Unión"}
dl=0.125; D={}
def slug(s): s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower(); return re.sub(r"[^a-z0-9]+","_",s.replace("pte.","presidente").replace("gral.","general")).strip("_")
for sr in r.shapeRecords():
    g=transform(tr,shape(sr.shape.__geo_interface__)); nm=NOM[sr.record["codigo"]]
    W=np.zeros((len(LAT),len(LON)))
    for i,la in enumerate(LAT):
        for j,lo in enumerate(LON):
            c=box(lo-dl,la-dl,lo+dl,la+dl)
            if c.intersects(g): W[i,j]=c.intersection(g).area
    D[slug(nm)]={"nombre":nm,"codigo":sr.record["codigo"],"W":W/W.sum(),"ncel":int((W>0).sum()),"centro":[round(g.centroid.y,3),round(g.centroid.x,3)]}
# dept x model x period x index
V={d:{m:{p:{i:float(np.nansum(z[f"{m}|{p}|{i}"]*D[d]["W"])) for i in I} for p in P} for m in M} for d in D}
def ens(d,p,i):
    a=np.array([V[d][m][p][i] for m in M]); h=np.array([V[d][m]["historico"][i] for m in M]); c=a-h
    return dict(med=float(np.median(a)),cambio=float(np.median(c)),p10=float(np.percentile(c,10)),p90=float(np.percentile(c,90)),acuerdo=int(max((c>0).sum(),(c<0).sum())))
E={d:{p:{i:ens(d,p,i) for i in I} for p in P} for d in D}
THREATS={
 "sequia":{"nombre":"Sequía y déficit hídrico","ind":[("wb_djfm",-1),("cdd",1),("freq_sequia_djfm",1)]},
 "calor":{"nombre":"Calor extremo en floración","ind":[("tx35_djf",1)]},
 "estres_termico_ganado":{"nombre":"Estrés térmico animal","ind":[("thi72",1),("thi79",1)]},
 "heladas":{"nombre":"Heladas tardías y tempranas","ind":[("fd_late",1),("frost_before_apr20",1)]},
 "lluvias_intensas":{"nombre":"Lluvias intensas","ind":[("r95p",1),("rx5day",1),("r20mm",1)]},
 "exceso_hidrico":{"nombre":"Exceso hídrico (aprox. por lluvia anual)","ind":[("prcptot",1)]},
}
pool={t:[] for t in THREATS}
def score(d,p,t):
    s=[]
    for i,sg in THREATS[t]["ind"]:
        allv=np.array([E[dd][pp][i]["med"]*sg for dd in D for pp in P]); v=E[d][p][i]["med"]*sg
        s.append((allv<v).mean()+0.5*(allv==v).mean())
    return float(np.mean(s))
S={d:{p:{t:score(d,p,t) for t in THREATS} for p in P} for d in D}
CL=["muy baja","baja","media","alta","muy alta"]
for t in THREATS:
    allS=np.array([S[d][p][t] for d in D for p in P]); THREATS[t]["cortes"]=list(np.percentile(allS,[20,40,60,80]))
def clase(t,s): return int(np.searchsorted(THREATS[t]["cortes"],s,side="right"))+1
LAB={"prcptot":"Lluvia anual (mm)","cdd":"Máx. días secos consecutivos","r20mm":"Días con lluvia ≥ 20 mm","rx1day":"Lluvia máx. en 1 día (mm)","rx5day":"Lluvia máx. en 5 días (mm)","r95p":"Lluvia en días extremos, >p95 (mm/año)",
 "tx35_djf":"Días con máx. > 35 °C en dic-feb","tx35":"Días con máx. > 35 °C al año","txx":"Temperatura máxima absoluta (°C)","fd":"Días con helada al año","fd_late":"Heladas después del 15/9 (días)","frost_before_apr20":"Años con helada antes del 20/4 (%)",
 "thi72":"Días con ITH ≥ 72 (alerta)","thi79":"Días con ITH ≥ 79 (peligro)","wb":"Balance P − ETP anual (mm)","wb_djfm":"Balance P − ETP dic-mar (mm)","freq_sequia_djfm":"Años con verano seco (%)","gdd10":"Grados-día base 10 °C",
 "mani_p_on":"Maní: lluvia oct-nov en siembra (mm)","freq_siembra_seca_mani":"Maní: años con siembra seca (%)","mani_tx35_dj":"Maní: días > 35 °C en dic-ene (floración)","mani_cdd_dj":"Maní: máx. días secos en dic-ene","mani_wb_fm":"Maní: balance P − ETP feb-mar (mm)","freq_sequia_mani_fm":"Maní: años con llenado seco (%)","mani_p10_am":"Maní: días con lluvia > 10 mm en abr-may","mani_frost_oct":"Maní: heladas después del 1/10 (días)"}
OUT="/mnt/project-files/agente-climatico/datos/amenazas"; os.makedirs(OUT,exist_ok=True)
R=lambda x:round(x,1)
idx=[]
for d,info in D.items():
    j={"departamento":info["nombre"],"id":d,"codigo":info["codigo"],"centroide":info["centro"],"celdas_0_25":info["ncel"],
       "referencia":"1995-2014 (años impares)","modelos":M,"escenarios":{"ssp245":"intermedio","ssp585":"altas emisiones (pesimista)"},
       "horizontes":{"corto":"2021-2040","medio":"2041-2060","largo":"2081-2100"},"amenazas":{},"indices":{}}
    for t,ti in THREATS.items():
        j["amenazas"][t]={"nombre":ti["nombre"],"historico":CL[clase(t,S[d]["historico"][t])-1]}
        for p in P[1:]: j["amenazas"][t][p]=CL[clase(t,S[d][p][t])-1]
    for i in I:
        if i in ("mani_frost_oct",): pass
        e={"nombre":LAB.get(i,i),"historico":R(E[d]["historico"][i]["med"])}
        for p in P[1:]:
            x=E[d][p][i]; e[p]={"valor":R(x["med"]),"cambio":R(x["cambio"]),"rango_cambio":[R(x["p10"]),R(x["p90"])],"modelos_de_acuerdo":f'{x["acuerdo"]}/5'}
        j["indices"][i]=e
    json.dump(j,open(f"{OUT}/amenazas_{d}.json","w"),ensure_ascii=False,indent=1)
    idx.append({"id":d,"nombre":info["nombre"],"archivo":f"amenazas_{d}.json"})
json.dump({"departamentos":sorted(idx,key=lambda x:x["nombre"]),"clases":CL,"metodo_clases":"Quintiles del puntaje de cada amenaza sobre los 26 departamentos y los 7 períodos juntos (valor absoluto del ensamble), así el nivel sube si la amenaza crece en el tiempo."},open(f"{OUT}/indice.json","w"),ensure_ascii=False,indent=1)
print(len(idx))
# summary table
for d in sorted(D,key=lambda x:D[x]["centro"][0],reverse=True):
    print(f'{D[d]["nombre"][:18]:18s}', " ".join(f'{t[:6]}:{clase(t,S[d]["historico"][t])}>{clase(t,S[d]["ssp585_largo"][t])}' for t in THREATS), "TX35djf",R(E[d]["historico"]["tx35_djf"]["med"]),"+",R(E[d]["ssp585_medio"]["tx35_djf"]["cambio"]),"P",R(E[d]["historico"]["prcptot"]["med"]))
