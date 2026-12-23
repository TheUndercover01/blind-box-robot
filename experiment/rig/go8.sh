cd /home/user/sim/b5
for c in PXG6EV 5KDHRW 66D2JD; do /opt/simvenv/bin/python agent.py /home/user/sim/run8 $c claude-opus-5-6 tune > /home/user/sim/run8/agent_$c.txt 2>&1 & done; wait; echo finished > /home/user/sim/run8/done
