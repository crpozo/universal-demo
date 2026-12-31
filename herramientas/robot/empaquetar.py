"""Comprime lo que sale de modelar.py y lo deja en la ruta experiencia.
Uso: python empaquetar.py CARPETA   (requiere pillow y node; usa gltfpack con npx)"""
import sys,os,subprocess
from PIL import Image
E=os.path.abspath(sys.argv[1]);D=os.path.dirname(os.path.abspath(__file__))+'/../../src/showroom/experiencia/robot/';os.makedirs(D,exist_ok=True)
for n,q,t in (('cabeza_color',86,1),('cabeza_normal',84,1),('cabeza_orm',80,.5),('cuerpo_color',84,1),('cuerpo_normal',82,1),('cuerpo_orm',78,.5)):
    i=Image.open(f'{E}/{n}.png').convert('RGB')
    if t<1:i=i.resize((round(i.width*t),round(i.height*t)),Image.LANCZOS)
    i.save(D+n+'.webp',quality=q,method=6)
subprocess.run(['npx','--yes','gltfpack@0.24.0','-i',E+'/robot_bruto.glb','-o',D+'robot.glb','-cc','-kn','-kv','-vtf','-vp','15','-vn','10'],check=True)
for f in sorted(os.listdir(D)): print(f,round(os.path.getsize(D+f)/1024),'KB')
