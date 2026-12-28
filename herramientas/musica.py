# Genera la música de las seis etapas (musica.mp3).
# Necesita ffmpeg, pip install numpy scipy pedalboard tinysoundfont, y el banco GeneralUser GS (npm pack generaluser).
# Uso: SF2=ruta/GeneralUser.sf2 python3 musica.py
import os;SF=os.environ['SF2']
import sys,types,numpy as np,subprocess,json
sys.modules.setdefault('pyaudio',types.ModuleType('pyaudio'))
import tinysoundfont as tsf
from pedalboard import Pedalboard,Reverb,Limiter,HighpassFilter,LowShelfFilter,HighShelfFilter,Compressor
from scipy.signal import lfilter,butter
SR=44100;END=156.5;N=int(END*SR);rg=np.random.default_rng(3)
S=[0,18,48,74,100,128]
EV={}  # (prog,bank)->[(t,d,n,v)]
def ev(p,t,d,n,v,b=0): EV.setdefault((p,b),[]).append((t+rg.normal(0,.006),d,int(n),int(min(125,max(8,v+rg.normal(0,3))))))
MAJ=[0,2,4,5,7,9,11];MIN=[0,2,3,5,7,8,10]
class Key:
    def __init__(s,r,m): s.r=r;s.m=m
    def n(s,d,raise7=False):  # grado 1..15
        o,k=divmod(d-1,7);sc=MAJ if s.m else MIN;x=s.r+12*o+sc[k]
        return x+1 if (raise7 and not s.m and k==6) else x
    def ch(s,name):
        q={'I':(1,3,5),'III':(3,5,7),'V':(5,7,9),'IV':(4,6,8),'ii':(2,4,6),'vi':(6,8,10),'VI':(6,8,10)}[name]
        return [s.n(d,name=='V') for d in q]
TH=[[(5,1.5),(3,.5),(8,2)],[(7,1),(6,1),(5,2)],[(6,1.5),(5,.5),(4,1),(2,1)],[(3,3)],[(5,1),(8,1),(10,2)],[(9,1),(8,1),(6,2)],[(7,1),(8,1),(9,1),(7,1)],[(8,3.6)]]
CHM=[['I'],['V'],['IV','V'],['I'],['I'],['ii'],['V'],['I']];CHm=[['I'],['III'],['IV','V'],['I'],['I'],['IV'],['V'],['I']]
SOP=[]
def theme(k,t0,bar,b0,b1,prog,oct_,v,bank=0,leg=1.02,sop=False):
    bt=bar/4
    for i in range(b0,b1):
        t=t0+(i-b0)*bar
        for d,l in TH[i%8]:
            n=k.n(d,i%8==6)+12*oct_
            if prog is not None: ev(prog,t,l*bt*leg,n,v,bank)
            if sop: SOP.append((t,l*bt*leg,n,v/127))
            t+=l*bt
def chords(k,i): return (CHM if k.m else CHm)[i%8]
def pad(k,t0,bar,b0,b1,prog,oct_,v,bank=0,low=True,swell=0):
    for i in range(b0,b1):
        c=chords(k,i)
        for j,x in enumerate(c):
            t=t0+(i-b0+j/len(c))*bar;L=bar/len(c)*1.05
            for q in k.ch(x): 
                p=q+12*oct_
                while p>k.r+12*oct_+14:p-=12
                ev(prog,t,L,p,v+swell*(i-b0),bank)
def bass(k,t0,bar,b0,b1,prog,oct_,v,pat=(0,),L=.9,bank=0):
    for i in range(b0,b1):
        c=chords(k,i)
        for f in pat:
            x=c[min(len(c)-1,int(f/4*len(c)))];ev(prog,t0+(i-b0)*bar+f*bar/4,L*bar/len(pat),k.ch(x)[0]-12+12*oct_ if k.ch(x)[0]>k.r+6 else k.ch(x)[0]+12*oct_,v,bank)
