"""Modela el robot de MindfulTech, hornea sus texturas y exporta un GLB con las piezas articuladas.
Uso: pip install bpy numpy scipy pillow && python modelar.py CARPETA [tamaño de textura] [muestras]
Coordenadas de diseño: x lateral, y arriba, z hacia el frente. La cabeza mide 1 de radio y las suelas quedan en y=0.
Cada pieza gira alrededor de su articulación. Brazos y piernas se modelan una vez y el navegador los refleja."""
import bpy,sys,os,math,json,time
T0=time.time();hora=lambda *a:print(f'{time.time()-T0:6.1f}s',*a,flush=True)
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
SAL=os.path.abspath(sys.argv[1]);TAM=int(sys.argv[2]) if len(sys.argv)>2 else 2048;MU=int(sys.argv[3]) if len(sys.argv)>3 else 12
os.makedirs(SAL,exist_ok=True)
rng=np.random.default_rng(7);pi=math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
esc=bpy.context.scene;esc.render.engine='CYCLES';esc.cycles.device='CPU'

# ---------- geometría ----------
def suave(x,a,b): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def filete(p,r,n):
    p=[np.array(q,float) for q in p];s=[p[0]]
    for a,b,c in zip(p,p[1:],p[2:]):
        u,v=a-b,c-b;lu,lv=np.linalg.norm(u),np.linalg.norm(v)
        if min(lu,lv)<1e-6: continue
        d=min(r,lu*.45,lv*.45);i,j=b+u/lu*d,b+v/lv*d
        s+=[(1-t)**2*i+2*t*(1-t)*b+t*t*j for t in np.linspace(0,1,n+1)]
    return np.array(s+[p[-1]])
def curva(p,n):
    p=np.array(p,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return CubicSpline(t,p)(np.linspace(0,t[-1],n))
def densa(p,paso):
    s=[p[0]]
    for a,b in zip(p,p[1:]):
        k=max(1,int(np.linalg.norm(b-a)/paso));s+=[a+(b-a)*i/k for i in range(1,k+1)]
    return np.array(s)
def malla(gx,cerrada=True):
    """gx: rejilla (filas, columnas, 3). Las columnas dan la vuelta."""
    f,c,_=gx.shape;i=np.arange((f-1)*c).reshape(f-1,c);j=np.roll(i,-1,1)
    return gx.reshape(-1,3),np.stack([i,i+c,j+c,j],-1).reshape(-1,4)
def torno(p,seg,esc=(1,1)):
    a=np.linspace(0,2*pi,seg,endpoint=False);r=np.maximum(p[:,1:2],1e-5)
    return malla(np.stack([r*np.cos(a)*esc[0],np.repeat(p[:,:1],seg,1),r*np.sin(a)*esc[1]],-1))
def rot(eje,a):
    c,s=math.cos(a),math.sin(a);return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[eje])
