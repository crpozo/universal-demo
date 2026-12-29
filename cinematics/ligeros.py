"""Genera las copias de 540p para teléfonos. Uso: python3 cinematics/ligeros.py [N]."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def exporta(numero):
    carpeta = Path(__file__).resolve().parent / 'exports'
    original = carpeta / f'obra-{numero:02d}.mp4'
    salida = carpeta / f'obra-{numero:02d}-s.mp4'
    # Codificar desde 1080p, sin modificar la versión de 720p ni el original.
    with TemporaryDirectory(dir=carpeta) as temporal:
        archivo = Path(temporal) / salida.name
        subprocess.run([
            'ffmpeg', '-v', 'error', '-nostdin', '-i', original,
            '-vf', 'scale=960:540:flags=bicubic', '-c:v', 'libx264', '-threads', '3',
            '-preset', 'slow', '-crf', '23', '-maxrate', '1500k', '-bufsize', '1400k',
            '-g', '96', '-x264-params', 'aq-mode=2:aq-strength=0.7:psy-rd=0.65',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', archivo,
        ], check=True)
        archivo.replace(salida)
    print(f'{salida.name}  {salida.stat().st_size / 1e6:.2f} MB', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('obra', type=int, choices=range(1, 7), nargs='?', help='Por defecto, las seis obras.')
    obra = parser.parse_args().obra
    for numero in [obra] if obra else range(1, 7):
        exporta(numero)
