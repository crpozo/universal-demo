# Genera los efectos de sonido (efectos.mp3 y efectos.json). Si cambian, copia efectos.json en la constante FX de src/index.html.
# Necesita ffmpeg, pip install numpy scipy pedalboard tinysoundfont, y el banco GeneralUser GS (npm pack generaluser).
# Uso: SF2=ruta/GeneralUser.sf2 python3 efectos.py
import os;SF=os.environ['SF2']
import sys,types,numpy as np,subprocess,json
sys.modules.setdefault('pyaudio',types.ModuleType('pyaudio'))
import tinysoundfont as tsf
from scipy.signal import butter,sosfilt
from pedalboard import Pedalboard,Reverb
SR=44100;rg=np.random.default_rng(7)
nz=lambda d:rg.normal(0,1,int(d*SR));tt=lambda d:np.arange(int(d*SR))/SR
bp=lambda x,a,b,o=2:sosfilt(butter(o,[a/(SR/2),b/(SR/2)],'band',output='sos'),x)
lp=lambda x,a,o=2:sosfilt(butter(o,a/(SR/2),output='sos'),x)
def rv(x,wet=.25,room=.5):return Pedalboard([Reverb(room_size=room,wet_level=wet,dry_level=.8)])(np.asarray(x,np.float32),SR)
def nm(x,p):return x/(abs(x).max()+1e-9)*p
def sf(notes,d,prog,bank=0):
    s=tsf.Synth(samplerate=SR,gain=-6);i=s.sfload(SF);s.program_select(0,i,bank,prog);out=[];c=0
    for t,n,v in sorted(notes):
        k=int(t*SR)
        if k>c:out.append(np.frombuffer(bytes(s.generate(k-c)),np.float32).reshape(-1,2).mean(1).copy());c=k
        s.noteon(0,n,v)
    out.append(np.frombuffer(bytes(s.generate(int(d*SR)-c)),np.float32).reshape(-1,2).mean(1).copy());return np.concatenate(out)
