# Blind box robot

A Franka arm in MuJoCo holds a sealed box. Claude Opus 5.6 has no camera. It can move the box, read the torques on the 7 joints, and build and test its own copy of the content in simulation. Then it says what is inside.

| Object | Answers, in order | Named |
|---|---|---|
| Mug | mug | try 1 |
| Toy car | toy car | try 1 |
| Hammer | hammer | try 1 |
| Dumbbell | bottle, dumbbell | try 2 |
| Frying pan | scissors, frying pan | try 2 |
| Goblet | mug, coffee grinder, hourglass | no |

The weight was within 3% for all six.

**Limits:** everything is simulated, each object was run once, and the model knew it was an everyday object. With no moves at all it guesses "car" first in 6 of 8 checks, so the rolling is the evidence for the car, not the name. A search tool tuned the sizes; the model chose the shapes.

## What is here

- `experiment/rig/`: the final test code. `scene.py` is the arm, box and moves, `objects.py` the hidden objects, `truthd.py` the server that keeps the answer, `blindmcp.py` the tools the model gets, `brief.md` what it is told, `score.py` the scoring. `manifest_code.txt` holds the hashes of the files used in the last runs.
- `experiment/early/`: earlier versions and first tests.
- `results/`: for each object, the moves and torques, the true motion, every model tried, the submitted answers and a log of what it said.
- `videos/`: the code for the two videos. `movie.py` renders video 1 and `movie2.py` video 2 (Blender Cycles), `ov.html` draws the words, `comp.py` joins the layers, `snd2.py` and `snd3.py` make the sound.

## Setup

```
pip install -r requirements.txt
bash get_panda.sh
```

The Franka model comes from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie). The videos also need Node with Playwright, ffmpeg, and the Inter font.

Render one frame of video 2:

```
cd videos && python movie2.py b .5 1 8 60:61
```

Render a full video:

```
cd videos
bash full.sh  && bash final.sh movie 896 video-1
bash full2.sh && bash final.sh tools 815 video-2
```

Run the experiment: `experiment/rig/setup.sh`, then `start.sh`. It creates two system users and writes to `/opt`, so use a throwaway machine or container.

`results/mug/real.xml` and `results/goblet/real.xml` were rebuilt from the recorded motion, because the originals were lost. Replay the recorded motion for these two.
