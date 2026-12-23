#!/bin/bash
# quick low-quality render of video 2
cd "$(dirname "$0")"
{ for a in 0 70 140 210; do echo "a .5 2 6 $a:$((a==210?275:a+70))"; done; for s in t b; do for a in 0 125 250; do echo "$s .55 2 6 $a:$((a+125))"; done; done; echo "c .5 2 6"; echo "z .5 2 6"; } | xargs -P4 -L1 python movie2.py
