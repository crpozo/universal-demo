"""Sonido de la ruta experiencia: tambor de entrada, efectos y dos capas de música.
Todo se sintetiza aquí. Las capas duran 36 s, a 60 pulsos por minuto y en sol menor, para sumarse a ambiente.mp3.
Uso: pip install numpy scipy && python sonido_experiencia.py   (requiere ffmpeg)"""
import numpy as np,json,os,subprocess,sys,tempfile
from scipy import signal as sg
from scipy.io import wavfile
R=48000;rng=np.random.default_rng(5);pi2=2*np.pi
AQUI=os.path.dirname(os.path.abspath(__file__));SAL=sys.argv[1] if len(sys.argv)>1 else AQUI+'/../src/showroom/experiencia/audio'
os.makedirs(SAL,exist_ok=True)
T=lambda s:np.arange(int(s*R))/R
nota=lambda m:440*2**((m-69)/12)
def filtro(x,tipo,f,o=2): return sg.sosfilt(sg.butter(o,f,tipo,fs=R,output='sos'),x,axis=0)
def barrido(f0,f1,s,k): t=T(s);return np.sin(pi2*np.cumsum(f1+(f0-f1)*np.exp(-t*k))/R)
def env(s,a,d): t=T(s);return np.minimum(1,t/max(a,1e-4))*np.exp(-np.maximum(0,t-a)/d)
ruido=lambda s:rng.normal(size=int(s*R))
def pon(b,x,t,g=1,pan=0):
    if x.ndim==1: x=np.stack([x*np.sqrt(.5*(1-pan)),x*np.sqrt(.5*(1+pan))],1)*1.414
    i=int(t*R);n=min(len(x),len(b)-i)
    if n>0:b[i:i+n]+=g*x[:n]
def sala(x,s,mezcla,grave=6000):
    if x.ndim==1:x=np.stack([x,x],1)
    n=int(s*R);t=np.arange(n)/R;h=rng.normal(size=(n,2))*np.exp(-6.2*t/s)[:,None]*np.minimum(1,t/.012)[:,None];h=filtro(filtro(h,'low',grave),'high',90);h/=np.sqrt((h**2).sum(0))
    y=np.concatenate([x,np.zeros((n,2))]);return y*(1-mezcla*.4)+mezcla*np.stack([sg.fftconvolve(y[:,k],h[:,k])[:len(y)] for k in(0,1)],1)
def tambor(f=58,s=1.6,duro=1.,cuerpo=.42):
    x=barrido(f*2.6,f,s,26)*env(s,.002,cuerpo)+.38*barrido(f*4,f*1.59,s,30)*env(s,.001,cuerpo*.42)+.20*barrido(f*5,f*2.14,s,30)*env(s,.001,cuerpo*.28)
    x+=duro*(.42*filtro(ruido(s),'band',[180,1300])*env(s,.001,.045)+.20*filtro(ruido(s),'band',[1500,6000])*env(s,.0005,.010));return np.tanh(1.5*x)
def metal(s,f,k=22,d=1.2):
    x=0
    for q in f*(1+np.sort(rng.uniform(0,7,k))): x=x+np.sin(pi2*q*T(s)+rng.uniform(0,6))*env(s,.003,d*rng.uniform(.3,1)*(f/q)**.5)/k
    return x
def campana(m,s=2.2,b=1.): f=nota(m);t=T(s);return np.sin(pi2*f*t+1.6*b*np.sin(pi2*f*3.5*t)*env(s,.001,.12))*env(s,.002,s*.26)+.25*np.sin(pi2*f*2*t)*env(s,.002,s*.14)
def viento(s,f0,f1,q=.9,pico=.5):
    t=np.linspace(0,1,int(s*R));f=f0*(f1/f0)**t;x=ruido(s);y=np.zeros_like(x);z=[0.,0.];b=1024
    zi=None
    for i in range(0,len(x),b):
        sos=sg.butter(2,[f[i]*(1-.45*q),min(f[i]*(1+.8*q),R*.45)],'band',fs=R,output='sos');zi=np.zeros((sos.shape[0],2)) if zi is None else zi;y[i:i+b],zi=sg.sosfilt(sos,x[i:i+b],zi=zi)
    e=np.where(t<pico,(t/pico)**2,((1-t)/(1-pico))**1.6);return y*e*2
