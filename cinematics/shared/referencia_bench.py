# Benchmark de Cycles con una carga parecida a la escena 1 (oficina, 16 personas, vidrio, papeles, plantas).
# Uso:  blender -b -P bench.py -- [ancho] [muestras,muestras] [semilla] [CPU|OPTIX|CUDA] [clay]
# No representa el aspecto final: solo mide tiempo y memoria. Todo es geometria generada, no descarga nada.
import bpy,sys,time,math,random,os,json
import numpy as np
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
W=int(arg[0]) if arg else 1920;SPP=[int(x) for x in (arg[1] if len(arg)>1 else '32,128').split(',')];SEED=int(arg[2]) if len(arg)>2 else 0;DEV=arg[3] if len(arg)>3 else 'OPTIX';CLAY=len(arg)>4
OUT=os.environ.get('BENCH_OUT',os.path.join(os.path.expanduser('~'),'bench_cine'));os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;R=random.Random(7);col=sc.collection;t0=time.time()
def tex(i,s=2048):
    im=bpy.data.images.new(f't{i}',s,s);g=np.random.default_rng(i);a=np.kron(g.random((s//8,s//8)),np.ones((8,8)))*.5+g.random((s,s))*.5
    p=np.ones((s,s,4),np.float32);p[...,:3]=(a*.25+.6)[...,None];im.pixels.foreach_set(p.ravel());im.pack();return im
TX=[tex(i) for i in range(12)]
def mat(n,c,r=.5,m=0,t=0,e=0,sss=0,tr=0,tx=None):
    M=bpy.data.materials.new(n);M.use_nodes=True;N=M.node_tree;b=N.nodes.get('Principled BSDF')
    I=b.inputs;I['Base Color'].default_value=(*c,1);I['Roughness'].default_value=r;I['Metallic'].default_value=m;I['Transmission Weight'].default_value=t;I['Subsurface Weight'].default_value=sss
    if e: I['Emission Color'].default_value=(*c,1);I['Emission Strength'].default_value=e
    if tx is not None and not CLAY:
        i=N.nodes.new('ShaderNodeTexImage');i.image=TX[tx];i.projection='BOX';co=N.nodes.new('ShaderNodeTexCoord');mp=N.nodes.new('ShaderNodeMix');mp.data_type='RGBA';mp.blend_type='MULTIPLY';mp.inputs[0].default_value=1;mp.inputs[7].default_value=(*c,1)
        N.links.new(co.outputs['Object'],i.inputs[0]);N.links.new(i.outputs[0],mp.inputs[6]);N.links.new(mp.outputs[2],I['Base Color']);bp=N.nodes.new('ShaderNodeBump');bp.inputs[0].default_value=.15;N.links.new(i.outputs[0],bp.inputs['Height']);N.links.new(bp.outputs[0],I['Normal'])
    return M
if CLAY: K=mat('clay',(.55,.55,.55),.9);mat=lambda *a,**k:K if not k.get('e') and not k.get('t') else mat0(*a,**k);mat0=None
if CLAY:
    def mat0(n,c,r=.5,**k): return K
piso=mat('piso',(.55,.53,.5),.28,tx=0);muro=mat('muro',(.7,.68,.65),.8,tx=1);mesa=mat('mesa',(.8,.79,.77),.4,tx=2);alu=mat('alu',(.7,.71,.72),.3,1,tx=3);negro=mat('negro',(.03,.03,.035),.45,tx=4);vid=mat('vidrio',(.95,.98,.97),.02,t=1);papel=mat('papel',(.85,.85,.82),.9,tx=5);carton=mat('carton',(.62,.45,.27),.85,tx=6);hoja=mat('hoja',(.08,.22,.06),.5,tx=7);piel=mat('piel',(.75,.5,.38),.5,sss=.15);tela=[mat(f'tela{i}',c,.85,tx=8+i%4) for i,c in enumerate([(.05,.06,.09),(.75,.76,.78),(.35,.42,.5),(.5,.42,.35)])];pant=mat('pantalla',(.35,.6,1),.3,e=2.5);traza=mat('traza',(1,.55,.18),.3,e=14)
def malla(n,v,f,m,suave=False):
    d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.materials.append(m)
    if suave: d.shade_smooth()
    return d
def pon(d,p=(0,0,0),r=(0,0,0),s=1):
    o=bpy.data.objects.new(d.name,d);o.location=p;o.rotation_euler=r;o.scale=(s,)*3 if isinstance(s,(int,float)) else s;col.objects.link(o);return o
def caja(w,h,a,m,b=.008):
    import bmesh;bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=(w,h,a),verts=bm.verts)
    if b: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(b,min(w,h,a)*.3),segments=3,affect='EDGES',profile=.5)
    d=bpy.data.meshes.new('caja');bm.to_mesh(d);bm.free();d.materials.append(m);return d
def capsula(a,b,r0,r1,m,n=20,k=12):
    from mathutils import Vector as V
    a,b=V(a),V(b);z=(b-a);L=z.length;q=z.to_track_quat('Z','Y');v=[];f=[]
    for i in range(k*2+1):
        t=i/(k*2);ang=(t*2-1)*math.pi/2;r=r0+(r1-r0)*t;zz=(L if t>.5 else 0)+math.sin(ang)*r
        for j in range(n): v.append(tuple(a+q@V((math.cos(j/n*math.tau)*math.cos(ang)*r,math.sin(j/n*math.tau)*math.cos(ang)*r,zz))))
    for i in range(k*2):
        for j in range(n): f.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    return malla('c',v,f,m,True)
def grupo(n,ds):
    c=bpy.data.collections.new(n)
    for d,p in ds: o=bpy.data.objects.new(n,d);o.location=p;c.objects.link(o)
    return c
def inst(c,p,rz=0,s=1): o=bpy.data.objects.new('i',None);o.instance_type='COLLECTION';o.instance_collection=c;o.location=p;o.rotation_euler=(0,0,rz);o.scale=(s,)*3;col.objects.link(o)
silla=grupo('silla',[(caja(.48,.46,.07,negro,.03),(0,0,.46)),(caja(.44,.06,.52,negro,.028),(0,-.24,.78)),(capsula((0,0,.1),(0,0,.42),.03,.03,alu),(0,0,0))]+[(capsula((0,0,.09),(math.cos(a)*.3,math.sin(a)*.3,.05),.022,.018,alu),(0,0,0)) for a in [i*math.tau/5 for i in range(5)]])
def persona(i):
    t=tela[i%4];p=tela[(i+1)%4];return grupo(f'per{i}',[(capsula((0,0,.6),(0,.03,1.0),.17,.19,t,40,24),(0,0,0)),(capsula((0,.02,1.18),(0,.04,1.3),.095,.1,piel,40,24),(0,0,0)),(capsula((0,0,1.3),(0,-.01,1.36),.105,.1,negro,40,24),(0,-.02,0))]+[(capsula((s*.2,.02,.98),(s*.24,.22,.76),.055,.045,t,28,16),(0,0,0)) for s in(-1,1)]+[(capsula((s*.24,.22,.76),(s*.14,.46,.77),.045,.032,piel,28,16),(0,0,0)) for s in(-1,1)]+[(capsula((s*.1,0,.55),(s*.12,.42,.54),.09,.07,p,28,16),(0,0,0)) for s in(-1,1)]+[(capsula((s*.12,.42,.52),(s*.12,.44,.08),.07,.05,p,28,16),(0,0,0)) for s in(-1,1)])
P=[persona(i) for i in range(4)]
ds=[(caja(1.5,.75,.035,mesa),(0,0,.73))]+[(caja(.04,.7,.7,alu),(x,0,.36)) for x in(-.7,.7)]+[(caja(.62,.03,.36,negro),(0,-.12,1.02)),(malla('pan',[(-.29,-.102,.86),(.29,-.102,.86),(.29,-.102,1.18),(-.29,-.102,1.18)],[(0,1,2,3)],pant),(0,0,0)),(caja(.05,.05,.14,negro),(0,-.13,.82)),(caja(.22,.16,.012,negro),(0,-.13,.752)),(caja(.42,.13,.018,negro),(0,.16,.758)),(caja(.21,.297,.05,papel,.003),(.5,.05,.775))]
puesto=grupo('puesto',ds)
def hojaP():
    v=[];f=[];a=R.uniform(-1.4,1.4);b=R.uniform(-.8,.8)
    for i in range(13):
        for j in range(17): x=(i/12-.5)*.21;y=(j/16-.5)*.297;v.append((x,y,a*y*y*3+b*x*y*6))
    for i in range(12):
        for j in range(16): k=i*17+j;f.append((k,k+1,k+18,k+17))
    return malla('papel',v,f,papel,True)
H=[hojaP() for _ in range(24)]
def planta(n):
    v=[];f=[]
    for l in range(90):
        a=R.uniform(0,math.tau);e=R.uniform(.3,1.3);L=R.uniform(.35,.8);h=R.uniform(.5,1.3);b=len(v)
        for i in range(9):
            t=i/8;r=L*t*math.cos(e*.6);z=h+L*t*math.sin(e)-.5*t*t*L;w=.05*math.sin(math.pi*min(1,t*.95+.05))
            for s in(-1,0,1): v.append((math.cos(a)*r-math.sin(a)*w*s,math.sin(a)*r+math.cos(a)*w*s,z+abs(s)*.012))
        for i in range(8):
            for s in(0,1): k=b+i*3+s;f.append((k,k+1,k+4,k+3))
    return grupo(f'pl{n}',[(malla('hojas',v,f,hoja,True),(0,0,0)),(caja(.36,.36,.42,mesa,.04),(0,0,.21)),(capsula((0,0,.4),(0,0,1.0),.02,.015,carton),(0,0,0))])
PL=[planta(i) for i in range(3)]
pon(caja(26,20,.1,piso,0),(0,0,-.05));pon(caja(26,.2,4.2,muro,0),(0,10,2.1));pon(caja(.2,20,1.1,muro,0),(-13,0,.55))
for x,y,rz in[(-7,5,.1),(-6.5,-.5,.05),(0,3.2,0),(5.5,6,.08),(6.5,.2,-.1),(.5,-3.6,.05)]:
    for sx in(-.76,.76):
        for sy,r in((-.38,math.pi),(.38,0)):
            c,s=math.cos(rz),math.sin(rz);q=lambda a,b:(x+a*c-b*s,y+a*s+b*c,0)
            inst(puesto,q(sx,sy),rz+(0 if sy>0 else math.pi));inst(silla,q(sx,sy+(.75 if sy>0 else -.75)),rz+(math.pi if sy>0 else 0)+R.uniform(-.4,.4))
            if R.random()<.7: inst(P[R.randrange(4)],q(sx,sy+(.72 if sy>0 else -.72)),rz+(math.pi if sy>0 else 0))
for k,(x0,y0,x1,y1) in enumerate([(-3.4,8,-3.4,-1.5),(-3.4,1.2,3,1.2),(3.1,7.5,3.1,-1),(3.1,-1.6,9,-1.6)]):
    L=math.hypot(x1-x0,y1-y0);n=int(L/1.2);a=math.atan2(y1-y0,x1-x0)
    for i in range(n):
        t=(i+.5)/n;p=(x0+(x1-x0)*t,y0+(y1-y0)*t);pon(caja(L/n-.05,.012,2.3,vid,.002),(*p,1.2),(0,0,a));pon(caja(.05,.05,2.5,alu,.006),(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n,1.25))
    pon(caja(L,.06,.06,alu,.008),((x0+x1)/2,(y0+y1)/2,2.42),(0,0,a))
for i in range(260):
    t=R.random();s=i%3;x=-11+22*t;y=[4+2.5*math.sin(t*7),-1+2*math.sin(t*5+2),6.5-1.5*math.sin(t*6)][s]+R.gauss(0,.35);pon(R.choice(H),(x,y,1.5+1.1*math.sin(t*9+s)+R.gauss(0,.25)),(R.uniform(-1,1),R.uniform(-1,1),R.uniform(0,6)))
for i in range(60): pon(caja(.38,.3,.28,carton,.006),(-11.8+R.random()*.5,-5+i%15*.8,.16+.29*(i//15)),(0,0,R.uniform(-.1,.1)))
for x,y in[(-11,7),(-4.2,8),(-2.6,-.6),(2.3,6.4),(3.8,.3),(9.6,7.5),(10.4,-1.5),(-1.6,-5.4),(4.4,-3.2),(-9.6,2.2),(11.3,4),(8.2,-4.2)]: inst(PL[R.randrange(3)],(x,y,0),R.uniform(0,6),R.uniform(.9,1.35))
for k in range(4):
    c=bpy.data.curves.new('traza','CURVE');c.dimensions='3D';c.bevel_depth=.022;c.bevel_resolution=4;s=c.splines.new('NURBS');s.points.add(9)
    for i,p in enumerate(s.points): p.co=(-10+i*2.2+k,-3+k*2.6+1.6*math.sin(i*.9+k),.55+.3*math.sin(i+k),1)
    c.materials.append(traza);col.objects.link(bpy.data.objects.new('traza',c))
s=bpy.data.lights.new('sol','SUN');s.energy=4.5;s.angle=.02;s.color=(1,.82,.6);o=bpy.data.objects.new('sol',s);o.rotation_euler=(.95,.25,.9);col.objects.link(o)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.72,.9,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
for x in(-6,1,7):
    a=bpy.data.lights.new('area','AREA');a.energy=260;a.size=4;a.color=(1,.93,.84);o=bpy.data.objects.new('area',a);o.location=(x,2,6.5);col.objects.link(o)
cam=bpy.data.cameras.new('c');cam.lens=38;o=bpy.data.objects.new('c',cam);o.location=(1.5,-17,12.5);o.rotation_euler=(math.radians(55),0,math.radians(4));col.objects.link(o);sc.camera=o;cam.dof.use_dof=True;cam.dof.focus_distance=19;cam.dof.aperture_fstop=.8
sc.render.engine='CYCLES';C=sc.cycles;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.seed=SEED;C.use_adaptive_sampling=False;C.max_bounces=8;C.transmission_bounces=8;C.glossy_bounces=4;C.diffuse_bounces=4;C.caustics_reflective=C.caustics_refractive=False;C.sample_clamp_indirect=8
sc.render.resolution_x=W;sc.render.resolution_y=W*9//16;sc.view_settings.view_transform='AgX';sc.render.use_persistent_data=True
if DEV!='CPU':
    pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type=DEV;pr.get_devices();us=[d.name for d in pr.devices if d.type==DEV]
    for d in pr.devices: d.use=d.type==DEV
    if us: C.device='GPU';print('GPU:',us)
    else: print('No hay GPU',DEV,'- se usa el procesador')
dg=bpy.context.evaluated_depsgraph_get();tri=0
for i in dg.object_instances:
    if i.object.type=='MESH': tri+=sum(len(p.vertices)-2 for p in i.object.data.polygons) if len(i.object.data.polygons)<200 else len(i.object.data.polygons)*2
print(f'escena armada en {time.time()-t0:.1f} s, {tri/1e6:.2f} M triangulos instanciados');res=[]
sc.cycles.samples=1;bpy.ops.render.render() # calentamiento: compila nucleos y sube la escena
for n in SPP:
    for den in (True,):
        C.samples=n;C.use_denoising=den;sc.render.filepath=os.path.join(OUT,f'b_{W}_{n}_{SEED}{"_clay" if CLAY else ""}.png');t=time.time();bpy.ops.render.render(write_still=True);res.append((n,round(time.time()-t,2)));print('RESULTADO',W,'px',n,'muestras',res[-1][1],'s',flush=True)
if len(res)>1: k=(res[-1][1]-res[0][1])/(res[-1][0]-res[0][0]);print(f'MODELO fijo {res[0][1]-k*res[0][0]:.1f} s + {k:.4f} s por muestra')
try:
    import resource;print('memoria maxima del proceso MB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
except ImportError: pass
