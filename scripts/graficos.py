# Gráficos PNG por departamento para el bot (Telegram sendPhoto). 1080 x 1350 px, etiquetas en español.
import json, numpy as np, os, sys, datetime as dt
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.ticker
from matplotlib.patches import FancyBboxPatch
AM="/mnt/project-files/agente-climatico/datos/amenazas"; OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
R=json.load(open("/tmp/s/anom_resumen.json")); V,E=R["V"],R["E"]
RF=json.load(open("/tmp/s/frio_resumen.json")); VF=RF["V"]
M=sorted(next(iter(V.values())).keys())
C={"ssp245":"#257de0","ssp585":"#f47230","hist":"#9a9a9a"}
SCN={"ssp245":"SSP2-4.5 (intermedio)","ssp585":"SSP5-8.5 (altas emisiones)"}
HZ=[("corto","2021-40"),("medio","2041-60"),("largo","2081-2100")]
TXT="#191919"; TX2="#666666"; GRID="#e6e6e6"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":15,"axes.edgecolor":"#bbbbbb","axes.labelcolor":TX2,"xtick.color":TX2,"ytick.color":TX2,"text.color":TXT})
def fmt(x,d=1): return f"{x:+.{d}f}".replace(".",",").replace("-","−")
def num(x,d=1): return f"{x:.{d}f}".replace(".",",")
def fig(title,sub):
    f=plt.figure(figsize=(7.2,9),dpi=150)
    f.text(0.06,0.965,title,fontsize=22,weight="bold",va="top")
    f.text(0.06,0.918,sub,fontsize=13,color=TX2,va="top",linespacing=1.4)
    return f
def legend(f,y=0.035):
    for k,(s,lab) in enumerate(SCN.items()):
        x=0.06+k*0.47; f.patches.append(FancyBboxPatch((x,y),0.03,0.02,boxstyle="round,pad=0,rounding_size=0.004",transform=f.transFigure,color=C[s],figure=f))
        f.text(x+0.04,y+0.01,lab,fontsize=13,va="center")
def style(ax,zero=True):
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.spines["left"].set_visible(False); ax.tick_params(length=0)
    ax.yaxis.grid(True,color=GRID,lw=1); ax.set_axisbelow(True)
    if zero: ax.axhline(0,color="#888888",lw=1.2)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v,_: (f"{v:g}").replace(".",",").replace("-","−")))
def bars(ax,groups,get,unit,d=1):
    # get(s,g) -> (mediana, p10, p90)
    x=np.arange(len(groups)); w=0.36
    for k,s in enumerate(SCN):
        vals=[get(s,g) for g in groups]
        xs=x+(k-0.5)*(w+0.03)
        for xi,(v,lo,hi) in zip(xs,vals):
            ax.bar(xi,v,w,color=C[s],zorder=2)
            ax.plot([xi,xi],[lo,hi],color="#333333",lw=1.6,zorder=3); ax.plot([xi-0.06,xi+0.06],[lo,lo],color="#333333",lw=1.6,zorder=3); ax.plot([xi-0.06,xi+0.06],[hi,hi],color="#333333",lw=1.6,zorder=3)
            ax._labs=getattr(ax,"_labs",[])+[(xi,max(hi,v,0),fmt(v,d)+unit)]
    ax.set_xticks(x); style(ax)
def ax_pad(ax): return 0
def pctl(a,q): return float(np.percentile(a,q))
def ch(d,p,i,pct=False):
    h=np.array([V[d][m]["historico"][i] for m in M]); a=np.array([V[d][m][p][i] for m in M]); c=(a-h)/h*100 if pct else a-h
    return float(np.median(c)),pctl(c,10),pctl(c,90)
def headroom(ax):
    lo,hi=ax.get_ylim(); ax.set_ylim(min(lo,0),hi+(hi-min(lo,0))*0.15)
    pad=(ax.get_ylim()[1]-ax.get_ylim()[0])*0.025
    for xi,y,t in getattr(ax,"_labs",[]): ax.text(xi,y+pad,t,ha="center",va="bottom",fontsize=12,color=TXT)
NOTA="Barra: mediana de 5 modelos. Línea: rango entre modelos."
def temp(d,nm):
    h=E[d]["historico"]["tmedia_anual"]["med"]
    f=fig(f"{nm}: temperatura",f"Cuánto sube respecto de 1995-2014 (media anual\nhistórica {num(h)} °C).\n{NOTA}")
    a1=f.add_axes([0.1,0.50,0.86,0.29]); a2=f.add_axes([0.1,0.15,0.86,0.25])
    bars(a1,[h for h,_ in HZ],lambda s,g:ch(d,f"{s}_{g}","tmedia_anual")," °")
    a1.set_xticklabels([l for _,l in HZ]); a1.set_title("Temperatura media anual (°C)",loc="left",fontsize=16,pad=12); headroom(a1)
    S=[("djf","Verano"),("mam","Otoño"),("jja","Invierno"),("son","Primavera")]
    bars(a2,[s for s,_ in S],lambda s,g:ch(d,f"{s}_medio",f"tmedia_{g}")," °")
    a2.set_xticklabels([l for _,l in S]); a2.set_title("Por estación, 2041-2060 (°C)",loc="left",fontsize=16,pad=12); headroom(a2)
    legend(f); return f