class Pieza:
    """Acumula elementos en dos niveles: alto para hornear y bajo para el navegador."""
    def __init__(s,nombre,articula): s.n=nombre;s.o=articula;s.alto=[];s.bajo=[]
    def pon(s,nivel,m,mat,at=(0,0,0),R=None,datos=None):
        v,f=m;v=v if R is None else v@np.array(R).T
        (s.alto if nivel else s.bajo).append((v+np.array(at),f,mat,datos if datos is not None else np.zeros((len(v),3))))
    def torno(s,pts,mat,at=(0,0,0),R=None,esc=(1,1),fil=.02,seg=28,spline=0):
        for nivel in (0,1):
            p=curva(pts,140 if nivel else spline) if spline else filete(pts,fil,7 if nivel else 2)
            if nivel:p=densa(p,.012)
            s.pon(nivel,torno(p,176 if nivel else seg,esc),mat,at,R)
    def bola(s,r,mat,at=(0,0,0),seg=20,esc=(1,1,1),R=None):
        for nivel in (0,1):
            n=70 if nivel else max(8,seg*5//8);t=np.linspace(0,pi,n)
            v,f=torno(np.stack([-np.cos(t),np.sin(t)],-1)*r,140 if nivel else seg);s.pon(nivel,(v*np.array(esc),f),mat,at,R)
    def capsula(s,a,b,r,mat,seg=10,r2=None):
        a,b=np.array(a,float),np.array(b,float);d=b-a;L=np.linalg.norm(d);y=d/L;x=np.cross(y,[0,0,1.]);x=x/np.linalg.norm(x) if np.linalg.norm(x)>1e-3 else np.array([1.,0,0]);R=np.stack([x,y,np.cross(x,y)],1);r2=r2 or r
        for nivel in (0,1):
            t=np.linspace(0,pi/2,14 if nivel else 4)
            p=np.r_[np.stack([-np.cos(t)*r,np.sin(t)*r],-1),np.stack([L+np.sin(t)*r2,np.cos(t)*r2],-1)]
            s.pon(nivel,torno(densa(p,.012) if nivel else p,64 if nivel else seg),mat,a,R)
    def tornillo(s,r,at,R,mat='acero'):
        s.torno([(0,0),(0,r),(r*.45,r*.92),(r*.55,0)],mat,at,R,fil=r*.3,seg=14)
        q=np.array(at)+np.array(R)@np.array([0,r*.52,0]);e=np.array(R)@np.array([r*.62,0,r*.3]);s.capsula(q-e,q+e,r*.13,'goma',6)
Xeje=rot('z',-pi/2)   # el eje del torno pasa a apuntar hacia +x
Zeje=rot('x',pi/2)    # ... hacia el frente
def ruido(p,f,s):
    """Ruido suave barato: suma de senos con fases al azar."""
    g=np.random.default_rng(s);v=0
    for k in range(9): d=g.normal(size=3);d/=np.linalg.norm(d);v=v+np.sin(p@(d*f*g.uniform(.6,1.7))+g.uniform(0,6.28))
    return v/4.2

# ---------- cabeza ----------
def cubo_esfera(n):
    t=np.tan(np.linspace(-pi/4,pi/4,n+1));u,v=np.meshgrid(t,t);o=np.ones_like(u);V=[];F=[]
    for a,b,c in ((o,v,-u),(-o,v,u),(u,o,-v),(u,-o,v),(u,v,o),(-u,v,-o)):
        k=len(V)*(n+1)**2;p=np.stack([a,b,c],-1);V.append((p/np.linalg.norm(p,axis=-1,keepdims=True)).reshape(-1,3))
        i=(np.arange(n)[:,None]*(n+1)+np.arange(n)).ravel()+k;F.append(np.stack([i,i+1,i+n+2,i+n+1],-1))
    return np.concatenate(V),np.concatenate(F)
def dire(az,el): return np.stack([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)],-1)
OJO=dire(.505,.035);OIDO=np.array([1,.03,-.13]);OIDO=OIDO/np.linalg.norm(OIDO)
techo=lambda az:.60+.19*suave(az,.10,.40)-.10*suave(az,.72,.98)
borde=lambda el:.985-.09*suave(el,.25,.62)-.30*suave(-el,.40,.56)+.10*suave(-el,.75,1.1)
corte=lambda z:np.minimum(np.minimum(-.715,-.715-1.7*(z-.06)),-.715+1.9*(z+.50))   # hueco de la nuca, por donde entra el cuello
def cabeza(p,osc=True):
    v,f=cubo_esfera(300);ax=np.abs(v[:,0]);q=np.stack([ax,v[:,1],v[:,2]],-1)
    az=np.arctan2(ax,v[:,2]);el=np.arcsin(np.clip(v[:,1],-1,1))
    a=np.linspace(0,.89,260);e=np.linspace(-1.35,.70,420)
    esq=[(x,y) for x,y in zip(a,techo(a)) if x<borde(y)]+[(borde(y),y) for y in e[::-1] if borde(y)>0 and y<techo(borde(y))]
    esq=np.array(esq);L1=dire(esq[:,0],esq[:,1])
    t=np.linspace(0,2*pi,500);u1=np.cross(OIDO,[0,1,0]);u1/=np.linalg.norm(u1);u2=np.cross(OIDO,u1)
    L2=OIDO*math.cos(.635)+math.sin(.635)*(np.cos(t)[:,None]*u1+np.sin(t)[:,None]*u2)
    t=np.linspace(.66,pi+.42,420);x0=.37;L3=np.stack([np.full_like(t,x0),math.sqrt(1-x0*x0)*np.sin(t),math.sqrt(1-x0*x0)*np.cos(t)],-1)
    fa=np.arctan2(L3[:,0],L3[:,2]);L3=L3[(np.arcsin(L3[:,1])>techo(np.minimum(np.abs(fa),.9)))|(L3[:,2]<0)]
    d1,d2,d3=(cKDTree(L).query(q)[0] for L in (L1,L2,L3))
    cara=(az<borde(el))&(el<techo(az));disco=(q@OIDO)>math.cos(.635)
    d3=np.where(cara|disco,9,d3);d=np.minimum(np.minimum(d1,d2),d3)
    ranura=np.exp(-(d/.0125)**4);filo=np.exp(-((d-.027)/.012)**2)
    dn=v[:,1]-corte(v[:,2]);filo=np.maximum(filo,np.exp(-((dn-.055)/.013)**2)*(np.abs(v[:,2]+.22)<.52)*(v[:,1]<-.45))
    r=1-.030*ranura+.004*filo+.006*cara-.010*disco+.0035*ruido(v,3.2,1)+.0016*ruido(v,9,2)
    # hundido para los ojos y asiento de la turbina
    do=np.linalg.norm(q-OJO,axis=1);r-=.075*(1-suave(do,.225,.262))
    P=v*r[:,None]*np.array([1.02,.985,1.0]);c=corte(P[:,2]);dentro=P[:,1]<c;P[:,1]=np.where(dentro,c+.0,P[:,1])
    osc=np.maximum(ranura,np.where(dentro,1,0));osc=np.maximum(osc,1-suave(do,.225,.262))
    tono=np.where(cara,1.,np.where(disco,.0,np.where(q[:,0]<x0,.62,.35)))
    p.pon(1,(P,f),'casco',datos=np.stack([osc,filo,tono],-1))