def sweep(d,f0,f1,pk):
    x=nz(d);n=len(x);o=np.zeros(n);B=2048;w=np.hanning(B)
    for i in range(0,n-B,B//2):
        u=i/n;f=f0*(f1/f0)**(u if u<pk else pk+(1-u)*.4);S=np.fft.rfft(x[i:i+B]*w);q=np.fft.rfftfreq(B,1/SR);S*=np.exp(-(np.log((q+1)/f)/.55)**2);o[i:i+B]+=np.fft.irfft(S)*w
    e=np.where(np.arange(n)/n<pk,(np.arange(n)/n/pk)**2,((1-np.arange(n)/n)/(1-pk))**1.6);return o*e
def key(s):
    x=tt(.07);a=bp(nz(.07),1800+s*250,6500)*np.exp(-x/.004)+.5*bp(nz(.07),250,900)*np.exp(-x/.011);k=int(.035*SR);b=np.zeros_like(a);b[k:]=.35*(bp(nz(.07),2500,7000)*np.exp(-x/.003))[:-k];return nm(a+b,.5*(.8+.1*s))
def click():
    x=tt(.09);a=bp(nz(.09),2200,7500)*np.exp(-x/.0025);k=int(.052*SR);a[k:]+=.6*(bp(nz(.09),3000,8000)*np.exp(-x/.002))[:-k];return nm(a,.55)
def boom():
    x=tt(2.2);return nm(rv(np.sin(2*np.pi*(38*x+22*.16*(1-np.exp(-x/.16))))*np.exp(-x/.5)+.12*lp(nz(2.2),300)*np.exp(-x/.12),.3,.7),.85)
def paper(d,n):
    o=np.zeros(int(d*SR))
    for _ in range(n):
        L=rg.uniform(.04,.16);x=tt(L);g=bp(nz(L),1200*rg.uniform(.7,1.4),7500)*np.sin(np.pi*x/L)**2*(1+.8*np.sin(2*np.pi*rg.uniform(30,80)*x));i=int(rg.beta(1.6,2)*(len(o)-len(g)));o[i:i+len(g)]+=g*rg.uniform(.3,1)
    return nm(rv(o,.12,.3),.5)
def ring():
    x=tt(1.5);am=(np.sin(2*np.pi*22*x)>-.2)*1.;y=(np.sin(2*np.pi*1180*x)+.7*np.sin(2*np.pi*1420*x)+.3*np.sin(2*np.pi*2360*x))*lp(am,120)*np.clip(x/.01,0,1)*np.where(x<.95,1,np.exp(-(x-.95)/.12));return nm(rv(y,.2,.4),.4)
def build():
    d=3.2;x=tt(d);r=lp(nz(d),170)*2.2+.25*np.sin(2*np.pi*55*x);y=r*np.sin(np.pi*x/d)**.8
    for t in(.35,.8,1.2,1.7,2.1,2.6):
        L=.25;z=tt(L);h=(np.sin(2*np.pi*(95+rg.uniform(-15,15))*z)*np.exp(-z/.06)+.5*bp(nz(L),500,1800)*np.exp(-z/.018));i=int(t*SR);y[i:i+len(h)]+=h*1.1
    return nm(rv(y,.25,.55),.6)
def scan():
    x=tt(.9);y=np.sin(2*np.pi*(700*x+700*x*x))*np.sin(np.pi*x/.9)**2*.3;k=int(.62*SR);z=tt(.28);y[k:k+len(z)]+=np.sin(2*np.pi*1760*z)*np.exp(-z/.07)*.6;return nm(rv(y,.2,.4),.32)
def insight():
    a=sf([(i*.085,n,70+i*3) for i,n in enumerate([74,78,81,86,90,93,98])]+[(.75,86,90),(.75,90,86)],3.6,8);b=sf([(.55,n,80) for n in(62,69,74,78)],3.6,52);c=sf([(i*.04,62+[0,2,4,7,9][i%5]+12*(i//5),52) for i in range(15)],3.6,46);e=np.clip((3.6-tt(3.6))/1.2,0,1);return nm(rv((nm(a,.6)+nm(b,.3)*np.clip(tt(3.6)/1,0,1)+nm(c,.35))*e,.4,.8),.7)
def murmur(d):
    o=np.zeros(int(d*SR));x=tt(d)
    for v in range(7):
        f=rg.choice([105,120,135,190,215]);p=2*np.pi*np.cumsum(f*(1+.05*np.sin(2*np.pi*rg.uniform(.3,.7)*x+v)))/SR;src=sum(np.sin(h*p)/h for h in range(1,14));syl=np.clip(np.sin(2*np.pi*rg.uniform(2.6,4.2)*x+v)+.6*np.sin(2*np.pi*rg.uniform(.23,.5)*x+v*2),0,1);y=.6*bp(src,350+60*v,700+60*v)*syl+.4*bp(src,1000,1700+80*v)*np.roll(syl,2000);o+=y*rg.uniform(.5,1)
    return lp(o,1500)
def amb(d,kn,mur,ph):
    o=nm(murmur(d),mur)+nm(lp(nz(d),380),.05);t=0
    while t<d-.3:
        for _ in range(rg.integers(3,11)):
            if t>d-.15:break
            q=key(rg.integers(0,4))*rg.uniform(.1,.42);i=int(t*SR);q=q[:len(o)-i];o[i:i+len(q)]+=q*kn;t+=rg.uniform(.05,.16)/kn**.3
        t+=rg.uniform(.05,.5)/kn
    if ph:
        for a in ph:
            q=lp(ring(),2600)*.22;i=int(a*SR);q=q[:len(o)-i];o[i:i+len(q)]+=q
        q=paper(1.2,14)*.35;i=int(3.1*SR);o[i:i+len(q)]+=q
    o=rv(o,.2,.45);F=int(.35*SR);h=o[-F:].copy();o=o[:-F];w=np.linspace(0,1,F);o[:F]=o[:F]*w+h*(1-w);return nm(o,.5)
def approve():
    a=sf([(0,69,90),(.13,74,96),(.26,78,100)],1.6,8);return nm(rv(a*np.clip((1.6-tt(1.6))/.6,0,1),.3,.6),.5)
def ding():return nm(rv(sf([(0,86,84),(.09,93,78)],1.1,8)*np.clip((1.1-tt(1.1))/.5,0,1),.25,.5),.42)
B={'key0':key(0),'key1':key(1),'key2':key(2),'key3':key(3),'clic':click(),'ding':ding(),'ring':ring(),'golpe':boom(),'pase':nm(rv(sweep(1.6,250,3800,.62),.25,.6),.55),'papel':paper(2.4,46),'arma':build(),'lee':scan(),'hallazgo':insight(),'aprueba':approve(),'caos':amb(9,1.,.32,(1.2,5.6)),'calma':amb(9,.35,.12,None)}
o=[];m={};t=0
for k,v in B.items(): m[k]=[round(t/SR,4),round(len(v)/SR,4)];g=np.zeros(int(.12*SR));o+=[v,g];t+=len(v)+len(g)
a=np.concatenate(o);(a*32767).clip(-32768,32767).astype('<i2').tofile('f.raw')
subprocess.run('ffmpeg -y -v error -f s16le -ar 44100 -ac 1 -i f.raw -c:a libmp3lame -b:a 72k efectos.mp3 && ls -la efectos.mp3 && ffmpeg -y -v error -i musica.mp3 -lavfi showspectrumpic=s=1500x500:legend=0:stop=9000 spec.png',shell=True)
json.dump(m,open('efectos.json','w'));print(m)
