D=/home/user/sim/run7; cd /home/user/sim/b5
for c in GMDU5E JT5Z85 UWD4YM 74J8GX; do /opt/simvenv/bin/python agent.py $D $c claude-opus-5-6 tune > $D/agent_$c.txt 2>&1 & done; wait; echo finished > $D/done
