<h1 align="center">Blind Box Robot</h1>

<p align="center"><b>Can Claude Opus 5.6 identify an object it cannot see, using only the joint torques of a robot arm?</b></p>

<p align="center">
  <img src="assets/video-1.gif" width="800" alt="Claude Opus 5.6 names five of six hidden objects without looking once">
</p>

A simulated Franka Panda holds a sealed box with an everyday object loose inside. Claude Opus 5.6 gets no camera and no list of candidates. It chooses how to move the box, reads the torques on the seven joints, and builds its own MuJoCo model of what it thinks is inside. It then names the object.

**It named 5 of 6 objects within three tries, 3 of them on the first.** Its estimate of the weight was within 3% for all six.

## Results

![Each real object next to the model Claude Opus 5.6 built](assets/results.jpg)

<sub>The real object is on the left of each pair and the submitted model on the right. The colours were added afterwards, because torques carry no colour.</sub>

| Object | Answers, in order | Result | Weight: estimated / real | Moves used |
|---|---|---|---|---|
| Toy car | toy car | Try 1 | 260 / 261 g | 10 |
| Mug | mug | Try 1 | 555 / 555 g | 9 |
| Hammer | hammer | Try 1 | 162 / 166 g | 10 |
| Dumbbell | bottle, dumbbell | Try 2 | 403 / 403 g | 18 |
| Frying pan | scissors, frying pan | Try 2 | 191 / 192 g | 20 |
| Goblet | mug, coffee grinder, hourglass | Missed | 284 / 284 g | 23 |

An answer counts as correct when the everyday name is right and the total mass is within 10%. The model hears only "correct" or "not a match yet".

## How it works

![The three tools: move the box, feel the torques, build and test a copy](assets/tools.jpg)

1. **Move.** The model picks a move: tilt, turn, shake, twist or snap. It gets 10 moves per try.
2. **Feel.** It receives the change in the seven joint torques compared with an empty box, with 0.1 Nm of noise per sample at 100 Hz.
3. **Copy.** It writes a candidate object as MuJoCo XML, replays the same moves on it and gets a misfit score. A score of 1.0 means that only sensor noise is left.

The model chooses the kind of shape. A search tool can then tune the dimensions.

### Example: finding the handle on the mug

![A plain can rolls away, a can with a handle stays put, and the answer is a mug](assets/mug-test.jpg)

The model first tested a plain cylinder. When the box tipped onto its side, the cylinder rolled away, but the real object stayed put. Adding a handle stopped the roll and cut the misfit from 3.9 to 2.1. It answered "mug", which was correct.

### Where it goes wrong

**The dumbbell.** A bottle matched the torques almost perfectly, with a misfit of 1.13, and it was the wrong answer. The model had assumed that the object started out straight. On the second try it worked out that the object was turned by about 30 degrees, and found the dumbbell.

![The real dumbbell, the bottle from try 1 and the dumbbell from try 2](assets/dumbbell.jpg)

**The goblet.** The model measured the weight correctly and felt the object rocking on its side, but never worked out what caused it.

![The real goblet and the three wrong answers: mug, coffee grinder and hourglass](assets/goblet.jpg)

## Limitations

- Everything is simulated, and the model tests its ideas in the same simulator. A real arm would be harder.
- Each object was run once, so these results are an early signal.
- The model was told that the box holds a small everyday object.
- With no moves at all, the model guesses "car" first in 6 of 8 checks. For the toy car, the measured rolling is the evidence, not the name.
- The original files for the mug and goblet were lost, so `real.xml` for those two was rebuilt from the recorded motion.

## Repository

| Path | Contents |
|---|---|
| `experiment/rig/` | Final test code: simulation, hidden objects, truth server, model tools, brief and scoring |
| `experiment/early/` | Earlier versions and first tests |
| `results/` | Per object: moves, torques, true motion, candidate models, submitted answers and reasoning log |
| `videos/` | Code that renders both videos in Blender Cycles from the recorded motion |
| `videos-multi-object/` | Code for two more videos, about boxes with several objects inside. [How to run it](videos-multi-object/README.md) |

## Render the videos on a GPU

This needs Linux, an NVIDIA, AMD or Intel GPU that Blender supports, and **Python 3.13**.

```bash
git clone https://github.com/TheUndercover01/blind-box-robot && cd blind-box-robot
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install --with-deps chromium    # draws the words; --with-deps may ask for sudo

python videos/render.py --test             # one still per shot, to check the GPU works
python videos/render.py                    # both videos, 2560x1440
```

The videos are written to `videos/out/`. Video 1 also replaces the picture at the top of this page (`assets/video-1.gif`) and adds `assets/video-1.mp4`. Commit those two files to publish them here.

| Option | Effect |
|---|---|
| `1` or `2` | Render only that video |
| `--fast` | Quicker and slightly softer |
| `--cpu` | No graphics card. Takes hours |

Finished frames are kept, so a stopped run continues where it left off.

The experiment itself starts with `experiment/rig/setup.sh`, `start.sh` and `agent.py`. The scripts create system users and use fixed paths under `/opt` and `/home/user/sim`, so run them in a disposable container and adjust the paths to match.

## Acknowledgements

The Franka Panda model comes from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie). The simulation uses [MuJoCo](https://mujoco.org) and the videos use [Blender](https://www.blender.org).