def boing(s=1.1,f=170,q=9.,d=.34,hondo=.6):
    t=T(s);v=f*(1+hondo*np.exp(-t/d)*np.sin(pi2*q*t*(1+.5*t)))+f*.9*np.exp(-t/.05);p=pi2*np.cumsum(v)/R
    return (np.sin(p)+.45*np.sin(2*p+.3)+.28*np.sin(3.01*p))*env(s,.002,d)
def voz(s,f,form,ap):
    """Voz de robot: pulsos filtrados por formantes."""
    t=T(s);p=np.cumsum(np.interp(t/s,np.linspace(0,1,len(f)),f))/R;x=2*(p%1)-1;x=np.sign(x)*.4+x*.6;y=0
    for i in range(3):
        c=np.interp(t/s,np.linspace(0,1,len(form)),[q[i] for q in form]);yy=np.zeros_like(x);zi=np.zeros((1,2))
        for k in range(0,len(x),512): sos=sg.butter(1,[c[k]*.88,c[k]*1.14],'band',fs=R,output='sos');yy[k:k+512],zi=sg.sosfilt(sos,x[k:k+512],zi=zi)
        y=y+yy*(1,.75,.4)[i]
    return y*np.interp(t/s,np.linspace(0,1,len(ap)),ap)*2.2
