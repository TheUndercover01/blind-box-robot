cd "$(dirname "$0")"
for s in h1 h2 h3 h4; do python shots.py $s 1.0 1 6; done
for s in c1 c2 c3 c4 t1 t2 g1 g2 all u1 w1 u2 w2 u3 w3; do python shots.py $s .8 1 6; done
