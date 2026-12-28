#!/bin/bash
# Maqueta a media resolución, en lotes cortos para no estorbar a las placas: maqueta.sh [cuadros|todo]
cd /home/user/universal-demo; C=cinematics/renders/comercial; PY=/tmp/claude-0/s/268014442079/scratchpad/bl/bin/python; Q="python3 cinematics/shared/cola.py rapido"; L=$C/tmp/maqueta.log; N=$(python3 -c "import json;d=json.load(open('$C/tiempos.json'));print(round(d['duracion']*24))"); : > $L
if [ "$1" != cuadros ]; then D=$((N/24+1)); $Q -n com-graf-m -- nice -n 8 node $C/sacar.cjs movil hojas etiquetas >> $L 2>&1; for a in $(seq 0 40 $D); do $Q -n com-graf-$a -- nice -n 8 node $C/sacar.cjs capa --rango $a $((a+40<D?a+40:N/24)) >> $L 2>&1; done; fi
a=0; while [ $a -lt $N ]; do b=$((a+176)); $Q -n com-maq-$a -- nice -n 8 $PY $C/comercial.py $a $b --escala .5 --cada 2 >> $L 2>&1; a=$b; done
echo "cuadros $(date -u +%H:%M:%S)" >> $L
python3 cinematics/shared/cola.py pesado -p 8 -n com-maq-une -- nice -n 5 $PY $C/montar.py --maqueta >> $L 2>&1; echo "fin $(date -u +%H:%M:%S)" >> $L
