#!/bin/bash
# baja.sh destino url : descarga una toma y la deja en wav de 48 kHz mono
cd /home/user/universal-demo/cinematics/renders/comercial/voces; curl -sS -m 40 -o "$1.mp3" "$2" && ffmpeg -v error -y -i "$1.mp3" -ar 48000 -ac 1 -c:a pcm_s16le "tomas_$1.wav" && echo "$1 $(ffprobe -v error -show_entries format=duration -of csv=p=0 tomas_$1.wav)"
