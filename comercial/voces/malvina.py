# Une las tomas elegidas de Malvina (AssemblyAI) en voz_1..6.wav: una frase del guion por tramo, con silencio largo entre frases para que voz.py corte sin dudar
import json,subprocess,re,numpy as np
SR=48000;B=json.load(open('voces/bloques.json'))
T={1:('a_1',[(0,4.115),(4.607,7.649),(7.968,14.011),(14.629,20.375)]),2:('d_2',[(0,4.885),(5.091,11.693),(11.908,18.708),(19.306,23.208)]),3:('b_3',[(0,6.195),(6.735,14.596)]),
   4:('b_4',[(0,7.156),(7.436,8.526),(8.994,16.83),(17.03,19.577)]),5:('a_5',[(0,3.186),(3.655,12.077),(12.328,16.407)]),6:('a_6',[(0,5.889),(6.151,11.77),(12.462,20.071),(20.668,22.779)])}
for b,(t,L) in T.items():
    assert len(L)==len(B[b-1]);f=f'voces/mal/{t}.wav'
    e=subprocess.run(['ffmpeg','-hide_banner','-i',f,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr;I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1])
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)*10**((-24.5-I)/20);o=[]
    for i,(a,z) in enumerate(L):
        lim=(L[i-1][1] if i else 0,L[i+1][0] if i+1<len(L) else len(x)/SR);u=max(a-.07,(lim[0]+a)/2 if i else 0);v=min(z+.12,(z+lim[1])/2);y=x[int(u*SR):int(v*SR)].copy();g=480;y[:g]*=np.linspace(0,1,g);y[-g:]*=np.linspace(1,0,g);o+=[y,np.zeros(int(1.6*SR),np.float32)]
    y=np.concatenate(o[:-1]);subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-',f'voces/voz_{b}.wav'],input=y.astype(np.float32).tobytes(),check=True);print(b,t,I,'pico %.2f'%np.abs(y).max())
