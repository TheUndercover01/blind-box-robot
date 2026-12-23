#!/bin/bash
# downloads the Franka Panda model from MuJoCo Menagerie (Google DeepMind, Apache 2.0) into results/code/panda
set -e; cd "$(dirname "$0")"; t=$(mktemp -d); git clone -q --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie "$t/m"; cd "$t/m"; git sparse-checkout set franka_emika_panda; git checkout -q 0b8773a; cd - >/dev/null; mkdir -p results/code/panda; cp -r "$t/m/franka_emika_panda/." results/code/panda/; echo ok
