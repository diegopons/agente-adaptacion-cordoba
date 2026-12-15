# Actualiza amenazas/indice.json sin romper lo que ya usa el bot (lista "departamentos" de Córdoba igual que antes)
# y agrega "provincias" con los departamentos de cada provincia y la ruta de su JSON y sus gráficos.
import json, sys, glob, os
AM=sys.argv[1]
J=json.load(open(f"{AM}/indice.json"))
PN=[("cordoba","Córdoba"),("buenos_aires","Buenos Aires"),("santa_fe","Santa Fe"),("entre_rios","Entre Ríos"),("la_pampa","La Pampa")]
prov=[]
for pid,pn in PN:
    if pid=="cordoba":
        deps=[{"id":d["id"],"id_completo":f"cordoba/{d['id']}","nombre":d["nombre"],"archivo":d["archivo"],"graficos":f"graficos/{d['id']}_<tema>.png"} for d in J["departamentos"]]
        nota="Datos v0.5 (corrección con 6 estaciones INTA, clases relativas a los 26 departamentos de Córdoba)."
    else:
        deps=[]
        for f in sorted(glob.glob(f"{AM}/{pid}/amenazas_*.json")):
            j=json.load(open(f)); deps.append({"id":j["id"],"id_completo":f"{pid}/{j['id']}","nombre":j["departamento"],"archivo":f"{pid}/amenazas_{j['id']}.json","graficos":f"graficos/{pid}/{j['id']}_<tema>.png"})
        deps.sort(key=lambda x:x["nombre"])
        nota="Datos v0.6 (corrección con estaciones INTA de la región, clases relativas a toda la región pampeana)."
    prov.append({"id":pid,"nombre":pn,"unidad":"partido" if pid=="buenos_aires" else "departamento","n":len(deps),"nota":nota,"departamentos":deps})
J["provincias"]=prov
J["temas_graficos"]=["temperatura","lluvia","heladas","olas_calor","frio_gdd","amenazas"]
J["metodo_clases_region"]=("Para Buenos Aires, Santa Fe, Entre Ríos y La Pampa: quintiles del puntaje de cada amenaza sobre sus 193 departamentos y partidos más los 26 de Córdoba "
  "(recalculados con el mismo método) y los 7 períodos juntos. Las clases de Córdoba en sus archivos siguen siendo las de v0.5 (relativas a Córdoba).")
json.dump(J,open(f"{AM}/indice.json","w"),ensure_ascii=False,indent=1)
print({p["id"]:p["n"] for p in prov})
