#!/bin/bash
# placa.sh centro|cerca muestras: corre la placa final y la corta si pasa de 7,8 GB. No arranca después de las 19:50 UTC (regla de PLANOS.md).
AQ=$(dirname "$(readlink -f "$0")"); PY=/tmp/claude-0/s/268014442079/scratchpad/bl/bin/python
[ "$(date -u +%H%M)" -gt 1950 ] && { echo "tarde: no se renderiza"; exit 0; }
$PY "$AQ/escena.py" --vista "$1" --modo placa --escala 1 --m "$2" & h=$!; max=0
while kill -0 $h 2>/dev/null; do
  r=$(awk '/VmRSS/{print $2}' /proc/$h/status 2>/dev/null); r=${r:-0}; [ "$r" -gt "$max" ] && max=$r
  [ "$r" -gt 7800000 ] && { echo "pasó de 7,8 GB: se corta"; kill $h; sleep 5; kill -9 $h 2>/dev/null; exit 3; }
  sleep 2
done
wait $h; c=$?; echo "memoria máxima $((max/1024)) MB, código $c"; exit $c