def arp(k,t0,bar,b0,b1,prog,oct_,v,n=8,up=(0,1,2,3,4,3,2,1),bank=0,L=1.6):
    for i in range(b0,b1):
        c=chords(k,i)
        for j in range(n):
            q=k.ch(c[min(len(c)-1,int(j/n*len(c)))]);u=up[j%len(up)];ev(prog,t0+(i-b0)*bar+j*bar/n,bar/n*L,q[u%3]+12*(u//3)+12*oct_,v+(8 if j==0 else 0),bank)
def sting(t,notes,big=1.):  # portada: golpe de orquesta que se abre
    for n in notes: ev(48,t,2.7,n,78*big);ev(60,t,2.4,n,66*big);ev(52,t+.05,3,n+12,70*big)
    ev(47,t,1.5,notes[0]-12,105*big);ev(43,t,2.6,notes[0]-24,90*big)
    for j in range(14): ev(47,t+1.9+j*.09,.12,notes[0]-12,30+j*5)
def gliss(t,k,o,n=16,d=.055,v=62):
    for j in range(n): ev(46,t+j*d,1.6,k.n(1+j)+12*o,v+j)
D=62
# 0. Lunes: opera bufa en re menor, pizzicato nervioso, fagot y clarinete que se pisan
k=Key(D,0);b=1.5;sting(0,[50,57,62,65],.8);t=3
arp(k,t,b,0,10,45,-1,74,8,(0,2,1,2,0,2,1,3),L=.5);bass(k,t,b,0,10,70,-2,82,(0,1,2,3),.55)
theme(k,t,b/1,0,4,71,0,80,leg=.55);theme(k,t+4*b,b,4,8,68,0,82,leg=.55);theme(k,t+4*b+b/2,b,0,4,71,1,64,leg=.5)
for i in range(10):
    for j in (1,3): ev(48,t+i*b+j*b/4,.12,k.ch(chords(k,i)[-1])[1],64);ev(48,t+i*b+j*b/4,.12,k.ch(chords(k,i)[-1])[2],64)
for j in range(8): ev(73,t+8*b+j*b/8,.12,k.n(8+j)+12,60+j*4)
# 1. Hoy: el mismo tema se ordena, cuerdas en corcheas, trompa y violonchelo
k=Key(65,1);b=2.5;sting(18,[53,60,65,69],.95);t=20.5;gliss(20.8,k,-1)
arp(k,t,b,0,11,48,-1,54,16,(0,1,2,1),L=.9,bank=1);bass(k,t,b,0,11,43,-3,78,(0,2),.95)
theme(k,t,b,0,8,60,-1,88);theme(k,t+4*b,b,4,8,48,0,74);pad(k,t+4*b,b,4,11,49,-1,52);theme(k,t+8*b,b,0,3,73,1,66);arp(k,t+4*b,b,4,11,46,0,46,8)
# 2. Mes 3: asombro, celesta, flauta y coro en u
k=Key(70,1);b=2.6;sting(48,[58,65,70,74],.85);t=50.6;gliss(50.9,k,-1)
pad(k,t,b,0,9,49,-1,50);pad(k,t,b,0,9,53,0,54);arp(k,t,b,0,9,8,1,46,8,(0,2,4,5,4,2,1,2));bass(k,t,b,0,9,43,-3,66)
theme(k,t,b,0,8,73,0,82);theme(k,t+4*b,b,4,8,68,-1,60);arp(k,t,b,0,9,45,-1,50,4,(0,1,2,1),L=.5)
# 3. Mes 6: aria, soprano y arpa
k=Key(67,1);b=2.6;sting(74,[55,62,67,71],.9);t=76.6
arp(k,t,b,0,9,46,-1,62,12,(0,1,2,3,2,1,0,1,2,4,2,1));bass(k,t,b,0,9,43,-2,60);pad(k,t,b,0,9,49,-1,46);theme(k,t,b,0,8,None,0,96,sop=True);theme(k,t,b,0,8,53,0,40);pad(k,t+4*b,b,4,9,52,-1,40)
# 4. Mes 9: nocturno en si menor, chispas de celesta, crece hasta el hallazgo (T=115) y amanece en mayor
k=Key(59,0);b=3.5
for n in(47,54,59): ev(49,100,4,n,60);ev(52,100,4,n,56)
ev(47,100,2,35,88);ev(14,100.05,5,59,62);t=103.5
bass(k,t,b,0,4,43,-2,64);pad(k,t,b,0,4,49,0,40,swell=9);pad(k,t,b,0,4,53,1,38,swell=9);arp(k,t,b,0,4,8,1,40,16,(0,2,4,6,5,3,4,1,2,5,3,6,4,2,5,7),L=1.2)
theme(k,t,b,0,3,None,1,74,sop=True);theme(k,t,b,0,3,48,0,56)
for j in range(24): ev(47,113+j*.085,.1,42,26+j*3)
k=Key(62,1);t=115.2
for n in(50,57,62,66,69,74): ev(48,t,3.4,n,92);ev(52,t,3.4,n,92);ev(60,t,3,n-12 if n>62 else n,80)
ev(47,t,2,38,112);ev(43,t,3.3,38,92);gliss(t,k,-1,20,.05,72);SOP.append((t+.1,3.2,78,.95));ev(14,t,4,74,70)
b=2.35;t=118.5;pad(k,t,b,4,8,49,-1,56);arp(k,t,b,4,8,46,-1,56,8);theme(k,t,b,4,8,68,0,72);bass(k,t,b,4,8,43,-2,62)
# 5. Mes 12: final con coro, metales y soprano
k=Key(62,1);b=2.1;sting(128,[50,57,62,66],1.1);t=130.4
for a in range(8):
    for f in(0,2,3): ev(47,t+a*b+f*b/4,.4,k.ch(chords(k,a)[0])[0]-12 if k.ch(chords(k,a)[0])[0]<70 else k.ch(chords(k,a)[0])[0]-24,96 if f==0 else 70)
arp(k,t,b,0,8,48,-1,66,16,(0,1,2,3,2,1),L=.9);pad(k,t,b,0,8,52,0,92);pad(k,t,b,0,8,61,-1,66);bass(k,t,b,0,8,58,-2,84,(0,2));bass(k,t,b,0,8,43,-3,92,(0,2))
theme(k,t,b,0,8,56,0,84);theme(k,t,b,0,8,48,1,84);theme(k,t,b,0,8,None,1,96,sop=True)
t=t+8*b  # 147.2 acorde final
for n in(38,50,57,62,66,69,74): ev(48,t,5.5,n,98);ev(52,t,5.8,max(50,n),100);ev(60,t,5,min(66,n),84)
for n in(62,66,69,74): ev(56,t,3.2,n,84)
ev(47,t,2.5,38,118);gliss(t+.1,k,-1,22,.05,76);SOP.append((t,5,81,.95));ev(14,t,5,74,78);ev(43,t,5,38,100)
for j in range(12): ev(47,t+3.2+j*.1,.12,38,40+j*5)
ev(47,t+4.5,2,38,115)
# ---- render por instrumento
PAN={60:-.3,56:.3,57:.3,61:.35,58:.3,73:.12,68:.15,71:-.1,70:.2,46:-.5,8:.35,14:.4,47:.05,43:.35,45:-.2}
GN={52:1.15,53:1.,47:.95,43:.9,48:.72,49:.8,8:.75,46:.95,73:.8,68:.6,71:.75,70:.85,56:.5,61:.5,60:.75,58:.6,45:1.,14:.5}
mix=np.zeros((N,2),np.float32)
for (p,bk),E in EV.items():
    s=tsf.Synth(samplerate=SR,gain=-8);sid=s.sfload(SF);s.program_select(0,sid,bk,p)
    ops=[]
    for t,d,n,v in E: ops+= [(max(0,t),1,n,v),(max(0,t)+d,0,n,0)]
    ops.sort(key=lambda o:(o[0],o[1]));out=[];cur=0
    for t,o,n,v in ops:
        k_=int(t*SR)
        if k_>cur: out.append(np.frombuffer(bytes(s.generate(k_-cur)),np.float32).reshape(-1,2).copy());cur=k_
        s.noteon(0,n,v) if o else s.noteoff(0,n)
    if cur<N: out.append(np.frombuffer(bytes(s.generate(N-cur)),np.float32).reshape(-1,2).copy())
    a=np.concatenate(out)[:N]*GN.get(p,.8);pn=PAN.get(p,0);a[:,0]*=min(1,1-pn);a[:,1]*=min(1,1+pn);mix[:len(a)]+=a;print(p,bk,'pico',round(float(abs(a).max()),3),'rms',round(float(np.sqrt((a**2).mean())),4))
# ---- soprano por formantes
def soprano(t,d,n,v):
    L=int((d+.22)*SR);x=np.arange(L)/SR;f=440*2**((n-69)/12);vib=np.clip((x-.18)/.45,0,1)*.42*np.sin(2*np.pi*(5.5+.25*np.sin(x*1.3))*x+rg.uniform(0,6))
    sc=-.7*np.exp(-x/.055);drift=np.cumsum(rg.normal(0,1,L));drift=lfilter([1e-4],[1,-(1-1e-4)],drift)*.02
    f0=f*2**((vib+sc+np.clip(drift,-.08,.08))/12);ph=2*np.pi*np.cumsum(f0)/SR
    F=[(max(820,f*1.02),110,1.),(max(1220,f*1.5),130,.55),(2900,190,.34),(3500,220,.22),(4500,320,.08)];out=np.zeros(L)
    trem=1+.10*np.sin(2*np.pi*5.5*x+1.)*np.clip((x-.18)/.45,0,1)
    for h in range(1,int(11000/f)+1):
        hf=h*f0;A=sum(g/np.sqrt(1+((hf-c)/b)**2) for c,b,g in F);out+=A*h**-.55*np.sin(h*ph+h*h*.7)
    br=lfilter(*butter(2,[1500/(SR/2),6000/(SR/2)],'band'),rg.normal(0,1,L))*.018
    e=np.clip(x/.11,0,1)**1.4*np.clip((d+.2-x)/.24,0,1)**1.3*(.78+.22*np.sin(np.pi*np.clip(x/max(d,.4),0,1)))
    return (out/ (abs(out).max()+1e-9)*trem+br)*e*v
sop=np.zeros(N,np.float32)
for t,d,n,v in SOP:
    a=soprano(t,d,n,v);i=int(t*SR);a=a[:N-i];sop[i:i+len(a)]+=a
sop=sop*.105
sopw=Pedalboard([HighpassFilter(250),Reverb(room_size=.86,damping=.45,wet_level=.42,dry_level=.5,width=1)])(np.stack([sop,sop]).astype(np.float32),SR)
hall=Pedalboard([HighpassFilter(32),Reverb(room_size=.8,damping=.5,wet_level=.26,dry_level=.8,width=1)])(mix.T,SR)
m=hall/ (np.sqrt((hall**2).mean())+1e-9)*.085
m=m+sopw*1.0
m=Pedalboard([Compressor(-16,2.2,12,220),HighShelfFilter(7000,-1.5),Limiter(-1.2,180)])(m.astype(np.float32),SR)
m[:,-int(1.2*SR):]*=np.linspace(1,0,int(1.2*SR));m=m[:,:N]
for i in range(6):
    a=m[:,int(S[i]*SR):int((S+[156])[i+1]*SR)];print('etapa',i,'rms dB',round(20*np.log10(np.sqrt((a**2).mean())),1),'pico',round(float(abs(a).max()),2))
(m.T*32767).clip(-32768,32767).astype('<i2').tofile('m.raw')
subprocess.run('ffmpeg -y -v error -f s16le -ar 44100 -ac 2 -i m.raw -c:a libmp3lame -b:a 96k musica.mp3 && ls -la musica.mp3',shell=True)
np.save('sop.npy',sop)
