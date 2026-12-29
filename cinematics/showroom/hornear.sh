#!/bin/sh
# Hornea los mapas de luz, uno tras otro. En 4 núcleos: unos 3 minutos cada suelo y 10 cada casa.
#   hornear.sh <carpeta de trabajo> ["dia casa" "noche casa" ...]      sin lista, los cuatro
set -e; cd "$(dirname "$0")"; t=$1; shift; [ $# -gt 0 ] || set -- "dia suelo" "noche suelo" "dia casa" "noche casa"
for m in "$@"; do c=${m% *}; p=${m#* }; [ $p = casa ] && n=96 || n=40; echo "$(date +%T) $c $p"; python3 isla.py hornear $c $p 2048 $n "$t/$c-$p.npy" 2>&1 | grep -i "horneado\|error:"; done; echo "$(date +%T) listo"