def lluvia(d,nm):
    h=E[d]["historico"]["lluvia_anual"]["med"]
    f=fig(f"{nm}: lluvias",f"Cambio respecto de 1995-2014 (histórico {num(h,0)} mm\npor año).\n{NOTA}")
    a1=f.add_axes([0.1,0.50,0.86,0.29]); a2=f.add_axes([0.1,0.15,0.86,0.25])
    bars(a1,[h for h,_ in HZ],lambda s,g:ch(d,f"{s}_{g}","lluvia_anual",True)," %",0)
    a1.set_xticklabels([l for _,l in HZ]); a1.set_title("Lluvia anual (%)",loc="left",fontsize=16,pad=12); headroom(a1)
    S=[("djf","Verano"),("mam","Otoño"),("jja","Invierno"),("son","Primavera")]
    bars(a2,[s for s,_ in S],lambda s,g:ch(d,f"{s}_medio",f"lluvia_{g}",True)," %",0)
    a2.set_xticklabels([f"{l}\n{num(E[d]['historico']['lluvia_'+s]['med'],0)} mm" for s,l in S]); a2.set_title("Por estación, 2041-2060 (%)",loc="left",fontsize=16,pad=12); headroom(a2)
    legend(f); return f
def fecha(doy): return (dt.date(2001,1,1)+dt.timedelta(int(round(doy))-1)).strftime("%d/%m")
def heladas(d,nm):
    f=fig(f"{nm}: heladas","Temporada de heladas (mín. < 0 °C en abrigo): de la primera\na la última helada del año, fechas medias. Mediana de 5 modelos.")
    ax=f.add_axes([0.27,0.47,0.69,0.37]); rows=[("historico","1995-2014",C["hist"])]+[(f"{s}_{h}",f"{'4.5' if s=='ssp245' else '8.5'}  {l}",C[s]) for s in SCN for h,l in HZ]
    for k,(p,lab,col) in enumerate(rows):
        y=len(rows)-1-k-(0.4 if k>=4 else 0)-(0.2 if k>=1 else 0)
        a,b=E[d][p]["helada_primera_doy"]["med"],E[d][p]["helada_ultima_doy"]["med"]
        ax.barh(y,b-a,left=a,height=0.6,color=col,zorder=2)
        ax.text(a-3,y,fecha(a),ha="right",va="center",fontsize=12); ax.text(b+3,y,fecha(b),ha="left",va="center",fontsize=12)
        ax.text(-0.02,y,lab,transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=13)
    ticks=[121,152,182,213,244,274]; ax.set_xticks(ticks); ax.set_xticklabels(["1/5","1/6","1/7","1/8","1/9","1/10"])
    ax.set_xlim(105,290); ax.set_yticks([]); style(ax,False); ax.xaxis.grid(True,color=GRID); ax.yaxis.grid(False)
    a2=f.add_axes([0.1,0.13,0.86,0.23])
    bars(a2,[h for h,_ in HZ],lambda s,g:ch(d,f"{s}_{g}","periodo_libre_heladas")," d",0)
    a2.set_xticklabels([l for _,l in HZ]); headroom(a2)
    a2.set_title(f"Cambio del período libre de heladas (días)\nhistórico {num(E[d]['historico']['periodo_libre_heladas']['med'],0)} días",loc="left",fontsize=15,pad=10)
    legend(f); return f
def calor(d,nm):
    f=fig(f"{nm}: olas de calor","3 o más días seguidos con máxima y mínima sobre el\npercentil 90 de 1995-2014, entre octubre y marzo.\nBarra: mediana de 5 modelos. Línea: rango entre modelos.")
    for k,(i,t,dd) in enumerate([("olas_calor_dias","Días en ola de calor por temporada",0),("olas_calor_n","Olas de calor por temporada",1)]):
        ax=f.add_axes([0.1,0.50-k*0.35,0.86,0.25])
        hv=[V[d][m]["historico"][i] for m in M]; hm=float(np.median(hv))
        ax.bar(-0.9,hm,0.5,color=C["hist"],zorder=2); ax._labs=[(-0.9,hm,num(hm,dd))]
        x=np.arange(3); w=0.36
        for j,s in enumerate(SCN):
            for xi,(h,_) in zip(x+(j-0.5)*(w+0.03),HZ):
                v=[V[d][m][f"{s}_{h}"][i] for m in M]; md,lo,hi=float(np.median(v)),pctl(v,10),pctl(v,90)
                ax.bar(xi,md,w,color=C[s],zorder=2); ax.plot([xi,xi],[lo,hi],color="#333333",lw=1.6,zorder=3)
                ax._labs=getattr(ax,"_labs",[])+[(xi,hi,num(md,dd))]
        ax.set_xticks([-0.9]+list(x)); ax.set_xticklabels(["1995-\n2014"]+[l for _,l in HZ]); style(ax); headroom(ax)
        ax.set_title(t,loc="left",fontsize=16,pad=12)
    legend(f); return f
