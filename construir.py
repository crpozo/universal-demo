import base64,os,sys,re,shutil,json
# Arma la carpeta docs/ (lo que publica GitHub Pages) a partir de src/ y assets/.  Uso: python3 construir.py
# python3 construir.py experiencia arma solo docs/showroom/experiencia/, sin tocar lo demás.
R=os.path.dirname(os.path.abspath(__file__))+'/';OUT=os.path.join(os.environ.get('SALIDA') or R+'docs','');os.makedirs(OUT,exist_ok=True)
# SALIDA sirve para armar una copia de prueba. El script borra archivos sueltos de la salida, así que solo acepta una carpeta vacía o armada por él.
if os.environ.get('SALIDA') and os.listdir(OUT) and not os.path.exists(OUT+'.nojekyll'): sys.exit('SALIDA debe ser una carpeta nueva o una armada antes por construir.py')
def experiencia():
    # El código, el robot, las texturas y el audio van juntos en una carpeta con su huella, como en el museo. Three.js se toma del museo.
    import hashlib,glob
    O=R+'src/showroom/experiencia/';D=OUT+'showroom/experiencia/';lee=lambda p:open(p,'rb').read()
    lib=sorted(glob.glob(OUT+'museo/codigo-*/app/lib/three.module.min.js'))
    if not lib: sys.exit('Falta docs/museo: ejecuta antes python3 construir.py')
    fuentes=sorted(os.path.relpath(os.path.join(d,f),O).replace(os.sep,'/') for d,_,fs in os.walk(O) for f in fs if not f.startswith('.') and f!='index.html')
    cod='codigo-'+hashlib.sha256(b''.join(f.encode()+lee(O+f).replace(b'\r\n',b'\n') for f in fuentes)).hexdigest()[:8]
    shutil.rmtree(D,ignore_errors=True)
    for f in fuentes:
        os.makedirs(os.path.dirname(D+cod+'/'+f),exist_ok=True);d=lee(O+f)
        if f.endswith('.css'): d=d.replace(b'../fuentes/',b'../../fuentes/')
        open(D+cod+'/'+f,'wb').write(d)
    s=open(O+'index.html',encoding='utf8').read()
    for a,b in (('./estilo.css',f'./{cod}/estilo.css'),('./entrada.js',f'./{cod}/entrada.js'),('@LIB@','../../'+os.path.relpath(lib[-1],OUT).replace(os.sep,'/').rsplit('/',1)[0]+'/')):
        assert a in s,a
        s=s.replace(a,b)
    open(D+'index.html','w',encoding='utf8',newline='\n').write(s);print('experiencia',cod)
if sys.argv[1:]==['experiencia']: experiencia();sys.exit()
M=R+'assets/modelos/';names=["plant.floor-tall","plant.floor-02","plant.table","shelf.steel-modern","cabinet.wood-modern","art.frame-landscape","sofa.two-seat","table.coffee-round","floor.oak","floor.carpet-wool","timber.grey-oak","wall.oak"]
ppl=sorted(f[:-4] for f in os.listdir(M) if f.startswith('q_'))
it=[(n,base64.b64encode(open(M+n+'.glb','rb').read()).decode()) for n in names+ppl]
for k in("floor0","floor1","floor2","floor3","back","left"):
    p=R+'assets/luz/'+k+'.webp'
    if os.path.exists(p): it.append(("t:"+k,"data:image/webp;base64,"+base64.b64encode(open(p,'rb').read()).decode()))
