# Videos: three things in one box

Code for two videos about the multi-object version of the blind box test. A simulated robot arm holds a closed box. The model gets no camera. It moves the box, reads the force on the arm's joints, and says what is inside.

| Video | Length | What it shows |
|---|---|---|
| 1 | 27.5 s | Three things in the box, and Claude Opus 5.6 says one hammer. Then how it got there: it moves the box, tries ideas and matches what the arm feels |
| 2 | 33 s | Opus and Sonnet on the same boxes: their guesses, how many things each one said, and two score graphs |

## Run it

If you are an agent, do these steps in order and stop where a step says stop.

**1. Get the code.** You need Linux or Windows, Python **3.13** (the Blender package needs that exact version), a graphics card with a recent driver, and about 15 GB of free disk. Blender and ffmpeg come with the Python packages.

```bash
git clone -b claude/multi-object-videos-1798172121 https://github.com/TheUndercover01/blind-box-robot
cd blind-box-robot/videos-multi-object
python3.13 -m venv env
env/bin/pip install -r requirements.txt
```

On Windows use `py -3.13 -m venv env`, then `env\Scripts\pip` and `env\Scripts\python` in place of `env/bin/...`. If `import bpy` fails on a bare Linux machine, run `apt install libxrender1 libxi6 libxkbcommon0 libsm6 libgl1 libegl1`.

**2. Check the graphics card.** This draws 12 small stills of each video.

```bash
env/bin/python make.py all --quality draft --stills 12
```

Look for `using OPTIX`, `using CUDA`, `using HIP`, `using ONEAPI` or `using METAL` in the output. **If it says `using CPU`, stop** and fix the driver, because the full videos would take days. Open `out/1-the-hammer-stills.png` and `out/2-opus-and-sonnet-stills.png` and check that no picture is black or empty.

**3. Make both videos.**

```bash
env/bin/python make.py all
```

This can take hours, so run it in the background and write the output to a log. Finished pictures are kept. If it stops for any reason, run the same command again and it carries on.

**4. Hand over these two files.** Both are 2560 x 1440, 30 frames a second, with sound.

- `out/1-the-hammer-best.mp4` (27.5 seconds)
- `out/2-opus-and-sonnet-best.mp4` (33 seconds)

Report the graphics card it used, how long it took, and any error text in full. Don't change words or numbers to get past an error.

## Options

| Option | Effect |
|---|---|
| `1`, `2` or `all` | which video |
| `--quality draft` | 640 x 360, to check timing and words |
| `--quality good` | 1920 x 1080, quicker |
| `--quality best` | 2560 x 1440, the default |
| `--words` | redraw the words and sound only, and keep the 3D pictures |
| `--stills 12` | one sheet of 12 stills, no video |
| `--jobs 2` | draw two parts at once, if the card has memory to spare |
| `--device cuda` | pick the card type yourself |

## Change it

- `videos.py`: words, timing, camera angles and which guess shows when. Only the parts you change get drawn again.
- `charts.py`: the numbers and layout of the graphs in video 2
- `scene3d.py`: the arm, box, objects, lights and drawing
- `make.py`: the command, the words on screen and joining it all up
- `sound.py`: the sound

## What is in `data/`

Only what the videos need, all from box 2 of the test: the motion of the arm, the box and the objects, the shape and motion of each guess shown, and the forces for the graph in video 1. The full run logs are not here.

## What is true and what is ours

- The arm and the objects replay the recorded test. It is a physics simulation, with no real robot.
- Each guess is the model's own shape, run through the model's own moves. For timing, some moves play in a different order from the test, and some guesses play over a move the model made earlier or later.
- The lines in video 1 are the real force at one joint of the arm and the force each guess would give on the same move, both against an empty box and lightly smoothed. The model also saw sensor noise, which we leave out. "Best match overall" is over all ten moves and all seven joints.
- The graphs in video 2 cover four boxes with ten things in total, one try per box for each model. "Guesses tested" counts each time a model checked a guess against the arm. It leaves out automatic tuning.
- That is too few tries to rank the models. Six of the seven right names were "ball".
- We chose the colours and added the sound. Knocks play when the real objects hit something in the recording.

The Franka arm model is from MuJoCo Menagerie (Apache 2.0, `data/FRANKA-LICENSE.txt`). The Inter font uses the SIL Open Font License (in `fonts/`).
