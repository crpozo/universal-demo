"""Texturas de roca (repetible) y de humo para la ruta experiencia. Uso: pip install numpy scipy pillow && python texturas_experiencia.py
roca.webp: R,G = normal en x,y; B = altura.  humo.webp: cuatro bocanadas; R = densidad, G = luz desde abajo, B = luz desde arriba."""
import numpy as np,os,sys
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates
from PIL import Image
SAL=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.abspath(__file__))+'/../src/showroom/experiencia/texturas'
os.makedirs(SAL,exist_ok=True);g=np.random.default_rng(11);N=1024
def nube(n,b,lo=1,s=None):
    f=np.fft.fftfreq(n)*n;k=np.hypot(*np.meshgrid(f,f));a=np.where(k<lo,0,1/np.maximum(k,1)**(b/2+.5));x=np.fft.ifft2(np.fft.fft2(g.normal(size=(n,n)))*a).real;return x/x.std()
Y,X=np.mgrid[0:N,0:N]/N
def facetas(c,am,dist):
    p=g.random((c,2));gr=g.normal(size=(c,2));lv=g.normal(size=c);d=.012*dist
    q=np.stack([(X+d*nube(N,2.4))%1,(Y+d*nube(N,2.4))%1],-1).reshape(-1,2);t=cKDTree(p,boxsize=1);D,I=t.query(q,k=2)
    v=(q-p[I[:,0]]+.5)%1-.5;h=(v*gr[I[:,0]]).sum(1)*np.sqrt(c)*.6+lv[I[:,0]]*.35;return (h*am).reshape(N,N),(D[:,1]-D[:,0]).reshape(N,N)*np.sqrt(c)
a,fa=facetas(22,1,1.2);b,fb=facetas(120,.42,1.);c,_=facetas(700,.15,.8)
h=a+b+c+.42*nube(N,2.6,2)+.10*nube(N,1.5,20)-.75*np.exp(-(fa/.045)**2)-.35*np.exp(-(fb/.05)**2)
h=gaussian_filter(h,.7,mode='wrap');h=(h-h.mean())/h.std();s=5.5
nx=(np.roll(h,1,1)-np.roll(h,-1,1))*s;ny=(np.roll(h,-1,0)-np.roll(h,1,0))*s;l=np.sqrt(nx*nx+ny*ny+1)
cav=h-gaussian_filter(h,14,mode='wrap');B=np.clip(.5+.13*h+.20*cav,0,1)
Image.fromarray((np.stack([nx/l*.5+.5,ny/l*.5+.5,B],-1)*255).clip(0,255).astype('u1')).save(SAL+'/roca.webp',quality=84,method=6)
M=256;at=np.zeros((2*M,2*M,3));yy,xx=np.mgrid[-1:1:M*1j,-1:1:M*1j]
for i in range(4):
    n1,n2,n3=nube(M,2.6),nube(M,2.6),nube(M,2.1)
    r=np.hypot(xx+.16*n1,yy+.16*n2);d=np.clip(1.05-r,0,1)**1.25*np.clip(.86+.24*n3,0,1.6);d=d*np.clip((1-np.hypot(xx,yy))*4,0,1);d=np.clip(d,0,1)
    bajo=np.cumsum(d[::-1],0)[::-1]/M;alto=np.cumsum(d,0)/M
    at[(i//2)*M:(i//2+1)*M,(i%2)*M:(i%2+1)*M]=np.stack([d,np.exp(-bajo*5.5),np.exp(-alto*5.5)],-1)
Image.fromarray((at*255).astype('u1')).save(SAL+'/humo.webp',quality=86,method=6)
print({f:os.path.getsize(SAL+'/'+f) for f in os.listdir(SAL)})
