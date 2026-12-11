# Regenera gráficos de temperatura, heladas y frío desde los JSON (v0.5), sin los resúmenes por modelo.
# Mediana = valor del JSON; rango entre modelos = rango_cambio del JSON trasladado al valor.
import sys, json, glob, os
AM="/mnt/project-files/agente-climatico/datos/amenazas"; OUT=sys.argv[1]
sys.argv=[sys.argv[0],OUT]
sys.path.insert(0,"/mnt/project-files/agente-climatico/datos/scripts")
import graficos as g, matplotlib.pyplot as plt
P=["historico","ssp245_corto","ssp245_medio","ssp245_largo","ssp585_corto","ssp585_medio","ssp585_largo"]
MS=["m1","m2","m3","m4","m5"]
J={os.path.basename(f)[9:-5]:json.load(open(f)) for f in glob.glob(f"{AM}/amenazas_*.json")}
E={};V={}
for d,j in J.items():
    E[d]={p:{} for p in P}; V[d]={m:{p:{} for p in P} for m in MS}
    for i,e in j["indices"].items():
        h=e["historico"]; E[d]["historico"][i]={"med":h if h is not None else float("nan")}
        for m in MS: V[d][m]["historico"][i]=h
        for p in P[1:]:
            q=e[p]; v=q.get("valor"); E[d][p][i]={"med":v if v is not None else float("nan"),"cambio":q.get("cambio"),"rango":q.get("rango_cambio")}
            if v is None or q.get("cambio") is None: continue
            lo=v+(q["rango_cambio"][0]-q["cambio"]); hi=v+(q["rango_cambio"][1]-q["cambio"])
            for m,x in zip(MS,[lo,lo,v,hi,hi]): V[d][m][p][i]=x
g.E=E; g.V=V; g.VF=V; g.M=MS
def ch(d,p,i,pct=False):
    e=E[d][p][i]; return float(e["cambio"]),float(e["rango"][0]),float(e["rango"][1])
g.ch=ch
TEMAS=[("temperatura",g.temp),("heladas",g.heladas),("frio_gdd",g.frio)]
for d in sorted(J):
    nm=J[d]["departamento"]
    for k,fn in TEMAS:
        f=fn(d,nm); f.savefig(f"{OUT}/{d}_{k}.png",dpi=150,facecolor="white"); plt.close(f)
print("ok",len(J))