def normal(x,pico=.9): return x*pico/max(1e-6,abs(x).max())
def corta(x,s,f=.25): x=x[:int(s*R)].copy();n=int(f*R);x[-n:]*=np.linspace(1,0,n)[:,None]**1.5;return x
E={}
# ---------- entrada: golpe de tambor grande, segundo golpe en el pulso y un brillo que se abre ----------
b=np.zeros((int(7*R),2))
for k,(m,p) in enumerate(((50,0),(66,-.35),(74,.35))): pon(b,tambor(m,2.6,1.,.62),0.004*k,(1.,.40,.30)[k],p)
pon(b,barrido(58,33,3.2,1.5)*env(3.2,.01,.95),0,.75);pon(b,filtro(metal(5,410,40,2.4),'high',500),.0,.55);pon(b,filtro(ruido(3),'high',3500)*env(3,.01,.55),0,.055)
for t,g,m in ((1.,.46,52),(1.25,.15,74),(1.5,.20,66),(2.,.30,50)): pon(b,tambor(m,1.4,.7,.36),t,g,.2*np.sin(9*t))
t=T(6);co=sum(np.sin(pi2*nota(m)*t*(1+.0016*d)+d)*g for m,g in((43,.5),(50,.5),(55,.4),(62,.32),(67,.22),(74,.12)) for d in(-1,1));pon(b,co*np.sin(np.pi*np.minimum(1,t/6))**1.6,.2,.055)
E['entrada']=corta(sala(b,3.4,.55),7,2.2)
# ---------- gags ----------
b=np.zeros((int(2.6*R),2));pon(b,filtro(ruido(.05),'band',[500,3000])*env(.05,.001,.012),0,.7);pon(b,barrido(240,900,.12,-9)*env(.12,.001,.05),0,.5);pon(b,boing(1.5,150,8.5,.46),.05,.62);pon(b,metal(.8,900,14,.3),.05,.5);E['resorte']=corta(sala(b,.7,.16),2.1)
b=np.zeros((int(1.4*R),2));pon(b,tambor(150,.5,.9,.08),0,.7);pon(b,metal(1.1,620,16,.42),0,1.1);pon(b,boing(.6,320,14,.12,.3),.05,.22);E['encaja']=corta(sala(b,.6,.18),1.3)
b=np.zeros((int(3*R),2));pon(b,voz(.62,[150,170,235,330],[(620,1100,2500),(760,1250,2600)],[0,.5,.8,1,.9]),0,.62);pon(b,filtro(ruido(.5),'high',1800)*np.linspace(0,1,int(.5*R))**2,.12,.05)
pon(b,voz(.34,[420,300,190,120],[(850,1500,2700),(330,2300,3100)],[1,.9,.5,0]),.92,.95);pon(b,filtro(ruido(.7),'band',[1200,7500])*env(.7,.004,.13),.90,.75);pon(b,tambor(70,.6,.4,.12),.92,.5);pon(b,voz(.22,[210,190],[(480,900,2300)],[0,.6,0]),1.95,.35);E['estornudo']=corta(sala(b,.8,.16),2.6)
b=np.zeros((int(3.2*R),2));t=T(2.7);p=pi2*np.cumsum(520+190*np.sin(pi2*2.3*t)*np.exp(-t/2.6)-70*t)/R;pon(b,(np.sin(p)+.3*np.sin(2*p))*np.minimum(1,t/.05)*np.exp(-t/1.5),0,.26)
for k in range(9): pon(b,campana(86+int(rng.integers(0,9)),.5,.5),.15+k*.27,.13,np.sin(k*2.1)*.8)
E['mareo']=corta(sala(b,.9,.22),3,.6)
b=np.zeros((int(1*R),2))
for k,m in enumerate((79,83,86)): pon(b,campana(m,.6,.6),k*.075,.4,(k-1)*.3)
E['feliz']=corta(sala(b,.7,.2),1.2)
# ---------- escena ----------
b=np.zeros((int(.5*R),2));pon(b,tambor(92,.35,1,.05),0,.8);pon(b,metal(.3,1300,9,.08),0,.35);E['paso']=corta(sala(b,.35,.12),.45,.15)
b=np.zeros((int(1.4*R),2));pon(b,viento(1.3,240,1700,.9,.62),0,.9);E['salto']=corta(sala(b,.8,.2),1.7,.4)
b=np.zeros((int(5*R),2));pon(b,tambor(40,3,1.2,.8),0,1.1);pon(b,barrido(90,27,3.5,3)*env(3.5,.004,.95),0,1.);pon(b,filtro(ruido(2.5),'low',900)*env(2.5,.003,.45),0,.9);pon(b,filtro(metal(4,190,40,2.),'high',150),0,.6)
for k in range(46): t0=.05+rng.exponential(.55);pon(b,filtro(ruido(.09),'band',[rng.uniform(300,1200),rng.uniform(1600,5200)])*env(.09,.001,rng.uniform(.008,.03)),t0,.55*np.exp(-t0*.8)*rng.uniform(.3,1),rng.uniform(-.9,.9))
E['golpe']=corta(sala(np.tanh(b*1.1),2.8,.42,4200),5.2,1.8)
b=np.zeros((int(4.6*R),2));pon(b,viento(2.2,160,2600,.8,.86),0,.40)
for k,m in enumerate((55,58,62,65,67,70,74,77,79,82,86,91)): pon(b,campana(m,2.,.9),.10+.115*k**1.05,.20+.012*k,np.sin(k*1.7)*.6)
t=T(3.6);pon(b,sum(np.sin(pi2*nota(m)*t+k) for k,m in enumerate((55,62,67,70,74)))*np.minimum(1,t/1.5)*np.exp(-np.maximum(0,t-1.6)/.7),.4,.07);E['despertar']=corta(sala(b,2.4,.42),5,1.6)
b=np.zeros((int(5*R),2));t=T(4.8);e=np.sin(np.pi*np.minimum(1,t/4.8))**1.5
for d in(-1,1): pon(b,sum(np.sin(pi2*nota(m)*t*(1+d*.002)+2*np.sin(pi2*.31*t+d)) for m in(31,43,50,55,62))*e,0,.12,d*.6)
pon(b,viento(4,700,180,.8,.35),0,.42);pon(b,tambor(44,2.4,.6,.7),.55,.7);E['portal']=corta(sala(b,2.6,.4),5.6,1.8)
b=np.zeros((int(1.2*R),2));pon(b,viento(.95,200,1500,.8,.8),0,.5);pon(b,barrido(70,210,.9,-1.2)*np.sin(np.pi*T(.9)/.9),0,.35);E['pulsa']=corta(sala(b,.8,.2),1.5,.5)
b=np.zeros((int(1.6*R),2));pon(b,viento(1.2,1500,170,.8,.12),0,.55);pon(b,tambor(56,1,.5,.25),0,.55);E['suelta']=corta(sala(b,1.,.25),1.9,.7)
b=np.zeros((int(.4*R),2));pon(b,campana(79,.35,.5),0,.4);pon(b,campana(86,.3,.4),.03,.2);E['roce']=corta(sala(b,.4,.2),.6,.2)
# ---------- pista única con los efectos ----------
pico={'entrada':.95,'golpe':.95,'paso':.5,'roce':.4,'feliz':.55,'mareo':.6,'pulsa':.6,'suelta':.7}
pista=[];mapa={};pos=0
for n,x in E.items():
    x=normal(filtro(x,'high',24),pico.get(n,.8));mapa[n]=[round(pos/R,4),round(len(x)/R,4)];h=np.zeros((int(.12*R),2));pista+=[x,h];pos+=len(x)+len(h)
