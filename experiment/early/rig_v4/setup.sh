#!/bin/bash
# Prepare a fresh container for the blind rebuild. Run from this folder.
set -e; mkdir -p /home/user/sim/blind; cp *.py *.sh *.md /home/user/sim/blind/
[ -x /opt/simvenv/bin/python ] || python3 -m venv /opt/simvenv
/opt/simvenv/bin/pip -q install mujoco==4.2.0 numpy 'mcp<2'
if [ ! -d /tmp/men/mujoco_menagerie/franka_emika_panda ]; then mkdir -p /tmp/men; cd /tmp/men; git clone -q --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie; cd mujoco_menagerie; git sparse-checkout set franka_emika_panda; git checkout -q 0b8773a; fi
/opt/simvenv/bin/python -c "import mujoco,mcp; print('ready', mujoco.__version__)"; ls ~/.claude/agents/boxprobe.md
