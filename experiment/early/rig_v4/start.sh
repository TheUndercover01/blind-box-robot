#!/bin/bash
# usage: start.sh STATE_DIR KIND,KIND,... ATTEMPTS_PER_BOX   (truth server and candidate runner as two separate users)
set -e; D=$1; X=/opt/blind/panda/panda.xml; P=/opt/simvenv/bin/python
for u in btruth bcand; do id $u >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin $u; done
mkdir -p /opt/blind $D/mcp; cp -r /tmp/men/mujoco_menagerie/franka_emika_panda /opt/blind/panda 2>/dev/null || true
install -d -o btruth -m 700 /opt/blind/t $D/truth; install -d -o bcand -m 700 /opt/blind/c $D/cand
install -o btruth -m 400 scene.py probe_snap.py rpc.py score.py shape.py objects.py truthd.py /opt/blind/t; install -o bcand -m 400 scene.py probe_snap.py rpc.py candd.py tune.py /opt/blind/c
cd /; setsid setpriv --reuid=btruth --regid=nogroup --clear-groups $P /opt/blind/t/truthd.py $X $D/truth 8741 $2 $3 >$D/truthd.out 2>&1 & echo $! >$D/pids
cd /; setsid setpriv --reuid=bcand --regid=nogroup --clear-groups $P /opt/blind/c/candd.py $X $D/cand 8742 >$D/candd.out 2>&1 & echo $! >>$D/pids
for i in $(seq 60); do grep -q sha256 $D/truthd.out && break; sleep 1; done; sleep 1; cat $D/truthd.out; cat $D/candd.out
