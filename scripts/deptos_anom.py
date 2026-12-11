# Agrega anomalías, heladas y olas de calor por departamento (ensamble de 5 modelos) y las suma a los JSON.
import numpy as np, shapefile, json, os, unicodedata, re, glob, datetime as dt
from pyproj import Transformer
from shapely.geometry import shape, box
from shapely.ops import transform
SRC="/tmp/s/anom"; ll=np.load("/tmp/s/sub/latlon.npz"); LAT,LON=ll["lat"],ll["lon"]
OUT="/mnt/project-files/agente-climatico/datos/amenazas"
M=sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{SRC}/*.npz")); assert len(M)==5
Z={m:np.load(f"{SRC}/{m}.npz") for m in M}
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
I=[i for i in sorted({k.split("|")[1] for k in Z[M[0]].files}) if i!="tx_p90_enero"]
tr=Transformer.from_crs(open("/tmp/geo/d.prj").read(),"EPSG:4326",always_xy=True).transform
r=shapefile.Reader("/tmp/geo/d",encoding="latin1")
NOM={"11":"Capital","12":"Calamuchita","13":"Colón","14":"Cruz del Eje","15":"General Roca","16":"General San Martín","17":"Ischilín","18":"Juárez Celman","19":"Marcos Juárez","20":"Minas","21":"Pocho","22":"Presidente Roque Sáenz Peña","23":"Punilla","24":"Río Cuarto","25":"Río Primero","26":"Río Seco","27":"Río Segundo","28":"San Alberto","29":"San Javier","30":"San Justo","31":"Santa María","32":"Sobremonte","33":"Tercero Arriba","34":"Totoral","35":"Tulumba","36":"Unión"}
def slug(s): s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower(); return re.sub(r"[^a-z0-9]+","_",s).strip("_")
dl=0.125; W={}
for sr in r.shapeRecords():
    g=transform(tr,shape(sr.shape.__geo_interface__)); w=np.zeros((len(LAT),len(LON)))
    for i,la in enumerate(LAT):
        for j,lo in enumerate(LON):
            c=box(lo-dl,la-dl,lo+dl,la+dl)
            if c.intersects(g): w[i,j]=c.intersection(g).area
    W[slug(NOM[sr.record["codigo"]])]=w/w.sum()
D=sorted(W)
def wmean(x,w):
    ok=np.isfinite(x)&(w>0)
    return float((x[ok]*w[ok]).sum()/w[ok].sum()) if ok.any() else float("nan")
V={d:{m:{p:{i:wmean(Z[m][f"{p}|{i}"],W[d]) for i in I+["tx_p90_enero"]} for p in P} for m in M} for d in D}
def ens(d,p,i):
    a=np.array([V[d][m][p][i] for m in M]); h=np.array([V[d][m]["historico"][i] for m in M]); c=a-h
    o=dict(med=float(np.nanmedian(a)),cambio=float(np.nanmedian(c)),p10=float(np.nanpercentile(c,10)),p90=float(np.nanpercentile(c,90)),acuerdo=int(max((c>0).sum(),(c<0).sum())))
    if i.startswith("lluvia"):
        pc=c/h*100; o.update(pct=float(np.median(pc)),pct10=float(np.percentile(pc,10)),pct90=float(np.percentile(pc,90)))
    return o
E={d:{p:{i:ens(d,p,i) for i in I} for p in P} for d in D}
EST={"anual":"anual","djf":"verano (dic-feb)","mam":"otoño (mar-may)","jja":"invierno (jun-ago)","son":"primavera (sep-nov)"}
LAB={}
for e,t in EST.items():
    LAB[f"tmedia_{e}"]=f"Temperatura media {t} (°C)"; LAB[f"tmax_{e}"]=f"Temperatura máxima media {t} (°C)"
    LAB[f"tmin_{e}"]=f"Temperatura mínima media {t} (°C)"; LAB[f"lluvia_{e}"]=f"Lluvia {t} (mm)"
LAB.update({"helada_primera_doy":"Fecha media de la primera helada (día del año)","helada_ultima_doy":"Fecha media de la última helada (día del año)",
 "periodo_libre_heladas":"Período libre de heladas (días)","anios_con_helada":"Años con al menos una helada (%)",
 "olas_calor_n":"Olas de calor por temporada (oct-mar)","olas_calor_dias":"Días en ola de calor por temporada","olas_calor_duracion":"Duración media de las olas de calor (días)"})
def fecha(doy):
    if not np.isfinite(doy): return None
    return (dt.date(2001,1,1)+dt.timedelta(int(round(doy))-1)).strftime("%d/%m")
R=lambda x:None if not np.isfinite(x) else (round(x,2) if abs(x)<10 else round(x,1))
for d in D:
    f=f"{OUT}/amenazas_{d}.json"; J=json.load(open(f))
    for i in I:
        e={"nombre":LAB[i],"historico":R(E[d]["historico"][i]["med"])}
        if i.endswith("_doy"): e["historico_fecha"]=fecha(E[d]["historico"][i]["med"])
        for p in P[1:]:
            x=E[d][p][i]; q={"valor":R(x["med"]),"cambio":R(x["cambio"]),"rango_cambio":[R(x["p10"]),R(x["p90"])],"modelos_de_acuerdo":f'{x["acuerdo"]}/5'}
            if "pct" in x: q["cambio_pct"]=R(x["pct"]); q["rango_cambio_pct"]=[R(x["pct10"]),R(x["pct90"])]
            if i.endswith("_doy"): q["fecha"]=fecha(x["med"])
            e[p]=q
        J["indices"][i]=e
    J["definiciones"]={
     "anomalias":"Cambio respecto de 1995-2014 con los 20 años continuos de cada horizonte. Estaciones: verano dic-feb (diciembre del año anterior), otoño mar-may, invierno jun-ago, primavera sep-nov. Lluvia en mm por estación o año; cambio_pct es el cambio relativo de cada modelo, mediana y rango p10-p90.",
     "heladas":"Helada: temperatura mínima del aire (2 m) menor a 0 °C. Fechas como día del año (1 = 1/1) y en 'fecha' como dd/mm, promedio de los años con helada. Período libre: días entre la última helada de un año y la primera del siguiente (máx. 365). En el abrigo meteorológico; a nivel del suelo hay más heladas.",
     "olas_calor":f"Al menos 3 días seguidos en que la máxima y la mínima superan su percentil 90 del día (ventana de 15 días, 1995-2014, de cada modelo), entre octubre y marzo (criterio tipo SMN). El percentil 90 de la máxima en enero vale unos {np.median([V[d][m]['historico']['tx_p90_enero'] for m in M]):.0f} °C en este departamento. Por temporada oct-mar."}
    json.dump(J,open(f,"w"),ensure_ascii=False,indent=1)
json.dump({"E":E,"V":V},open("/tmp/s/anom_resumen.json","w"))
for d in D:
    e=E[d]; print(f"{d[:14]:14s} Tm {e['historico']['tmedia_anual']['med']:.1f} +{e['ssp245_medio']['tmedia_anual']['cambio']:.1f}/+{e['ssp585_largo']['tmedia_anual']['cambio']:.1f} P {e['historico']['lluvia_anual']['med']:.0f} {e['ssp585_largo']['lluvia_anual']['pct']:+.0f}% hel1 {fecha(e['historico']['helada_primera_doy']['med'])}->{fecha(e['ssp585_largo']['helada_primera_doy']['med'])} ult {fecha(e['historico']['helada_ultima_doy']['med'])}->{fecha(e['ssp585_largo']['helada_ultima_doy']['med'])} libre {e['historico']['periodo_libre_heladas']['med']:.0f}{e['ssp585_largo']['periodo_libre_heladas']['cambio']:+.0f} OC {e['historico']['olas_calor_n']['med']:.1f}->{e['ssp245_medio']['olas_calor_n']['med']:.1f}/{e['ssp585_largo']['olas_calor_n']['med']:.1f} dias {e['historico']['olas_calor_dias']['med']:.0f}->{e['ssp585_largo']['olas_calor_dias']['med']:.0f}")
