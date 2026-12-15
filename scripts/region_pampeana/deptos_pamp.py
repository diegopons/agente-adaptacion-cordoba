# Agrega por departamento (ensamble de 5 modelos), clasifica amenazas y escribe los JSON con el mismo formato que Córdoba v0.5.
# Uso: python3 deptos_pamp.py <carpeta_amenazas_repo>
# Las clases (quintiles) se calculan con todos los departamentos de las 5 provincias y los 7 períodos juntos.
# Córdoba se recalcula solo como control (no se sobrescriben sus JSON); la comparación queda en /tmp/p/control_cordoba.json.
import numpy as np, json, os, sys, glob, datetime as dt
REPO=sys.argv[1]; RES=os.environ.get("RES","/tmp/p/res")
M=["ACCESS-CM2","GFDL-ESM4","MPI-ESM1-2-HR","MRI-ESM2-0","NorESM2-MM"]
Z={m:dict(np.load(f"{RES}/{m}.npz")) for m in M}
Pw=np.load("/tmp/p/pesos_pamp.npz"); META=json.load(open("/tmp/p/deptos_meta.json"))
D=[k for k in Pw.files if k not in ("lat","lon")]
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
I=sorted({k.split("|")[1] for k in Z[M[0]] if "|" in k})
WM=np.stack([Pw[d].ravel() for d in D])  # (ndep, ncel)
def wmeans(x):  # promedio ponderado por departamento ignorando celdas sin dato
    x=x.ravel(); ok=np.isfinite(x); w=WM*ok; s=w.sum(1)
    with np.errstate(all="ignore"): return np.where(s>0,(w@np.where(ok,x,0))/s,np.nan)
V={d:{m:{p:{} for p in P} for m in M} for d in D}
for m in M:
    for p in P:
        for i in I:
            r=wmeans(Z[m][f"{p}|{i}"])
            for k,d in enumerate(D): V[d][m][p][i]=float(r[k])
def ens(d,p,i):
    a=np.array([V[d][m][p][i] for m in M]); h=np.array([V[d][m]["historico"][i] for m in M]); c=a-h
    o=dict(med=float(np.nanmedian(a)),cambio=float(np.nanmedian(c)),p10=float(np.nanpercentile(c,10)),p90=float(np.nanpercentile(c,90)),acuerdo=int(max((c>0).sum(),(c<0).sum())))
    if i.startswith("lluvia"):
        pc=c/h*100; o.update(pct=float(np.median(pc)),pct10=float(np.percentile(pc,10)),pct90=float(np.percentile(pc,90)))
    return o
E={d:{p:{i:ens(d,p,i) for i in I} for p in P} for d in D}
# ---- amenazas (mismos grupos y pesos que Córdoba v0.5) ----
TH={"sequia":("Sequía y déficit hídrico",[([("spei12_freq_seca",1),("spei3_freq_seca",1)],0.5),([("wb_djfm",-1),("cdd",1),("freq_sequia_djfm",1)],0.5)]),
    "calor":("Calor extremo en floración",[([("tx35_djf",1)],1)]),
    "estres_termico_ganado":("Estrés térmico animal",[([("thi72",1),("thi79",1)],1)]),
    "heladas":("Heladas tardías y tempranas",[([("fd_late",1),("frost_before_apr20",1)],1)]),
    "lluvias_intensas":("Lluvias intensas",[([("r95p",1),("rx5day",1),("r20mm",1)],1)]),
    "exceso_hidrico":("Exceso hídrico",[([("spei12_freq_humeda",1)],0.5),([("prcptot",1)],0.5)])}
CL=["muy baja","baja","media","alta","muy alta"]
def rk(i,sg,d,p,pool):
    v=E[d][p][i]["med"]*sg; return (pool<v).mean()+0.5*(pool==v).mean()
CLS={}; CORTES={}
for t,(nm,gr) in TH.items():
    pools={i:np.array([E[dd][pp][i]["med"]*sg for dd in D for pp in P]) for ind,_ in gr for i,sg in ind}
    S={(d,p):sum(w*np.mean([rk(i,sg,d,p,pools[i]) for i,sg in ind]) for ind,w in gr) for d in D for p in P}
    c=np.percentile(list(S.values()),[20,40,60,80]); CORTES[t]=c.tolist()
    for (d,p),s in S.items(): CLS.setdefault(d,{}).setdefault(t,{})[p]=CL[int(np.searchsorted(c,s,side="right"))]
# ---- etiquetas y definiciones tomadas de un JSON de Córdoba v0.5 ----
REF=json.load(open(f"{REPO}/amenazas_marcos_juarez.json"))
LAB={i:e["nombre"] for i,e in REF["indices"].items()}
LAB["trigo_tx30_on"]="Trigo: días con máx. > 30 °C en oct-nov (espigazón y llenado)"
def fecha(doy):
    if doy is None or not np.isfinite(doy): return None
    return (dt.date(2001,1,1)+dt.timedelta(int(round(doy))-1)).strftime("%d/%m")
