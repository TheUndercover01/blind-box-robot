#!/bin/bash
# final.sh VIDEO NFRAMES OUTNAME
cd "$(dirname "$0")"; v=$1; n=$2; rm -rf ov/$v cp/$v; mkdir -p cp/$v out
for k in 0 1 2; do a=$((n*k/3)); b=$((n*(k+1)/3)); DSF=1.33333334 node ov.js $v $a $b 1 ov/$v & done; wait
python - $v $n $4 <<'P'
import sys; sys.path.insert(0,'.'); from comp import *; from concurrent.futures import ThreadPoolExecutor as X
v,n=sys.argv[1],int(sys.argv[2])
def f(i): b=bg(v,i,len(sys.argv)>3); o=Image.open(f'ov/{v}/{i:04d}.png').convert('RGBA'); b=b.resize((1440,1800),Image.LANCZOS); o=o if o.size==(1440,1800) else o.resize((1440,1800),Image.LANCZOS); b.paste(o,(0,0),o); b.save(f'cp/{v}/{i:04d}.png',compress_level=1)
list(X(4).map(f,range(n)))
P
python $([ $v = movie ] && echo snd2.py || { [ $v = tools ] && echo snd3.py || echo snd.py; }) $v
ffmpeg -y -loglevel error -framerate 30 -i cp/$v/%04d.png -i $v.wav -vf "noise=alls=3:allf=t,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 14 -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k ${5:-} -shortest -movflags +faststart out/$3.mp4; ls -la out/$3.mp4
