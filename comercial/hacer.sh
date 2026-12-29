#!/bin/bash
# Un solo comando para toda la película:
#   hacer.sh [toma]              con voces/<toma>_1.wav a <toma>_6.wav (por defecto, voz): entrega/ en 1080p, WhatsApp, Silent y .srt
#   hacer.sh [toma] --maqueta    lo mismo a media resolución: maqueta.mp4 y maqueta_con_texto.mp4
# Corta la voz, recalcula tiempos, dibuja gráficos, hace la música y encola la imagen por tramos. Avance y medidas: hacer.log
set -o pipefail; cd /home/user/universal-demo; C=cinematics/renders/comercial; S=/tmp/claude-0/s/268014442079/scratchpad; PY=$S/bl/bin/python; PV=$S/voz/ve/bin/python; TOMA=voz; MAQ=0; L=$C/hacer.log
for a in "$@"; do [ "$a" = --maqueta ] && MAQ=1 || TOMA=$a; done
exec 9> $C/tmp/hacer.lock; flock -n 9 || { echo 'ya hay otro hacer.sh en marcha'; exit 1; }
for b in 1 2 3 4 5 6; do [ -s $C/voces/${TOMA}_$b.wav ] || { echo "falta voces/${TOMA}_$b.wav"; exit 1; }; done
dice() { echo "[$(date -u +%H:%M:%S)] $*" | tee -a $L; }; Q() { python3 cinematics/shared/cola.py "$@"; }; muere() { dice "SE DETUVO en: $*"; exit 1; }
: > $L; dice "toma $TOMA"; $PV $C/voz.py $TOMA >> $L 2>&1 || muere voz; tail -1 $L; python3 $C/linea.py >> $L 2>&1 || muere tiempos
Q rapido -n com-lectura -- node $C/lectura.cjs 2>&1 | tee -a $L || muere lectura
rm -rf $C/graficos/capa $C/graficos/movil $C/graficos/nota $C/graficos/pedido $C/graficos/factura; Q pesado -p 7 -n com-graficos -- node $C/sacar.cjs >> $L 2>&1 || muere gráficos; dice gráficos
Q pesado -p 7 -n com-sonido -- $PV $C/sonido.py >> $L 2>&1 || muere sonido; dice sonido; tail -2 $L | head -1
if [ $MAQ = 1 ]; then rm -rf $C/cuadros-050; X="--escala .5"; else rm -rf $C/cuadros; X=""; [ -n "$(ls $C/canon 2>/dev/null)" ] || rm -f $C/canon.json; fi
[ $MAQ = 1 ] || { Q pesado -p 7 -n com-hoja -- $PY $C/hoja.py >> $L 2>&1 && dice hoja.jpg; }
python3 - $C <<'P' > $C/tmp/tramos.txt
import json, sys
T = json.load(open(sys.argv[1] + '/tiempos.json')); P = dict(T['planos']); k = [round(P[n] * 24) for n in ('1a', '1c', '2a', '2c', '3a', '4a', '4d', '5a', '5c', '6a', '6c')] + [round(T['duracion'] * 24)]
for a, b in zip(k, k[1:]): print(a, b)
P
while read a b; do Q pesado -p 7 -n com-cuadros-$a -- $PY $C/comercial.py $a $b $X >> $L 2>&1 < /dev/null || muere "cuadros $a a $b"; dice "cuadros $a a $b"; done < $C/tmp/tramos.txt
if [ $MAQ = 1 ]; then Q pesado -p 7 -n com-une -- $PY $C/montar.py --maqueta >> $L 2>&1 || muere montaje; for f in maqueta maqueta_con_texto; do echo "$f: $(ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of csv=p=0 $C/$f.mp4 | tr '\n' ' ')" | tee -a $L; done
else Q pesado -p 7 -n com-une -- $PY $C/montar.py --final >> $L 2>&1 || muere montaje; tail -3 $L; ls -la $C/entrega | tee -a $L; fi
dice listo
