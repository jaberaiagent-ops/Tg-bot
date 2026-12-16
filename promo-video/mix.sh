#!/bin/bash
# mix.sh <video_in> <vo_dir> <starts "a b c ..."> <music.wav> <out>
V=$1;VO=$2;S=($3);M=$4;O=$5
in="";f="";i=0
for s in "${S[@]}"; do in="$in -i $VO/$((i+1)).mp3"; ms=$(python3 -c "print(int($s*1000))"); f="$f[$((i+1)):a]aresample=48000,aformat=channel_layouts=mono,adelay=${ms}[v$i];"; i=$((i+1)); done
mix=""; for ((k=0;k<i;k++)); do mix="$mix[v$k]"; done
f="$f${mix}amix=inputs=$i:normalize=0,highpass=f=85,lowpass=f=14000,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2.5,deesser=i=0.4,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,aformat=channel_layouts=stereo,asplit=2[voc][sc];"
f="$f[$((i+1)):a]aresample=48000,volume=1.5[mus];[mus][sc]sidechaincompress=threshold=0.02:ratio=12:attack=30:release=350:makeup=1[duck];"
f="$f[duck][voc]amix=inputs=2:normalize=0:weights=1 1.3,alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=9[a]"
ffmpeg -v error -y -i $V $in -i $M -filter_complex "$f" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 320k -ar 48000 -movflags +faststart $O
