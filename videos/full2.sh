#!/bin/bash
# waits for video 1's frames (restarting them if they were cut off), then renders video 2; finished frames are skipped
cd "$(dirname "$0")"; while pgrep -f "full.sh" >/dev/null || pgrep -f "movie.py [irsfe] \." >/dev/null; do sleep 20; done
[ -f full.done ] || bash full.sh; rm -f full2.done
{ for a in 0 70 140 210; do echo "a .8 1 8 $a:$((a==210?275:a+70))"; done; for a in 0 95 190 285; do echo "t .85 1 8 $a:$((a==285?375:a+95))"; done; for a in 0 95 190 285; do echo "b .7 1 8 $a:$((a==285?375:a+95))"; done; for a in 0 30 60; do echo "c .8 1 8 $a:$((a+30))"; done; for a in 0 38; do echo "z .8 1 8 $a:$((a==0?38:75))"; done; } | xargs -P4 -L1 sh -c 'python movie2.py "$@" >> mq2.log 2>&1' _
ok=1; for x in a:275 t:375 b:375 c:90 z:75; do s=${x%:*}; n=$(ls mv2/$s | grep -vc tmp); echo $s $n; [ $n = ${x#*:} ] || ok=0; done; [ $ok = 1 ] && echo ok > full2.done