N=6;b=[[] for _ in range(N)];sz=[0]*N
for n,d in sorted(it,key=lambda x:-len(x[1])): i=sz.index(min(sz));b[i].append((n,d));sz[i]+=len(d)
for i,g in enumerate(b): open(OUT+f'modelos{i+1}.js','w',newline='\n').write("export default {\n"+",\n".join(f'"{n}":"{d}"' for n,d in g)+"\n};\n")
s=open(R+'src/index.html',encoding='utf8').read()
a=s.index('<script src="https://cdnjs');h=s.index('<script>\nconst S=');s=s[:a]+s[h:]
j=s.index('<script>\nconst S=');s=s[:j]+'''<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"}}</script>
<script type="module">
const PACKS=['''+",".join(f'"./modelos{i+1}.js"' for i in range(N))+'];\n'+s[j+len('<script>\n'):]
x=s.index('const HUB=[500');y=s.index('const ROOMS=');z=s.index('function mk(pts)');s=s[:x]+s[z:]
x=s.index('const desks=[];');y=s.index('const views=[...document');s=s[:x]+open(R+'src/office.js',encoding='utf8').read()+s[y:]
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]);s=s.replace(a,b)
r('if(playing){T+=dt;','if(playing&&(WARM||lightReady)){T+=dt;')
r('DT=dt;draw();DT=0;ui()','if(WARM&&(playing||free||prevT!==T)){RT=dt;draw()}if(WARM||lightReady)ui()')
r('size();requestAnimationFrame(frame);','size();requestAnimationFrame(frame);boot3();\nwindow.__st=()=>({TIER,ERRS,T,free,playing,READY:WARM,QL,snd,cam:CAM?CAM.position.toArray():0,calls:R3?R3.info.render.calls:0,tri:R3?R3.info.render.triangles:0});\nwindow.__cap=(t,dt,q)=>{playing=false;if(Math.abs(t-T)>.6){prevT=-9;camV.ok=0}T=t;RT=dt||.016;draw();return glc.toDataURL("image/jpeg",q||.9)};window.__ui=t=>{playing=false;T=t;ui()};window.__stop=()=>{WARM=false};window.__go=()=>{WARM=true};window.__tags=()=>O.T.map(t=>[t.k,t.g.children.length,Math.round(t.g.children.reduce((a,m)=>a+(m.isInstancedMesh?0:m.geometry.index?m.geometry.index.count/3:0),0)/1000)]).join(' ');window.__cpu=()=>{RT=.016;const f=R3.render;R3.render=()=>{};T+=.016;draw();ui();R3.render=f};\nwindow.__rv=(x,y,z,d,dx,dy,dz,clay)=>{free=true;lastUser=performance.now()+1e9;CTL.target.set(x,y,z);CTL.minDistance=.3;CAM.position.set(dx,dy,dz).normalize().multiplyScalar(d).add(CTL.target);CLAY=clay?new THREE.MeshStandardMaterial({color:0xb4b8b6,roughness:.9}):null};')
r('window.__seek=t=>{T=t;setPlay(false);draw();ui()};','window.__seek=t=>{T=t;setPlay(false);prevT=-9;camV.ok=0;RT=.016;draw();ui()};')
r('<div class="nogl-msg">','<div id="ld3"><span>Cargando la oficina</span><i><b id="ldb"></b></i></div>\n    <div class="nogl-msg">')
r('.world.nogl .nogl-msg{display:flex}','''.world.nogl .nogl-msg{display:flex}
#ld3{position:absolute;inset:0;display:grid;place-content:center;justify-items:start;gap:12px;background:linear-gradient(#edf2fa,#e1e8f4);z-index:18;transition:opacity .7s}#ld3.off{opacity:0;pointer-events:none}#ld3 i{display:block;width:200px;height:4px;border-radius:4px;background:#c9d1e0;overflow:hidden}#ld3 b{display:block;height:100%;width:0;background:var(--green);transition:width .3s}''')
r('const dt=Math.min(.05,','if(document.hidden||now-last<1000/31){requestAnimationFrame(frame);return}const dt=Math.min(.25,')
r('@media (max-width:560px){','@media (max-width:560px){.stage .world{aspect-ratio:1/1.05}.hud.cap{padding:8px 11px;max-width:62%}.hud.cap p{font-size:14px}.hud.cap small{font-size:9.5px;margin-bottom:3px}.hud.tips span{display:none}.lb{font-size:9px;padding:3px 7px;letter-spacing:.06em}')
r('.hud.tips{bottom:12px}','#ld3{padding-right:0}.hud.tips{bottom:12px}')
import hashlib,glob
for f in glob.glob(OUT+'*'):
    if os.path.isfile(f) and not f.endswith('index.html') and not re.match(r'modelos\d\.js$',os.path.basename(f)): os.remove(f)
for f in ['banda.mp3','efectos.mp3','respaldo.js']+[f'modelos{i+1}.js' for i in range(N)]:
    src=(OUT if f[0:7]=='modelos' else R+'src/' if f=='respaldo.js' else R+'assets/audio/')+f;d=open(src,'rb').read();d=d.replace(b'\r\n',b'\n') if f=='respaldo.js' else d;a,e=f.rsplit('.',1);n=a+'-'+hashlib.sha256(d).hexdigest()[:8]+'.'+e;open(OUT+n,'wb').write(d);s=s.replace('./'+f,'./'+n).replace('"'+f+'"','"'+n+'"')
    if f[0:7]=='modelos': os.remove(OUT+f)
open(OUT+'index.html','w',encoding='utf8').write(s);open(OUT+'.nojekyll','w').close()
# Showroom independiente. Comparte la marca de la isla sin depender de su versión publicada.
showroom=OUT+'showroom/'
os.makedirs(showroom+'fuentes',exist_ok=True)
os.makedirs(showroom+'cerebro',exist_ok=True)

for recurso in ('logo.webp','fuentes/outfit-latin-500-normal.woff2','fuentes/ibm-plex-mono-latin-500-normal.woff2','fuentes/LICENSE','fuentes/LICENSE-ibm-plex-mono'):
    shutil.copyfile(R+'src/museo/app/'+recurso,showroom+recurso)