def monta(p):
    """Aros de los ojos (los dos) y nada más: la turbina y las lentes son piezas aparte."""
    for s in (1,-1):
        R=rot('y',s*.45)@rot('x',pi/2-.03)
        p.torno([(-.09,.20),(-.09,.292),(.012,.298),(.034,.282),(.036,.252),(.010,.236),(-.09,.232)],'negro',np.array([s*OJO[0]*1.02,OJO[1]*.985,OJO[2]])*.985,R,fil=.012,seg=44)
piezas={}
def nueva(n,o): p=Pieza(n,o);piezas[n]=p;return p
p=nueva('cabeza',(0,5.36,0));cabeza(p);monta(p)
p=nueva('turbina',(.905,5.39,-.12));Rt=np.eye(3)
p.torno([(0,.2),(0,.40),(.075,.392),(.118,.345),(.112,.312),(.05,.292),(.034,.17),(.05,0)],'cobre',(0,0,0),Xeje,fil=.018,seg=48)
p.torno([(.03,.0),(.03,.165),(.10,.150),(.112,.115),(.090,.100),(.088,.082),(.118,.072),(.128,.0)],'cobre',(0,0,0),Xeje,fil=.010,seg=32)
for k in range(10):
    a=2*pi*k/10;c,s=math.cos(a),math.sin(a);p.capsula((.082,.165*c,.165*s),(.090,.298*c,.298*s),.0225,'cobre',7,.031)
    a+=pi/10;c,s=math.cos(a),math.sin(a);p.capsula((.044,.20*c,.20*s),(.044,.265*c,.265*s),.026,'goma',6)
# ---------- cuello, tronco y cadera ----------
p=nueva('cuello',(0,3.95,-.03))
b=[(-.04,0),(-.04,.150)]
for k in range(6): h=.05+k*.093;b+=[(h,.150),(h+.014,.172),(h+.056,.172),(h+.070,.150)]
p.torno(b+[(.64,.150),(.64,0)],'goma',fil=.012,seg=28)
p=nueva('pecho',(0,3.12,0));F=(1,.83)
p.torno([(-.02,0),(-.02,.43),(.03,.475),(.115,.505),(.125,.505)],'grafito',esc=F,fil=.02,seg=48)
p.torno([(.128,.44),(.130,.500),(.150,.522),(.30,.570),(.46,.585),(.58,.560),(.69,.485),(.775,.36),(.815,.25),(.82,.20)],'marfil',esc=F,spline=22,seg=48)
p.torno([(.76,.0),(.77,.300),(.835,.292),(.845,.235),(.90,.225),(.905,0)],'grafito',esc=(1,.92),fil=.014,seg=36)
for s in (1,-1):
    p.torno([(-.05,.10),(-.05,.232),(.045,.226),(.055,.185),(.02,.170),(.02,.0)],'grafito',(s*.525,.545,0),rot('z',-s*pi/2),fil=.014,seg=32)
