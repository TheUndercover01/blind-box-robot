#!/bin/bash
# full-quality frames, resumable: finished frames are skipped
cd "$(dirname "$0")"; rm -f full.done
{ for a in 0 35 70 105 140 175; do echo "i .8 1 8 $a:$((a+35>205?205:a+35))"; done; echo "e .8 1 8"; for a in 0 120 240 360; do echo "r .85 1 8 $a:$((a==360?481:a+120))"; done; echo "f .85 1 8"; for a in 0 150 300 450; do echo "s .76 1 8 $a:$((a==450?616:a+150))"; done; } | xargs -P4 -L1 bash mq.sh
for s in i r s f e; do echo $s $(ls mv/$s | grep -vc tmp); done; echo ok > full.done
