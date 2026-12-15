# Límites departamentales simplificados (IGN) para el bot: ubicación compartida -> departamento y alertas del SMN por polígono.
import json, sys
from shapely.geometry import shape, mapping
from shapely.validation import make_valid
META=json.load(open("/tmp/p/deptos_meta.json"))
PROV={"06":"buenos_aires","14":"cordoba","30":"entre_rios","42":"la_pampa","82":"santa_fe"}
import unicodedata, re
def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","_",s).strip("_")
out={}
for code,pid in PROV.items():
    for f in json.load(open(f"/tmp/p/geo/d_{code}.json"))["features"]:
        key=f"{pid}/{slug(f['properties']['nam'])}"; g=make_valid(shape(f["geometry"])).simplify(0.01,preserve_topology=True)
        polys=[g] if g.geom_type=="Polygon" else [p for p in getattr(g,"geoms",[]) if p.geom_type=="Polygon"]
        polys=[p for p in polys if p.area>1e-4] or sorted(polys,key=lambda p:-p.area)[:1]
        rings=[[[[round(x,3),round(y,3)] for x,y in p.exterior.coords]]+[[[round(x,3),round(y,3)] for x,y in h.coords] for h in p.interiors] for p in polys]
        m=META[key]; out[key]={"nombre":m["departamento"],"provincia":m["provincia"],"centro":m["centroide"],"poligonos":rings}
json.dump(out,open(sys.argv[1],"w"),ensure_ascii=False,separators=(",",":"))
print(len(out))