p.torno([(-.06,.0),(-.06,.128),(.012,.128),(.026,.112),(.022,.094),(-.01,.088),(-.01,0)],'negro',(0,.44,.478),rot('x',pi/2-.12),fil=.008,seg=32)
for s in (1,-1): p.tornillo(.026,(s*.30,.225,.418),rot('y',s*.62)@rot('x',pi/2+.05))
p=nueva('cintura',(0,2.50,0))
for k,(r0,r1) in enumerate(((.415,.45),(.44,.445),(.445,.425))):
    h=k*.205;p.torno([(h+.012,0),(h+.012,r0-.03),(h+.03,r0),(h+.10,(r0+r1)/2+.022),(h+.17,r1),(h+.190,r1-.03),(h+.190,0)],'grafito',esc=F,fil=.03,seg=44)
p.torno([(-.03,0),(-.03,.37),(.64,.37),(.64,0)],'acero',esc=F,fil=.01,seg=32)
p=nueva('cadera',(0,2.22,0))
p.torno([(-.335,.001),(-.325,.12),(-.27,.255),(-.14,.40),(.02,.468),(.16,.482),(.235,.470)],'marfil',esc=(1,.86),spline=18,seg=48)
p.torno([(.228,0),(.228,.476),(.262,.472),(.285,.44),(.29,0)],'grafito',esc=(1,.86),fil=.014,seg=48)
for s in (1,-1): p.torno([(-.05,.10),(-.05,.205),(.05,.198),(.058,.160),(.02,.146),(.02,0)],'grafito',(s*.375,-.115,0),rot('z',-s*(pi/2+.25)),fil=.013,seg=30)
# ---------- brazo (lado +x) ----------
p=nueva('brazo',(.70,3.665,0))
p.bola(.172,'hueso',seg=26);p.torno([(.09,0),(.09,.128),(.158,.122),(.170,.098),(.158,.080),(.158,0)],'bronce',(0,0,0),Xeje,fil=.012,seg=28);p.tornillo(.052,(.156,0,0),Xeje)
p.torno([(-.10,0),(-.10,.098),(-.15,.098),(-.165,.080),(-.36,.080),(-.375,.092),(-.41,.092),(-.42,.058),(-.70,.058),(-.70,0)],'acero',fil=.012,seg=20)
p=nueva('antebrazo',(.70,2.945,0));E=(1,.93)
p.bola(.132,'hueso',seg=22);p.torno([(.045,.0),(.045,.075),(.128,.070),(.136,.052),(.136,0)],'bronce',(0,0,0),Xeje,fil=.01,seg=20);p.tornillo(.034,(.130,0,0),Xeje)
p.torno([(-.10,.06),(-.105,.112),(-.17,.118),(-.18,.10)],'grafito',esc=E,fil=.01,seg=30)
p.torno([(-.165,.085),(-.175,.116),(-.27,.172),(-.42,.222),(-.56,.250),(-.645,.258)],'marfil',esc=E,spline=12,seg=34)
p.torno([(-.640,.235),(-.655,.250),(-.668,.268),(-.76,.270),(-.86,.256),(-.905,.238),(-.912,.212),(-.86,.200),(-.80,.0)],'turquesa',esc=E,fil=.016,seg=34)
p=nueva('mano',(.70,2.09,0))
p.torno([(.08,0),(.08,.105),(-.02,.112),(-.05,.10),(-.05,0)],'grafito',fil=.015,seg=22);p.bola(.125,'hueso',(0,-.105,0),20,(1,1.02,.80))
DX=(-.082,0,.082)
for x in DX: p.bola(.043,'bronce',(x,-.205,.012),12)
p.bola(.045,'bronce',(-.105,-.105,.055),12)
p=nueva('falange',(.70,1.885,.012))
for x in DX: p.capsula((x,-.030,0),(x*1.12,-.118,.022),.036,'hueso',10,.034);p.bola(.037,'bronce',(x*1.15,-.150,.030),12)
p=nueva('yema',(.70,1.735,.042))
for x in DX: p.capsula((x*1.15,-.022,.003),(x*1.18,-.098,.026),.034,'hueso',10,.030)
p=nueva('pulgar',(.595,1.985,.055));p.capsula((-.018,-.018,.012),(-.062,-.088,.052),.036,'hueso',10,.034);p.capsula((-.070,-.118,.068),(-.062,-.178,.092),.034,'hueso',10,.030)
# ---------- pierna (lado +x) ----------
p=nueva('muslo',(.40,2.09,0))
p.bola(.158,'hueso',seg=24);p.torno([(-.09,0),(-.09,.100),(-.14,.100),(-.155,.084),(-.34,.084),(-.355,.098),(-.40,.098),(-.41,.064),(-.68,.064),(-.68,0)],'acero',fil=.012,seg=20)
p=nueva('espinilla',(.40,1.41,0));E=(1,.98)
p.bola(.150,'hueso',seg=24)
for s in (1,-1): p.torno([(.05,.0),(.05,.088),(.142,.080),(.152,.060),(.152,0)],'bronce',(0,0,0),rot('z',-s*pi/2),fil=.01,seg=22);p.tornillo(.038,(s*.147,0,0),rot('z',-s*pi/2))
p.torno([(-.11,.07),(-.115,.128),(-.19,.136),(-.20,.115)],'grafito',esc=E,fil=.01,seg=32)
p.torno([(-.185,.10),(-.195,.134),(-.30,.196),(-.46,.250),(-.60,.284),(-.665,.294)],'marfil',esc=E,spline=12,seg=38)
p.torno([(-.660,.27),(-.675,.286),(-.688,.305),(-.78,.310),(-.875,.302),(-.915,.280),(-.918,.25),(-.86,.235),(-.82,0)],'turquesa',esc=E,fil=.016,seg=38)
def bota(p):
    n,c=420,420;t=np.linspace(0,1,n)[:,None];z=-.315+.93*(.5-.5*np.cos(pi*t));a=np.linspace(0,2*pi,c,endpoint=False)[None]
    k=np.sqrt(np.clip(1-np.abs((z-.02)/np.where(z<.02,.336,.596))**np.where(z<.02,2.6,2.2),0,1))
    w=k*(.292-.05*suave(z,.15,.6));h=k*(.40-.235*suave(z,.02,.50))
    ca,sa=np.cos(a),np.sin(a);x=w*np.sign(ca)*np.abs(ca)**.82;y=np.where(sa>0,h*np.abs(sa)**.88,-.045*np.abs(sa)**.35*np.minimum(1,k*1.6));z=np.repeat(z,c,1)
    g=0;osc=0;filo=0
    for m,b in ((.12,.55),(.315,.42),(.475,.30)):
        d=(z+b*y)-m;g=g+.030*(1-suave(d,-.010,.006));osc=np.maximum(osc,np.exp(-((d-.008)/.010)**2));filo=np.maximum(filo,np.exp(-((d+.022)/.012)**2))
    suela=np.exp(-((y-.035)/.010)**2);osc=np.maximum(osc,suela*.9);g=g-.02*suela
    f=1+(g-.045);P=np.stack([x*f,np.where(y>0,y*f,y),.05+(z-.05)*(1+(g-.045)*.4)],-1)
    v,q=malla(P);p.pon(1,(v,q),'turquesa',datos=np.stack([osc*np.ones_like(x),filo*np.ones_like(x),np.zeros_like(x)],-1).reshape(-1,3))
