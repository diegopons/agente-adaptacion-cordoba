# Agrega SPEI por departamento, ensamble de 5 modelos, y lo suma a los JSON de amenazas.
# Recalcula las clases de "sequia" y "exceso_hidrico" incorporando SPEI.
import numpy as np, shapefile, json, os, unicodedata, re, glob
from pyproj import Transformer
from shapely.geometry import shape, box
from shapely.ops import transform
SP="/tmp/s/spei"; ll=np.load("/tmp/s/sub/latlon.npz"); LAT,LON=ll["lat"],ll["lon"]
OUT="/mnt/project-files/agente-climatico/datos/amenazas"
M=sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{SP}/*.npz")); assert len(M)==5,M
Z={m:np.load(f"{SP}/{m}.npz") for m in M}
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
I=sorted({k.split("|")[1] for k in Z[M[0]].files})
tr=Transformer.from_crs(open("/tmp/geo/d.prj").read(),"EPSG:4326",always_xy=True).transform
r=shapefile.Reader("/tmp/geo/d",encoding="latin1")
NOM={"11":"Capital","12":"Calamuchita","13":"Colón","14":"Cruz del Eje","15":"General Roca","16":"General San Martín","17":"Ischilín","18":"Juárez Celman","19":"Marcos Juárez","20":"Minas","21":"Pocho","22":"Presidente Roque Sáenz Peña","23":"Punilla","24":"Río Cuarto","25":"Río Primero","26":"Río Seco","27":"Río Segundo","28":"San Alberto","29":"San Javier","30":"San Justo","31":"Santa María","32":"Sobremonte","33":"Tercero Arriba","34":"Totoral","35":"Tulumba","36":"Unión"}
def slug(s): s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower(); return re.sub(r"[^a-z0-9]+","_",s).strip("_")
dl=0.125; W={}
for sr in r.shapeRecords():
    g=transform(tr,shape(sr.shape.__geo_interface__)); nm=NOM[sr.record["codigo"]]
    w=np.zeros((len(LAT),len(LON)))
    for i,la in enumerate(LAT):
        for j,lo in enumerate(LON):
            c=box(lo-dl,la-dl,lo+dl,la+dl)
            if c.intersects(g): w[i,j]=c.intersection(g).area
    W[slug(nm)]=w/w.sum()
D=sorted(W); assert len(D)==26
V={d:{m:{p:{i:float(np.nansum(Z[m][f"{p}|{i}"]*W[d])) for i in I} for p in P} for m in M} for d in D}
def ens(d,p,i):
    a=np.array([V[d][m][p][i] for m in M]); h=np.array([V[d][m]["historico"][i] for m in M]); c=a-h
    return dict(med=float(np.median(a)),cambio=float(np.median(c)),p10=float(np.percentile(c,10)),p90=float(np.percentile(c,90)),acuerdo=int(max((c>0).sum(),(c<0).sum())))
E={d:{p:{i:ens(d,p,i) for i in I} for p in P} for d in D}
LAB={"spei12_media":"SPEI-12 medio","spei12_freq_seca":"Meses con sequía anual, SPEI-12 ≤ −1 (%)","spei12_freq_severa":"Meses con sequía anual severa, SPEI-12 ≤ −1,5 (%)",
 "spei12_freq_humeda":"Meses con exceso hídrico anual, SPEI-12 ≥ 1 (%)","spei12_dur_max":"Sequía anual más larga, SPEI-12 ≤ −1 (meses seguidos)",
 "spei3_freq_seca":"Meses con sequía estacional, SPEI-3 ≤ −1 (%)","spei3_freq_humeda":"Meses con exceso estacional, SPEI-3 ≥ 1 (%)",
 "spei3_feb":"SPEI-3 de dic-feb (verano), promedio","spei3_mar_mani_freq_seca":"Maní: años con ene-mar seco, SPEI-3 de marzo ≤ −1 (%)"}
R=lambda x:round(x,2) if abs(x)<10 else round(x,1)
J={d:json.load(open(f"{OUT}/amenazas_{d}.json")) for d in D}
for d in D:
    for i in I:
        e={"nombre":LAB[i],"historico":R(E[d]["historico"][i]["med"])}
        for p in P[1:]:
            x=E[d][p][i]; e[p]={"valor":R(x["med"]),"cambio":R(x["cambio"]),"rango_cambio":[R(x["p10"]),R(x["p90"])],"modelos_de_acuerdo":f'{x["acuerdo"]}/5'}
        J[d]["indices"][i]=e
# --- reclasificación de amenazas con SPEI ---
def val(d,p,i):
    e=J[d]["indices"][i]; return e["historico"] if p=="historico" else e[p]["valor"]
def rk(i,sg,d,p):
    allv=np.array([val(dd,pp,i)*sg for dd in D for pp in P]); v=val(d,p,i)*sg
    return (allv<v).mean()+0.5*(allv==v).mean()
GRUPOS={"sequia":[([("spei12_freq_seca",1),("spei3_freq_seca",1)],0.5),([("wb_djfm",-1),("cdd",1),("freq_sequia_djfm",1)],0.5)],
        "exceso_hidrico":[([("spei12_freq_humeda",1)],0.5),([("prcptot",1)],0.5)]}
NOMBRE={"sequia":"Sequía y déficit hídrico","exceso_hidrico":"Exceso hídrico"}
CL=["muy baja","baja","media","alta","muy alta"]
antes={d:{t:dict(J[d]["amenazas"][t]) for t in GRUPOS} for d in D}
for t,gr in GRUPOS.items():
    S={(d,p):sum(w*np.mean([rk(i,sg,d,p) for i,sg in ind]) for ind,w in gr) for d in D for p in P}
    cortes=np.percentile(list(S.values()),[20,40,60,80])
    for d in D:
        a=J[d]["amenazas"][t]; a["nombre"]=NOMBRE[t]
        for p in P: a[p]=CL[int(np.searchsorted(cortes,S[(d,p)],side="right"))]
        a["indices_usados"]=[i for ind,_ in gr for i,_ in ind]
for d in D:
    J[d]["spei"]={"metodo":"SPEI con P − ETP (Hargreaves) mensual, logística generalizada por L-momentos, calibrado en 1995-2014 de cada modelo con los 20 años continuos.",
                  "nota":"En el período histórico, la frecuencia de SPEI ≤ −1 vale cerca de 16 % por construcción. Los futuros usan los 20 años de cada horizonte."}
    json.dump(J[d],open(f"{OUT}/amenazas_{d}.json","w"),ensure_ascii=False,indent=1)
# tabla resumen
json.dump({"E":E,"antes":antes,"despues":{d:{t:J[d]["amenazas"][t] for t in GRUPOS} for d in D}},open("/tmp/s/resumen.json","w"),ensure_ascii=False)
for d in D:
    e=E[d]; print(f"{J[d]['departamento'][:16]:16s} F12 hist {e['historico']['spei12_freq_seca']['med']:5.1f} 245L {e['ssp245_largo']['spei12_freq_seca']['med']:5.1f} 585M {e['ssp585_medio']['spei12_freq_seca']['med']:5.1f} 585L {e['ssp585_largo']['spei12_freq_seca']['med']:5.1f} [{e['ssp585_largo']['spei12_freq_seca']['p10']:+.0f},{e['ssp585_largo']['spei12_freq_seca']['p90']:+.0f}] ac {e['ssp585_largo']['spei12_freq_seca']['acuerdo']} | seq {antes[d]['sequia']['ssp585_largo']}->{J[d]['amenazas']['sequia']['ssp585_largo']}")
