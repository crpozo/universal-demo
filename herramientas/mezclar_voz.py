# Mezcla la voz del narrador con la música y la llamada, y deja assets/audio/banda.mp3.
# Uso: python3 herramientas/mezclar_voz.py voz_narradora.zip     (el zip lo crea voz_assemblyai.py)
# Necesita ffmpeg y:  pip install numpy scipy soundfile pedalboard
import io,os,sys,zipfile,tempfile,subprocess,numpy as np,soundfile as sf
from scipy.signal import resample_poly
from pedalboard import Pedalboard,HighpassFilter,Compressor,Reverb,Limiter,PeakFilter
if len(sys.argv)<2: sys.exit('Falta el zip con la voz')
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','audio','');Z=zipfile.ZipFile(sys.argv[1]);TMP=tempfile.mkdtemp()
# inicio y límite de cada frase, en segundos del recorrido
L=[(.7,7.6,"Esta es una empresa sin inteligencia artificial en sus procesos. Las personas pasan los datos a mano, de un sistema a otro."),
(9,17.6,"Ana copia, pega y reenvía. Y nadie sabe cuál es la última versión."),
(18.8,25.8,"Primera mejora. La inteligencia artificial se conecta a los sistemas, y todo llega a un solo lugar."),
(26.6,31,"Ahora un agente revisa las facturas, y encuentra la que está incompleta."),
(31.4,43.6,"Cruza los pagos con el banco, le escribe al cliente, y envía el reporte. Todo en cuarenta y un segundos."),
(44.3,47.9,"Y descubre qué las frena: falta un documento."),
(48.8,55.8,"Después, aprende a ver. Las facturas y los paquetes pasan, y ella los lee."),
(56.5,62,"Lee una foto, incluso lo escrito a mano, y la registra sola."),
(62.6,69.8,"También mira la cámara y cuenta la fila. Avisa antes de que alguien se queje."),
(70.2,73.9,"La mitad viene solo a entregar un papel."),
(74.8,82,"Luego, aprende a hablar. Escucha esta llamada."),
(91.7,95.8,"Atiende a seis clientes a la vez, en seis idiomas."),
(96.2,99.9,"Y casi todos preguntan lo mismo: ¿ya está aprobado?"),
(100.9,107.8,"Es de noche, y no hay nadie en la oficina. La inteligencia artificial junta todo lo que aprendió."),
(108.6,112.9,"Un papel que falta. Una fila. Una misma pregunta."),
(113.3,116.3,"La gente quiere hacerlo todo en línea."),
(116.7,120,"Entonces arma un producto, y lo prueba."),
(120.5,125.2,"Y ahí se detiene. Se lo propone a gerencia."),
(125.7,128,"La decisión la toma una persona."),
(128.9,135.8,"Esta es la misma empresa, con inteligencia artificial en todos sus procesos."),
(136.5,140,"Tiene un producto nuevo, y clientes nuevos."),
(140.5,147.6,"Las mismas cuarenta personas ya no copian datos. Diseñan, deciden y crean."),
(148.7,155.5,"La inteligencia artificial mejora cada mes. ¿Tu empresa también?")]
SR=44100;m=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',R+'musica.mp3','-f','s16le','-ar','44100','-ac','2','-'],capture_output=True,check=True).stdout,'<i2').astype(np.float32).reshape(-1,2)/32768;N=len(m);v=np.zeros(N,np.float32);seg=[]
for a,b,t in L:
    s,sr=sf.read(io.BytesIO(Z.read(f'{len(seg)+1:02d}.wav')),dtype='float32');s=s if s.ndim==1 else s.mean(1)
    nz=np.where(abs(s)>.01)[0];s=s[max(0,nz[0]-300):nz[-1]+1500];d=len(s)/sr
    
    if d>b-a:
        x,y=TMP+'/x.wav',TMP+'/y.wav';sf.write(x,s,sr);subprocess.run(['ffmpeg','-y','-v','error','-i',x,'-af',f'atempo={d/(b-a)+.01:.3f}',y],check=True);s,sr=sf.read(y,dtype='float32');d=len(s)/sr
    from math import gcd;q=gcd(SR,sr);s=resample_poly(s,SR//q,sr//q);i=int(a*SR);s=s[:N-i];v[i:i+len(s)]+=s;seg.append((a,a+d));print(round(a,1),round(d,2),'de',round(b-a,1),'' if d<=b-a+.05 else 'LARGO')
v=v/np.sqrt((v[abs(v)>.02]**2).mean())*.13
v=Pedalboard([HighpassFilter(85),PeakFilter(3200,2.,.9),Compressor(-20,3,6,120),Reverb(room_size=.18,wet_level=.05,dry_level=1.)])(np.stack([v,v]),SR)
c,cs=sf.read(R+'llamada.wav',dtype='float32');c=c if c.ndim==1 else c.mean(1);from math import gcd;g=gcd(SR,cs);c=resample_poly(c,SR//g,cs//g);c=c/np.sqrt((c[abs(c)>.02]**2).mean())*.12;cc=np.zeros((2,N),np.float32);i=int(83*SR);cc[:,i:i+len(c)]=c*np.array([[1.],[.9]]);seg.append((82.8,83+len(c)/SR));print('llamada',len(c)/SR)
t=np.arange(N//441)*.01;duck=np.ones(len(t))
for a,b in seg: duck[(t>a-.25)&(t<b+.25)]=.3
f=np.exp(-1/18);y=1.
for q in range(len(duck)):
    y=duck[q]+(y-duck[q])*f;duck[q]=y
g=np.interp(np.arange(N)/SR,t,duck).astype(np.float32)
o=Pedalboard([Limiter(-1.0,120)])((m.T*g+v[:,:N]+cc),SR)
subprocess.run(['ffmpeg','-y','-v','error','-f','s16le','-ar','44100','-ac','2','-i','-','-c:a','libmp3lame','-b:a','112k',R+'banda.mp3'],input=(o.T*32767).clip(-32768,32767).astype('<i2').tobytes(),check=True)
print('Listo: assets/audio/banda.mp3. Ahora ejecuta python3 construir.py')