p=nueva('pie',(.40,.50,0));bota(p);v,f,m,d=p.alto[0];p.alto[0]=(v+np.array([0,-.455,.03]),f,m,d)
p.torno([(-.13,.0),(-.13,.215),(-.03,.205),(-.01,.165),(.05,.150),(.05,0)],'grafito',(0,0,0),fil=.014,seg=28)

# ---------- materiales ----------
def material(n,pintura,metal,rug,mt,gasto,tinte=None,sucio=1.):
    """Pintura gastada: se descascara en los filos, se mancha en los huecos y deja ver el metal."""
    m=bpy.data.materials.new(n);m.use_nodes=True;T=m.node_tree;N=T.nodes;N.clear();L=T.links.new
    def nd(t,**k):
        x=N.new(t)
        for a,b in k.items(): setattr(x,a,b)
        return x
    def op(o,a,b=0.,c=None,clamp=False):
        x=nd('ShaderNodeMath',operation=o,use_clamp=clamp)
        for i,q in enumerate((a,b,c)):
            if q is None: continue
            if hasattr(q,'links'): L(q,x.inputs[i])
            else: x.inputs[i].default_value=q
        return x.outputs[0]
    def paso(x,a,b):
        r=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L(x,r.inputs[0]);r.inputs[1].default_value=a;r.inputs[2].default_value=b;return r.outputs[0]
    def mez(t,a,b):
        x=nd('ShaderNodeMix',data_type='RGBA');L(t,x.inputs[0])
        for i,q in ((6,a),(7,b)):
            if hasattr(q,'links'): L(q,x.inputs[i])
            else: x.inputs[i].default_value=(*q,1)
        return x.outputs[2]
    co=nd('ShaderNodeNewGeometry')
    def rui(f,det=6,ru=.6,estira=None,dis=0):
        x=nd('ShaderNodeTexNoise');x.inputs['Scale'].default_value=f;x.inputs['Detail'].default_value=det;x.inputs['Roughness'].default_value=ru;x.inputs['Distortion'].default_value=dis
        if estira: mp=nd('ShaderNodeMapping');mp.inputs['Scale'].default_value=estira;mp.inputs['Rotation'].default_value=(.4,.7,.2);L(co.outputs['Position'],mp.inputs[0]);L(mp.outputs[0],x.inputs['Vector'])
        else: L(co.outputs['Position'],x.inputs['Vector'])
        return x.outputs[0]
    at=nd('ShaderNodeAttribute',attribute_name='datos');s=nd('ShaderNodeSeparateColor');L(at.outputs['Color'],s.inputs[0]);osc,filo,tono=s.outputs
    ao=nd('ShaderNodeAmbientOcclusion',samples=6);ao.inputs['Distance'].default_value=.22;ao=ao.outputs['AO']
    bv=nd('ShaderNodeBevel',samples=4);bv.inputs['Radius'].default_value=.022
    dt=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT');L(bv.outputs[0],dt.inputs[0]);L(co.outputs['Normal'],dt.inputs[1])
    canto=op('MULTIPLY',paso(op('SUBTRACT',1.,dt.outputs['Value']),.0015,.05),paso(ao,.55,.85))
    n1,n2,n3,n4=rui(2.1,8,.62),rui(9,9,.72,dis=.4),rui(46,6,.7),rui(5.5,10,.78,dis=.9)
    ray=op('MULTIPLY',paso(rui(6,5,.6,(1,17,3)),.655,.70),paso(n1,.46,.62));ray2=op('MULTIPLY',paso(rui(7,5,.6,(13,1.2,2)),.665,.705),paso(n4,.45,.6))
    rayas=op('MAXIMUM',ray,ray2)
    # descascarado: filos + manchas + rayas
    q=op('ADD',op('MULTIPLY',canto,.34),op('ADD',op('MULTIPLY',n2,.62),op('MULTIPLY',n3,.38)))
    des=op('MAXIMUM',paso(op('ADD',q,op('MULTIPLY',n4,.22)),.715-.05*gasto,.765-.05*gasto),op('MULTIPLY',rayas,.75*min(1,gasto)))
    des=op('MULTIPLY',des,op('SUBTRACT',1.,osc))
    mugre=op('MULTIPLY',op('SUBTRACT',1.,paso(ao,.30,.97)),op('ADD',.55,op('MULTIPLY',n2,.9)),clamp=True)
    velo=op('MULTIPLY',paso(op('ADD',op('MULTIPLY',n4,.6),op('MULTIPLY',n1,.4)),.40,.62),.60*sucio)
    base=tuple(pintura)
    if tinte: base=mez(tono,tinte,pintura)
    c=mez(op('MULTIPLY',paso(n1,.35,.68),.55),base,tuple(x*.80 for x in pintura) if not tinte else tuple(a*.5+b*.5 for a,b in zip(tinte,pintura)))
    c=mez(velo,c,(.17,.135,.095) if sucio>=1 else tuple(x*.55 for x in pintura));c=mez(des,c,metal);c=mez(op('MULTIPLY',filo,.55 if tinte or n=='turquesa' else 0.),c,(.42,.29,.13) if tinte else tuple(metal))
    c=mez(op('MULTIPLY',mugre,.85*min(1,sucio)),c,(.035,.028,.022));c=mez(op('MULTIPLY',osc,.92),c,(.012,.012,.013))
    ru=op('ADD',rug,op('MULTIPLY',op('SUBTRACT',n2,.5),.42));ru=op('ADD',ru,op('MULTIPLY',velo,.35));ru=op('ADD',ru,op('MULTIPLY',mugre,.3));ru=op('SUBTRACT',ru,op('MULTIPLY',des,.10 if mt<.5 else -.12));ru=op('ADD',ru,op('MULTIPLY',osc,.3))
    ru=op('MINIMUM',op('MAXIMUM',ru,.14),.95)
    me=op('ADD',op('MULTIPLY',op('SUBTRACT',1.,des),mt),op('MULTIPLY',des,.92));me=op('MULTIPLY',me,op('SUBTRACT',1.,op('MULTIPLY',op('MAXIMUM',velo,osc),.8)))
    orm=nd('ShaderNodeCombineColor')
    for i,v in enumerate((op('MULTIPLY',ao,op('SUBTRACT',1.,op('MULTIPLY',osc,.6))),ru,me)): L(v,orm.inputs[i])
    alt=op('SUBTRACT',op('ADD',op('MULTIPLY',n3,.10),op('MULTIPLY',n2,.10)),op('MULTIPLY',des,.30))
    bu=nd('ShaderNodeBump');bu.inputs['Strength'].default_value=.55;bu.inputs['Distance'].default_value=.010;L(alt,bu.inputs['Height'])
    df=nd('ShaderNodeBsdfDiffuse');L(bu.outputs[0],df.inputs['Normal']);em=nd('ShaderNodeEmission',name='emi');sal=nd('ShaderNodeOutputMaterial')
    img=nd('ShaderNodeTexImage',name='destino');N.active=img
    def modo(k):
        if k=='normal': L(df.outputs[0],sal.inputs[0])
        else: L(c if k=='color' else orm.outputs[0],em.inputs[0]);L(em.outputs[0],sal.inputs[0])
    return m,modo,img
