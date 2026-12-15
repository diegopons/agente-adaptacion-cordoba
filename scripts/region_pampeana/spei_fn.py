# Funciones de SPEI copiadas de spei.py (Córdoba): acumulación, ajuste logística generalizada por L-momentos y SPEI
import numpy as np
from scipy.stats import norm
def acum(D,k):
    c=np.cumsum(D,0); r=np.full_like(D,np.nan); r[k-1:]=c[k-1:]-np.concatenate([np.zeros((1,)+D.shape[1:]),c[:-k]])[:len(D)-k+1]; return r
def fit_ll(x):  # x (n, ...) -> parámetros de la logística generalizada por L-momentos (como lmomco::parglo en el paquete SPEI)
    x=np.sort(x,0); n=x.shape[0]; i=np.arange(1,n+1).reshape((-1,)+(1,)*(x.ndim-1))
    b0=x.mean(0); b1=(x*(i-1)/(n-1)).mean(0); b2=(x*(i-1)*(i-2)/((n-1)*(n-2))).mean(0)
    l1,l2,l3=b0,2*b1-b0,6*b2-6*b1+b0; k=-l3/l2
    k=np.where(np.abs(k)<1e-6,1e-6,k)
    a=l2*np.sin(k*np.pi)/(k*np.pi); xi=l1-a*(1/k-np.pi/np.sin(k*np.pi))
    return xi,a,k
def spei(x,p):
    xi,a,k=p; arg=1-k*(x-xi)/a
    y=-np.log(np.clip(arg,1e-12,None))/k
    F=1/(1+np.exp(-y))
    F=np.where(arg<=0,np.where(k>0,1.0,0.0),F)
    return norm.ppf(np.clip(F,1e-6,1-1e-6))
