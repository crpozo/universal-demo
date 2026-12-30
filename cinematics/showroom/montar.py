"""Monta las tomas de grabar.js para la web: video H.264 de 1280x720, imagen final y las esquinas de la pantalla.
  montar.py <carpeta de tomas> [destino]      destino por defecto: cinematics/exports/recorrido"""
import sys, os, json, glob, subprocess
T = sys.argv[1]; D = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'exports', 'recorrido'); os.makedirs(D, exist_ok=True); r = {}
X264 = ['-an', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-g', '48', '-movflags', '+faststart', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
F = lambda *a: subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)
for t in ('portada', 'entrada', '2', '3', '4', '5', '6', 'final'):
    c = sorted(glob.glob(f'{T}/{t}/*.jpg'))
    if not c or not os.path.exists(f'{T}/{t}.json'): print('falta', t); continue
    v = 'scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p'; e = ['-framerate', '24', '-i', f'{T}/{t}/%04d.jpg']
    if t == 'portada': n = len(c) - 24; F(*e, '-filter_complex', f'[0]split[a][b];[a]trim=start_frame=24,setpts=PTS-STARTPTS[x];[b]trim=end_frame=24,setpts=PTS-STARTPTS[y];[x][y]xfade=transition=fade:duration=1:offset={n / 24 - 1},{v}', *X264, '-crf', '22', f'{D}/{t}.mp4')   # el final se funde con el comienzo: bucle sin salto
    else: F(*e, '-vf', v, *X264, '-crf', '23', '-maxrate', '4M', '-bufsize', '6M', f'{D}/{t}.mp4')
    if os.path.exists(f'{T}/{t}-mascara.png'): F('-i', f'{T}/{t}-mascara.png', '-vf', 'scale=1280:720:flags=area', '-lossless', '1', f'{D}/{t}-mascara.webp')
    F('-i', c[24] if t == 'portada' else c[-1], '-quality', '84', f'{D}/{t}.webp'); d = json.load(open(f'{T}/{t}.json')); r[t] = {'pantalla': d['pantalla']} if t not in ('portada', 'final') else {}
    print(t, len(c), 'cuadros', os.path.getsize(f'{D}/{t}.mp4') // 1024, 'KB +', os.path.getsize(f'{D}/{t}.webp') // 1024, 'KB')
json.dump(r, open(f'{D}/recorrido.json', 'w'))