MARFIL=(.64,.595,.50)
MAT={k:material(k,*v) for k,v in {
 'casco':((.50,.505,.475),(.30,.285,.26),.40,.10,1.0,(.66,.60,.49)),
 'marfil':(MARFIL,(.26,.24,.215),.44,.05,1.05),
 'turquesa':((.018,.112,.115),(.36,.355,.33),.42,.25,1.35),
 'grafito':((.040,.041,.043),(.25,.235,.21),.36,.80,.95),
 'acero':((.13,.128,.122),(.42,.40,.37),.30,.95,.8),
 'bronce':((.40,.255,.125),(.62,.45,.25),.32,.95,.9),
 'cobre':((.62,.285,.165),(.80,.47,.32),.20,1.,.55,None,.55),
 'hueso':((.44,.365,.225),(.42,.33,.21),.40,.45,.9),
 'goma':((.022,.022,.023),(.13,.125,.115),.50,.55,.7),
 'negro':((.012,.013,.014),(.30,.29,.27),.28,.75,.7)}.items()}
# ---------- a Blender ----------
def objeto(nombre,elementos,despl,parte):
    V=[];F=[];M=[];D=[];n=0
    for v,f,m,d in elementos: V.append(v);F.append(f+n);M+=[list(MAT).index(m)]*len(f);D.append(d);n+=len(v)
    V=np.concatenate(V)+np.array(despl);F=np.concatenate(F);D=np.concatenate(D);V=np.stack([V[:,0],-V[:,2],V[:,1]],-1)
    me=bpy.data.meshes.new(nombre);me.vertices.add(len(V));me.vertices.foreach_set('co',V.astype('f').ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.astype('i').ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,'i'));me.polygons.foreach_set('material_index',np.array(M,'i'));me.update(calc_edges=True)
    a=me.color_attributes.new('datos','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[D,np.ones(len(D))].astype('f').ravel())
    a=me.attributes.new('parte','INT','FACE');a.data.foreach_set('value',np.full(len(F),parte,'i'))
    for m in MAT.values(): me.materials.append(m[0])
    o=bpy.data.objects.new(nombre,me);esc.collection.objects.link(o)
    import bmesh;b=bmesh.new();b.from_mesh(me);bmesh.ops.remove_doubles(b,verts=b.verts,dist=2e-5);bmesh.ops.dissolve_degenerate(b,edges=b.edges,dist=1e-6);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));return o
