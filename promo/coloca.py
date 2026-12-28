import json,re,sys,subprocess,numpy as np,soundfile as sf
sys.path.insert(0,'/home/user/universal-demo/promo');import voz
A='/home/user/universal-demo/promo';SR=48000;V=json.load(open('/home/user/universal-demo/promo/voces/linea_v2.json'));L=json.load(open(A+'/linea.json'));x=voz.abrir(A+'/voces/narracion_v3_marisol_v4.mp3');sil=lambda t:len(re.findall('[aeiouáéíóú]+',t.lower().replace('chatgpt','chat ge pe te')))
def estira(y,r):
    if abs(r-1)<.004:return y
    o=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','1','-i','-','-af',f'rubberband=tempo={r:.4f}:pitchq=quality:formant=preserved','-f','f32le','-'],input=y.astype(np.float32).tobytes(),capture_output=True,check=True).stdout;return np.frombuffer(o,np.float32)
out=np.zeros(60*SR+SR,np.float32);T=[]
for fv,fn in zip(V['frases'],L['frases']):
    a,b=fn['corte'];y=x[int(a*SR):int(b*SR)];C=fv['subtitulos'];s=[q for q in voz.silencios(y,SR,.03,.05) if q[0]>.15 and q[1]<len(y)/SR-.1];n=len(C);w=np.array([sil(c[2]) for c in C],float);hab=len(y)/SR;id_=np.cumsum(w)[:-1]/w.sum()*hab
    best={-1:(0.,[])}
    for k in range(n-1):
        nx={}
        for i,(c,l) in best.items():
            for j in range(i+1,len(s)):
                v=c+2.5*min(s[j][1]-s[j][0],.5)-1.2*abs((s[j][0]+s[j][1])/2-id_[k])
                if j not in nx or nx[j][0]<v:nx[j]=(v,l+[j])
        best=nx
    J=max(best.values(),key=lambda q:q[0])[1];ini=[0.]+[s[j][1] for j in J];fin=[s[j][0] for j in J]+[hab];libre=0;sub=[]
    for k,(p,q) in enumerate(zip(ini,fin)):
        z=y[max(0,int((p-.03)*SR)):int((q+.06)*SR)];z=voz.__dict__.get('_',None) or z
        # pausas internas: tope 0,28 s
        e=[r for r in voz.silencios(z,SR,.03,.28)];o=[];c0=0
        for r0,r1 in e:
            if r0<.1 or r1>len(z)/SR-.1: continue
            o.append(z[c0:int((r0+.14)*SR)]);c0=int((r1-.14)*SR)
        o.append(z[c0:]);z=np.concatenate(o);t=max(C[k][0]-.03,libre);tope=(C[k+1][0] if k+1<n else fv['hasta'] if fn['id']!='06' else 57.35)-.06;d=len(z)/SR;r=min(1.09,max(1.,d/max(.3,tope-t)));z=estira(z,r).copy();m=int(.012*SR);z[:m]*=np.linspace(0,1,m);z[-m*2:]*=np.linspace(1,0,m*2);i=int(t*SR);out[i:i+len(z)]+=z;fi=t+len(z)/SR;libre=fi+.05;sub.append([round(t+.03,2),round(fi,2),C[k][2]]);T.append((fn['id'],round(r,3),round(t+.03-C[k][0],2),C[k][2][:34]))
    fn['subtitulos']=[[q[0],round(min(q[1]+.12,sub[i+1][0]-.05 if i+1<n else q[1]+.25),2),q[2]] for i,q in enumerate(sub)];fn['entra']=sub[0][0];fn['corte']=[sub[0][0],round(sub[-1][1],2)]
sf.write(A+'/voces/narracion_v3_colocada.wav',out[:60*SR],SR,subtype='PCM_16')
for f in L['frases']: f['entra']=float(f['entra']);f['corte']=[float(c) for c in f['corte']]
L['voz']['archivo']='voces/narracion_v3_colocada.wav';voz.escribir(L)
for t in T: print(*t)
for f in L['frases']: print(f['id'],f['corte'],'tope',f['hasta'])
