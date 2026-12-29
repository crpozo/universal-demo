#!/bin/bash
# Cuadros a media resolución (24 por segundo) y maqueta con subtítulos. Avance: tmp/tramos.log
cd /home/user/universal-demo; C=cinematics/renders/comercial; PY=/tmp/claude-0/s/268014442079/scratchpad/bl/bin/python; Q="python3 cinematics/shared/cola.py pesado -p 5"; L=$C/tmp/tramos.log; : > $L
for r in "0 460" "460 960" "960 1535" "1535 2070" "2070 2450" "2450 3000" "3000 3350" "3350 3720"; do $Q -n com-m-${r% *} -- $PY $C/comercial.py $r --escala .5 >> $L 2>&1 < /dev/null || { echo "falló $r" >> $L; exit 1; }; done
$Q -n com-m-une -- $PY $C/montar.py --maqueta >> $L 2>&1; echo "fin $? $(date -u +%H:%M:%S)" >> $L