def valbars(ax,VV,d,i,dd=0):
    hv=[VV[d][m]["historico"][i] for m in M]; hm=float(np.median(hv))
    ax.bar(-0.9,hm,0.5,color=C["hist"],zorder=2); ax._labs=[(-0.9,hm,num(hm,dd))]
    x=np.arange(3); w=0.36
    for j,s in enumerate(SCN):
        for xi,(h,_) in zip(x+(j-0.5)*(w+0.03),HZ):
            v=[VV[d][m][f"{s}_{h}"][i] for m in M]; md,lo,hi=float(np.median(v)),pctl(v,10),pctl(v,90)
            ax.bar(xi,md,w,color=C[s],zorder=2); ax.plot([xi,xi],[lo,hi],color="#333333",lw=1.6,zorder=3)
            ax._labs.append((xi,hi,num(md,dd)))
    ax.set_xticks([-0.9]+list(x)); ax.set_xticklabels(["1995-\n2014"]+[l for _,l in HZ]); style(ax); headroom(ax)
def frio(d,nm):
    f=fig(f"{nm}: frío y grados-día","Horas de frío (< 7,2 °C, mayo-agosto) para frutales y\ngrados-día base 10 °C (sep-abr) para cultivos y plagas.\nBarra: mediana de 5 modelos. Línea: rango entre modelos.")
    for k,(i,t) in enumerate([("horas_frio","Horas de frío por invierno"),("gd10_sep_abr","Grados-día base 10 °C, septiembre-abril")]):
        ax=f.add_axes([0.1,0.50-k*0.35,0.86,0.25]); valbars(ax,VF,d,i); ax.set_title(t,loc="left",fontsize=16,pad=12)
    legend(f); return f
CL=["muy baja","baja","media","alta","muy alta"]; CC=["#fde4c8","#f9b98a","#f47230","#c9471b","#8a2a10"]
def amenazas(d,nm):
    J=json.load(open(f"{AM}/amenazas_{d}.json"))
    f=fig(f"{nm}: amenazas","Nivel de cada amenaza (5 clases, comparadas entre\nlos 26 departamentos y todos los períodos).")
    ax=f.add_axes([0.33,0.14,0.64,0.66]); P=["historico"]+[f"{s}_{h}" for s in SCN for h,_ in HZ]
    T=list(J["amenazas"].items())
    for r,(t,a) in enumerate(T):
        y=len(T)-1-r
        ax.text(-0.04,y,a["nombre"].replace(" y déficit hídrico","").replace(" en floración",""),transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=12,wrap=True)
        for c,p in enumerate(P):
            k=CL.index(a[p]); xc=c+(0.3 if c>=1 else 0)+(0.3 if c>=4 else 0)
            ax.add_patch(FancyBboxPatch((xc-0.45,y-0.42),0.9,0.84,boxstyle="round,pad=0,rounding_size=0.08",color=CC[k],lw=0))
            ax.text(xc,y,str(k+1),ha="center",va="center",fontsize=14,weight="bold",color=TXT if k<2 else "white")
    xs=[0,1.3,2.3,3.3,4.6,5.6,6.6]; ax.set_xticks(xs); ax.set_xticklabels(["Hist."]+["corto","medio","largo"]*2,rotation=0,fontsize=11)
    ax.text(2.3,len(T)-0.2,"SSP2-4.5",ha="center",fontsize=13,color=C["ssp245"],weight="bold"); ax.text(5.6,len(T)-0.2,"SSP5-8.5",ha="center",fontsize=13,color=C["ssp585"],weight="bold")
    ax.set_xlim(-0.5,7.1); ax.set_ylim(-0.6,len(T)+0.2); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
    for k in range(5):
        x=0.06+k*0.185; f.patches.append(FancyBboxPatch((x,0.04),0.035,0.025,boxstyle="round,pad=0,rounding_size=0.004",transform=f.transFigure,color=CC[k],figure=f))
        f.text(x+0.045,0.0525,f"{k+1} {CL[k]}",fontsize=11,va="center")
    f.text(0.06,0.095,"corto 2021-40 · medio 2041-60 · largo 2081-2100",fontsize=11,color=TX2)
    return f
if __name__=="__main__":
    TEMAS=[("temperatura",temp),("lluvia",lluvia),("heladas",heladas),("olas_calor",calor),("amenazas",amenazas),("frio_gdd",frio)]
    sel=os.environ.get("TEMAS"); TEMAS=[t for t in TEMAS if not sel or t[0] in sel.split(",")]
    ds=sys.argv[2:] or sorted(E)
    for d in ds:
        nm=json.load(open(f"{AM}/amenazas_{d}.json"))["departamento"]
        for k,fn in TEMAS:
            f=fn(d,nm); f.savefig(f"{OUT}/{d}_{k}.png",dpi=150,facecolor="white"); plt.close(f)
    print("ok",len(ds))