def mp3(x,n,k):
    with tempfile.NamedTemporaryFile(suffix='.wav') as f: wavfile.write(f.name,R,(np.clip(x,-1,1)*32767).astype('i2'));subprocess.run(['ffmpeg','-v','error','-y','-i',f.name,'-codec:a','libmp3lame','-b:a',k,f'{SAL}/{n}.mp3'],check=True)
mp3(np.concatenate(pista),'efectos','128k');open(SAL+'/efectos.json','w').write(json.dumps(mapa,separators=(',',':')))
# ---------- capas de música ----------
D=36.;ACORDES=[(43,(55,58,62,65)),(46,(58,62,65,70)),(48,(55,60,63,67)),(46,(58,62,65,69)),(48,(55,60,63,67)),(46,(58,62,65,70)),(48,(55,60,63,67)),(46,(58,62,65,69)),(43,(55,58,62,67))]
def bucle(f,cola=4.):
    b=np.zeros((int((D+cola)*R),2));f(b);n=int(D*R);b[:len(b)-n]+=b[n:];return b[:n]
def bajo(m,s): f=nota(m);t=T(s);p=pi2*f*t;x=sum(np.sin(k*p)/k*np.exp(-t*(1.5+k*1.6)) for k in range(1,9));return x*np.minimum(1,t/.004)*np.minimum(1,(s-t)/.03)
def carrera(b):
    P=[.95,.12,.30,.16,.62,.12,.42,.22,.80,.12,.30,.36,.62,.18,.48,.40]           # semicorcheas a 120
    for c in range(9):
        r,ac=ACORDES[c]
        for v in range(2):
            for k,g in enumerate(P):
                t=c*4+v*2+k*.125;fu=(62 if k%8==0 else 84 if k%4==0 else 104+14*(k%3))
                pon(b,tambor(fu,.5,.8,.10 if k%4 else .19),t,g*.34*rng.uniform(.86,1.08),.45*np.sin(k*1.3))
            for k in range(8): pon(b,filtro(bajo(r-12*(k%4!=3) ,.24),'low',900),c*4+v*2+k*.25,.21 if k%4 else .30)
            for k in range(16): pon(b,filtro(ruido(.05),'high',7000)*env(.05,.001,.014),c*4+v*2+k*.125,.022 if k%4==2 else .012,.4*np.cos(k))
        for k in range(16): pon(b,filtro(campana(ac[(k*3)%4]+12*(k%8>4),.34,.8),'high',200),c*4+k*.25,.055*(1 if k%2==0 else .6),.7*np.sin(k*.9+c))
    for t in(0,16,32): pon(b,tambor(46,2,1,.6),t,.55)
def despierta(b):
    for c in range(9):
        r,ac=ACORDES[c];t=T(4.6);e=np.minimum(1,t/.7)*np.minimum(1,(4.6-t)/.8)
        for q,m in enumerate((*ac,ac[1]+12)):
            for d in(-1,1): pon(b,(np.sin(pi2*nota(m)*t*(1+d*.0022)+q)+.28*np.sin(pi2*2*nota(m)*t*(1-d*.0015)))*e,c*4,.040,d*.7)
        for k in range(16): m=(ac*2)[(0,2,1,3,4,2,5,3)[k%8]]+12*(k%8>3)+12;pon(b,campana(m,1.6,.55),c*4+k*.25,.062*(1. if k%4==0 else .62),.75*np.sin(k*.8+c*1.1))
        for k in range(4): pon(b,tambor(56,.8,.35,.22),c*4+k,.30 if k%2==0 else .16)
        for k in range(8): pon(b,filtro(ruido(.06),'high',6500)*env(.06,.002,.02),c*4+k*.5+.25,.020,.5*(-1)**k)
        for k in range(4): pon(b,filtro(bajo(r-12,.9),'low',500),c*4+k,.17)
def acaba(f,s,m,obj):
    b=bucle(f);n=len(b);x=np.concatenate([b,b]);x=sala(x,s,m)[n:2*n];x=filtro(np.concatenate([x,x]),'high',30)[n:];x*=obj/np.sqrt((x**2).mean());return np.tanh(x*1.05)/1.05
mp3(acaba(carrera,1.4,.22,.115),'carrera','144k');mp3(acaba(despierta,3.2,.45,.095),'despertar','144k')
print(json.dumps(mapa),round(pos/R,1),'s')
