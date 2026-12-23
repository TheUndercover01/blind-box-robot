# part.sh A B : redo words and frames A..B of video 2 only
cd "$(dirname "$0")"; a=$1; b=$2; n=$((b-a)); for k in 0 1 2 3; do node ov.js tools $((a+n*k/4)) $((a+n*(k+1)/4)) 1 ov/tools & done; wait
for k in 0 1 2 3; do python - $((a+n*k/4)) $((a+n*(k+1)/4)) <<'P' & done; wait
import sys; sys.path.insert(0,'.'); from comp import *
for i in range(int(sys.argv[1]),int(sys.argv[2])): b=bg('tools',i,not os.path.exists('full2.done')); o=Image.open(f'ov/tools/{i:04d}.png').convert('RGBA'); b.paste(o,(0,0),o); b.save(f'cp/tools/{i:04d}.png',compress_level=1)
P