def activa(o,otros=()):
    bpy.ops.object.select_all(action='DESELECT')
    for x in (*otros,o): x.select_set(True)
    bpy.context.view_layer.objects.active=o
def hornea(nombre,partes,tam):
    altos=[];bajos=[]
    for k,n in enumerate(partes):
        P=piezas[n];d=(k*5,0,0);denso=[e for e in P.alto if len(e[0])>90000];altos.append(objeto('A_'+n,P.alto,d,k))
        if P.bajo: bajos.append(objeto('B_'+n,P.bajo,d,k))
        for e in denso:
            o=objeto('D_'+n,[e],d,k);m=o.modifiers.new('d','DECIMATE');m.ratio={'cabeza':13000,'pie':2600}[n]/(2*len(e[1]));m.use_collapse_triangulate=True;activa(o);bpy.ops.object.modifier_apply(modifier='d');bajos.append(o)
    activa(bajos[0],bajos);bpy.ops.object.join();B=bpy.context.object
    activa(B);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(62),island_margin=.003,area_weight=.3)
    bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(margin=.0035,rotate=True);bpy.ops.object.mode_set(mode='OBJECT')
    lim=bpy.data.materials.new('limpio_'+nombre);lim.use_nodes=True;ti=lim.node_tree.nodes.new('ShaderNodeTexImage');lim.node_tree.nodes.active=ti
    B.data.materials.clear();B.data.materials.append(lim);B.data.polygons.foreach_set('material_index',np.zeros(len(B.data.polygons),'i'))
    hora(nombre,'triángulos',sum(len(p.vertices)-2 for p in B.data.polygons))
    b=esc.render.bake;b.use_selected_to_active=True;b.cage_extrusion=.035;b.max_ray_distance=.09;b.margin=12
    for modo,mu in (('color',MU),('orm',MU),('normal',max(2,MU//2))):
        im=bpy.data.images.new(nombre+'_'+modo,tam,tam,float_buffer=True,alpha=False);im.colorspace_settings.name='Non-Color';ti.image=im
        for m in MAT.values(): m[1](modo)
        esc.cycles.samples=mu;activa(B,altos);bpy.ops.object.bake(type='NORMAL' if modo=='normal' else 'EMIT',normal_space='TANGENT')
        px=np.empty(tam*tam*4,'f');im.pixels.foreach_get(px);px=px.reshape(tam,tam,4)[::-1,:,:3]
        if modo=='color': px=np.where(px<=.0031308,px*12.92,1.055*np.maximum(px,1e-6)**(1/2.4)-.055)
        from PIL import Image
        i=Image.fromarray((np.clip(px,0,1)*255+.5).astype('u1'));i.save(f'{SAL}/{nombre}_{modo}.png');hora(nombre,modo)
    for o in altos: bpy.data.objects.remove(o)
    # separar por pieza y devolver cada una a su articulación
    me=B.data;par=np.empty(len(me.polygons),'i');me.attributes['parte'].data.foreach_get('value',par);me.attributes.remove(me.attributes['parte']);me.color_attributes.remove(me.color_attributes['datos'])
    import bmesh
    for k,n in enumerate(partes):
        b=bmesh.new();b.from_mesh(me);b.faces.ensure_lookup_table();bmesh.ops.delete(b,geom=[f for f in b.faces if par[f.index]!=k],context='FACES');bmesh.ops.translate(b,verts=b.verts,vec=(-k*5,0,0))
        q=bpy.data.meshes.new(n);b.to_mesh(q);b.free();o=bpy.data.objects.new(n,q);esc.collection.objects.link(o);x,y,z=piezas[n].o;o.location=(x,-z,y);q.materials.clear();q.materials.append(lim)
    bpy.data.objects.remove(B)
CUERPO=[n for n in piezas if n not in('cabeza','turbina')]
hornea('cabeza',['cabeza','turbina'],TAM);hornea('cuerpo',CUERPO,TAM)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=SAL+'/robot_bruto.glb',export_format='GLB',export_materials='PLACEHOLDER',export_normals=True,export_tangents=False,export_yup=True,use_selection=True)
json.dump({n:p.o for n,p in piezas.items()},open(SAL+'/articulaciones.json','w'));print('listo')