R=lambda x:None if x is None or not np.isfinite(x) else (round(x,2) if abs(x)<10 else round(x,1))
ORD=list(REF["indices"].keys())+["trigo_tx30_on"]
OFFJ=json.load(open("/tmp/p/estaciones_pampeana_vs_nex.json"))
NEST=len(OFFJ["estaciones"])
CORR_TXT=(f"Tmáx y Tmín diarias de NEX corregidas con {NEST} estaciones convencionales INTA (SIGA, 1995-2014) de Buenos Aires, Santa Fe, Entre Ríos, La Pampa y Córdoba: "
 "corrimiento mensual por modelo (media de la estación − media NEX), interpolado entre estaciones por distancia inversa. A diferencia de Córdoba v0.5 (una sola corrección regional, mediana de 6 estaciones), "
 "acá la corrección varía en el espacio (en validación cruzada dio un poco menos de error que la mediana regional). Se aplica igual a todos los períodos, así que los cambios futuros casi no se mueven. "
 "Afecta días > 35 °C, Tx máx., heladas, fechas de helada, período libre, horas y unidades de frío, grados-día, días > 30 °C en oct-nov y temperaturas medias. "
 "No afecta ITH, olas de calor, SPEI ni balance hídrico (calculados con NEX sin corregir). El oeste de La Pampa no tiene estaciones INTA cerca: ahí la corrección es, sobre todo, la de Anguil y Bordenave.")
OUT={}
for d in D:
    mt=META[d]; pid=mt["provincia_id"]
    j={"departamento":mt["departamento"],"provincia":mt["provincia"],"id":mt["id"],"codigo":mt["codigo_indec"],"centroide":mt["centroide"],"celdas_0_25":mt["celdas_0_25"],
       "referencia":"1995-2014 (años impares)","modelos":M,"escenarios":REF["escenarios"],"horizontes":REF["horizontes"],"amenazas":{},"indices":{}}
    for t,(nm,gr) in TH.items():
        a={"nombre":nm,**{p:CLS[d][t][p] for p in P}}
        if t in ("sequia","exceso_hidrico"): a["indices_usados"]=[i for ind,_ in gr for i,_ in ind]
        j["amenazas"][t]=a
    for i in ORD:
        if i not in I: continue
        e={"nombre":LAB[i],"historico":R(E[d]["historico"][i]["med"])}
        if i.endswith("_doy"): e["historico_fecha"]=fecha(E[d]["historico"][i]["med"])
        for p in P[1:]:
            x=E[d][p][i]; q={"valor":R(x["med"]),"cambio":R(x["cambio"]),"rango_cambio":[R(x["p10"]),R(x["p90"])],"modelos_de_acuerdo":f'{x["acuerdo"]}/5'}
            if "pct" in x: q["cambio_pct"]=R(x["pct"]); q["rango_cambio_pct"]=[R(x["pct10"]),R(x["pct90"])]
            if i.endswith("_doy"): q["fecha"]=fecha(x["med"])
            e[p]=q
        j["indices"][i]=e
    j["spei"]=REF["spei"]
    df=dict(REF["definiciones"])
    tx90=np.median([V[d][m]["historico"]["tx_p90_enero"] for m in M])
    df["olas_calor"]=df["olas_calor"].rsplit("El percentil 90",1)[0]+f"El percentil 90 de la máxima en enero vale unos {tx90:.0f} °C en este departamento. Por temporada oct-mar."
    df["correccion_estaciones"]=CORR_TXT
    df["trigo"]="Días con temperatura máxima > 30 °C entre el 1/10 y el 30/11 (espigazón, antesis y llenado del trigo en la región pampeana). Con Tmáx corregida por estaciones."
    df["clases"]="Quintiles del puntaje de cada amenaza sobre los 193 departamentos de Buenos Aires, Santa Fe, Entre Ríos y La Pampa más los 26 de Córdoba (recalculados con este mismo método) y los 7 períodos juntos."
    j["definiciones"]=df
    j["indices"].pop("tx_p90_enero",None)
    OUT[d]=j
for d,j in OUT.items():
    if d.startswith("cordoba/"): continue
    pid,did=d.split("/"); os.makedirs(f"{REPO}/{pid}",exist_ok=True)
    json.dump(j,open(f"{REPO}/{pid}/amenazas_{did}.json","w"),ensure_ascii=False,indent=1)
# ---- control: Córdoba recalculada vs JSON v0.5 publicados ----
ctrl={}
for d in [x for x in D if x.startswith("cordoba/")]:
    did=d.split("/")[1]; old=json.load(open(f"{REPO}/amenazas_{did}.json")); new=OUT[d]; c={}
    for i in ["tmedia_anual","tmax_djf","tmin_jja","tx35_djf","fd","fd_late","prcptot","lluvia_anual","spei12_freq_seca","thi72","olas_calor_dias","horas_frio","gd10_sep_abr","helada_primera_doy","periodo_libre_heladas"]:
        if i in old["indices"]: c[i]={"v05":old["indices"][i]["historico"],"nuevo":new["indices"][i]["historico"],
            "cambio585L_v05":old["indices"][i]["ssp585_largo"]["cambio"],"cambio585L_nuevo":new["indices"][i]["ssp585_largo"]["cambio"]}
    c["clases_hist_585L"]={t:[old["amenazas"][t]["historico"]+">"+old["amenazas"][t]["ssp585_largo"],new["amenazas"][t]["historico"]+">"+new["amenazas"][t]["ssp585_largo"]] for t in TH}
    ctrl[did]=c
json.dump(ctrl,open("/tmp/p/control_cordoba.json","w"),ensure_ascii=False,indent=1)
json.dump({"V":V,"E":E,"cortes":CORTES},open("/tmp/p/resumen_pamp.json","w"))
from collections import Counter
for t in TH: print(t,Counter(OUT[d]["amenazas"][t]["historico"] for d in D if not d.startswith("cordoba")),"->585L",Counter(OUT[d]["amenazas"][t]["ssp585_largo"] for d in D if not d.startswith("cordoba")))
print(len(OUT)-26,"JSON escritos")
