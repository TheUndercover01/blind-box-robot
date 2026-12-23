cd "$(dirname "$0")"
for s in h1 h2 h3 h4; do python shots.py $s 1.0 1 6; done
for s in t1 t2 c1 c2 c3 c4 g1 g2; do python shots.py $s .8 1 6; done
