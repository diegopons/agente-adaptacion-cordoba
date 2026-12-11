# Agrega horas de frío, unidades de frío y grados-día por departamento (ensamble de 5 modelos) y las suma a los JSON.
import numpy as np, shapefile, json, os, unicodedata, re, glob, datetime as dt
from pyproj import Transformer
from shapely.geometry import shape, box
from shapely.ops import transform
SRC="/tmp/s/frio"; ll=np.load("/tmp/s/sub/latlon.npz"); LAT,LON=ll["lat"],ll["lon"]
OUT="/mnt/project-files/agente-climatico/datos/amenazas"
M=sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{SRC}/*.npz")); assert len(M)==5
Z={m:np.load(f"{SRC}/{m}.npz") for m in M}
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
I=[i for i in sorted({k.split("|")[1] for k in Z[M[0]].files}) if True]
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
V={d:{m:{p:{i:wmean(Z[m][f"{p}|{i}"],W[d]) for i in I} for p in P} for m in M} for d in D}
def ens(d,p,i):
    a=np.array([V[d][m][p][i] for m in M]); h=np.array([V[d][m]["historico"][i] for m in M]); c=a-h
    o=dict(med=float(np.nanmedian(a)),cambio=float(np.nanmedian(c)),p10=float(np.nanpercentile(c,10)),p90=float(np.nanpercentile(c,90)),acuerdo=int(max((c>0).sum(),(c<0).sum())))
    if i.startswith("lluvia"):
        pc=c/h*100; o.update(pct=float(np.median(pc)),pct10=float(np.percentile(pc,10)),pct90=float(np.percentile(pc,90)))
    return o
E={d:{p:{i:ens(d,p,i) for i in I} for p in P} for d in D}
LAB={"horas_frio":"Horas de frío, T < 7,2 °C, may-ago (horas)","horas_frio_0_7":"Horas de frío entre 0 y 7,2 °C, may-ago (horas)",
 "unidades_frio_utah":"Unidades de frío Utah modificado, may-ago","gd10_anual":"Grados-día base 10 °C, anual","gd10_sep_abr":"Grados-día base 10 °C, sep-abr (cultivos de verano y plagas)",
 "gd5_anual":"Grados-día base 5 °C, anual","gd5_may_nov":"Grados-día base 5 °C, may-nov (cultivos de invierno)"}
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
    J.setdefault("definiciones",{})
    J["definiciones"]["frio"]="Temperatura horaria estimada con Tmáx y Tmín diarias (medio coseno: mínima a las 6 h, máxima a las 15 h, y bajada hasta la mínima del día siguiente). Horas de frío: horas con T < 7,2 °C entre el 1/5 y el 31/8 (también 0-7,2 °C). Unidades de frío Utah modificado (Richardson et al. 1974; las sumas diarias negativas se llevan a 0). Es temperatura del aire en abrigo; en bajos y valles fríos puede haber más."
    J["definiciones"]["grados_dia"]="Grados-día = suma diaria de max(0, Tmedia − base), con Tmedia = (Tmáx + Tmín)/2. Base 10 °C para maíz, soja y la mayoría de las plagas; base 5 °C para trigo y otros cultivos de invierno. sep-abr es la temporada que termina en abril del año indicado. gdd10 (años impares, v0.1) sigue en el archivo; gd10_anual usa los 20 años continuos."
    json.dump(J,open(f,"w"),ensure_ascii=False,indent=1)
json.dump({"E":E,"V":V},open("/tmp/s/frio_resumen.json","w"))
for d in D:
    e=E[d]; print(f"{d[:14]:14s} HF {e['historico']['horas_frio']['med']:.0f} {e['ssp245_medio']['horas_frio']['cambio']:+.0f}/{e['ssp585_largo']['horas_frio']['cambio']:+.0f} ({e['ssp585_largo']['horas_frio']['acuerdo']}) Utah {e['historico']['unidades_frio_utah']['med']:.0f} {e['ssp585_largo']['unidades_frio_utah']['cambio']:+.0f} GD10sa {e['historico']['gd10_sep_abr']['med']:.0f} {e['ssp245_medio']['gd10_sep_abr']['cambio']:+.0f}/{e['ssp585_largo']['gd10_sep_abr']['cambio']:+.0f} GD5mn {e['historico']['gd5_may_nov']['med']:.0f} {e['ssp585_largo']['gd5_may_nov']['cambio']:+.0f}")
