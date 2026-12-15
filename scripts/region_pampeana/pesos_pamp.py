# Pesos por departamento (fracción de área de cada celda de 0,25°) con los límites del IGN (capa ign:departamento, WFS).
# Provincias: Buenos Aires (06), Córdoba (14, solo para control), Entre Ríos (30), La Pampa (42) y Santa Fe (82).
import json, numpy as np, unicodedata, re, sys, os
from shapely.geometry import shape, box
from shapely.validation import make_valid
GEO="/tmp/p/geo"; OUT="/tmp/p/pesos_pamp.npz"
PROV={"06":("buenos_aires","Buenos Aires"),"14":("cordoba","Córdoba"),"30":("entre_rios","Entre Ríos"),"42":("la_pampa","La Pampa"),"82":("santa_fe","Santa Fe")}
BOX=(-41.5,-27.75,-68.5,-56.5)
ll=np.load("/tmp/p/sub/latlon.npz"); LATA,LONA=ll["lat"],ll["lon"]
LAT=LATA[(LATA>=BOX[0])&(LATA<=BOX[1])]; LON=LONA[(LONA>=BOX[2])&(LONA<=BOX[3])]
def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","_",s).strip("_")
dl=0.125; W={}; META={}
for code,(pid,pnom) in PROV.items():
    for f in json.load(open(f"{GEO}/d_{code}.json"))["features"]:
        p=f["properties"]; g=make_valid(shape(f["geometry"]))
        x0,y0,x1,y1=g.bounds
        I=np.where((LAT+dl>y0)&(LAT-dl<y1))[0]; J=np.where((LON+dl>x0)&(LON-dl<x1))[0]
        w=np.zeros((len(LAT),len(LON)))
        for i in I:
            for j in J:
                c=box(LON[j]-dl,LAT[i]-dl,LON[j]+dl,LAT[i]+dl)
                if c.intersects(g): w[i,j]=c.intersection(g).area
        did=slug(p["nam"]); key=f"{pid}/{did}"
        assert key not in W, key
        W[key]=w/w.sum()
        c=g.representative_point() if not g.centroid.within(g) else g.centroid
        META[key]={"provincia":pnom,"provincia_id":pid,"departamento":p["nam"],"id":did,"codigo_indec":p["in1"],
                   "centroide":[round(c.y,3),round(c.x,3)],"celdas_0_25":int((w>0).sum()),"area_km2":None}
np.savez_compressed(OUT,lat=LAT,lon=LON,**W)
json.dump(META,open("/tmp/p/deptos_meta.json","w"),ensure_ascii=False,indent=1)
from collections import Counter
print(len(W),Counter(k.split("/")[0] for k in W))