# Museo (carpeta museo/): el código se copia en una carpeta con la huella de su contenido, para que el navegador no mezcle versiones.
# Los videos y pósters salen de cinematics/exports/ (MUSEO_MEDIOS permite probar con otra carpeta); si falta alguno, la página usa un sustituto.
O=R+'src/museo/';D=OUT+'museo/';E=os.path.join(os.environ.get('MUSEO_MEDIOS') or R+'cinematics/exports','')
huella=lambda *b:hashlib.sha256(b''.join(b)).hexdigest()[:8]
assert not os.path.realpath(E).startswith(os.path.realpath(D)+os.sep),'MUSEO_MEDIOS no puede estar dentro de docs/museo'
fuentes=sorted(os.path.relpath(os.path.join(d,f),O).replace(os.sep,'/') for d,_,fs in os.walk(O) for f in fs if not f.startswith('.'))
fuentes.remove('index.html')
lee=lambda p:open(p,'rb').read()
# Los visitantes del pabellón son las mismas personas de la oficina; la lista está en invita(), en src/museo/app/principal.js.
gente=[f'q_{n}.glb' for n in('ana','kenji','sofia','nadia','tomas','luis')]
cod='codigo-'+huella(*(f.encode()+lee(O+f) for f in fuentes),*(lee(M+f) for f in gente))
shutil.rmtree(D,ignore_errors=True);os.makedirs(D+'media')
for f in fuentes: os.makedirs(os.path.dirname(D+cod+'/'+f),exist_ok=True);shutil.copyfile(O+f,D+cod+'/'+f)
os.makedirs(D+cod+'/mundo/personas')
for f in gente: shutil.copyfile(M+f,D+cod+'/mundo/personas/'+f)
medios=[];faltan=[]
for k in range(1,7):
    m={}
    for c,n in(('v',f'obra-{k:02d}.mp4'),('m',f'obra-{k:02d}-m.mp4'),('s',f'obra-{k:02d}-s.mp4'),('p',f'obra-{k:02d}.webp')):
        if os.path.isfile(E+n) and os.path.getsize(E+n):
            a,e=n.rsplit('.',1);h=a+'-'+huella(lee(E+n))+'.'+e;shutil.copyfile(E+n,D+'media/'+h);m[c]='./media/'+h
        else: faltan.append(n)
    medios.append(m)
s=open(O+'index.html',encoding='utf8').read()
r('./app/',f'./{cod}/app/',5)
r('<script type="application/json" id="medios">[]</script>','<script type="application/json" id="medios">'+json.dumps(medios,separators=(',',':'))+'</script>')
# Recorrido grabado para equipos sin 3D (cinematics/showroom/grabar.js y montar.py): cada toma con su video, su imagen final y las esquinas de la pantalla.
C=R+'cinematics/exports/recorrido/';cinta={}
if os.path.exists(C+'recorrido.json'):
    for t,datos in json.load(open(C+'recorrido.json')).items():
        for c,n,e in (('v',t,'mp4'),('p',t,'webp'),('m',t+'-mascara','webp')):   # la máscara deja ver a la guía delante de la pantalla
            if os.path.exists(C+f'{n}.{e}'): h=f'recorrido-{n}-'+huella(lee(C+f'{n}.{e}'))+'.'+e;shutil.copyfile(C+f'{n}.{e}',D+'media/'+h);datos[c]='./media/'+h
        cinta[t]=datos
r('<script type="application/json" id="cinta-datos">{}</script>','<script type="application/json" id="cinta-datos">'+json.dumps(cinta,separators=(',',':'))+'</script>')
open(D+'index.html','w',encoding='utf8').write(s)
# El portal del showroom reutiliza la toma final publicada por el museo.
s=open(R+'src/showroom/ventas.html',encoding='utf8').read()
world=lee(R+'src/showroom/world.js')
archivo='world-'+huella(world)+'.js'
for anterior in glob.glob(showroom+'world-????????.js'):
    os.remove(anterior)
open(showroom+archivo,'wb').write(world)
r('@WORLD@',archivo)
r('@THREE@','../museo/'+cod+'/app/lib/three.module.min.js')
for token,clave in [('@ISLA_VIDEO@','v'),('@ISLA_POSTER@','p')]:
    ruta=cinta.get('final',{}).get(clave,'')
    r(token,ruta.replace('./media/','../museo/media/'))
open(showroom+'ventas.html','w',encoding='utf8').write(s)
# Versionar juntos los módulos del viaje para evitar mezclar archivos en caché.
carpeta=R+'src/showroom/cerebro/'
modulos=['viaje.js','escena.js','volumen.js','viaje.css']
version='?v='+huella(*(lee(carpeta+f) for f in modulos))
for f in modulos+['index.html']:
    texto=open(carpeta+f,encoding='utf8').read()
    if f=='viaje.js':
        for dep in ('escena.js','volumen.js'):
            texto=texto.replace('./'+dep,'./'+dep+version)
    open(showroom+'cerebro/'+f,'w',encoding='utf8').write(texto)
s=open(R+'src/showroom/index.html',encoding='utf8').read()
r('@THREE@','../museo/'+cod+'/app/lib/three.module.min.js')
for f in ('viaje.css','viaje.js'):
    r('./cerebro/'+f,'./cerebro/'+f+version)
open(showroom+'index.html','w',encoding='utf8').write(s)
experiencia()
if faltan: print('Showroom sin estos archivos (se usa un sustituto):',', '.join(faltan))
print('MB',round(sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(OUT) for f in fs)/1e6,2))
