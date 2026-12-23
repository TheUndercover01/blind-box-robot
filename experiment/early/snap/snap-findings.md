# Fast wrist twists and stops: what they add (23 Dec 2026)

**Result:** the new probe works, and it helps with swing length compared with tilts alone. It does not reveal the size of a fixed object, and it does not beat the shakes we already had. Keep all three probe types. Simulation only; no Claude attempt was run.

## The probe
`snap AXIS DEGREES`: fast move, hard stop, hold to 2 s, slow return over 1.4 s. Code: `probe_snap.py`; checks: `test_probe_snap.py`.

| Axis | Joint | Allowed degrees (either sign) | Full move commanded in | Peak reached |
|---|---|---|---|---|
| pitch | 6 | 5 to 25 | 0.32 s | 1.73 rad/s, 13.2 rad/s2 |
| roll | 5 | 5 to 25 | 0.36 s | 1.61 rad/s, 11.2 rad/s2 |
| twist | 7 | 5 to 60 | 0.57 s | 2.34 rad/s, 13.2 rad/s2 |

Franka's published limits on these joints are 2.61 rad/s and 15 (joint 5) or 20 rad/s2 (joints 6 and 7): https://frankarobotics.github.io/docs/robot_specifications.html. Jerk limits were not checked. The simulated arm's own controller softens the stop.

## What it reveals
Three sets of 8 probes, 0.1 Nm noise per sample. All start with the same four 10 degree tilts.
- **Shakes:** plus two 25 degree tilts and two 2.5 Hz shakes (no new probe).
- **Snaps:** plus a pitch, a roll and two twist snaps.
- **Mix:** plus two shakes, one twist snap and one pitch snap.

Difference score: total torque difference divided by noise, for an ideal detector. About 5 is needed to tell two objects apart.

**1. Size of a fixed 300 g block (40 mm wide): no.**

| Compared with | Shakes | Snaps |
|---|---|---|
| 20 mm wide | 0.20 | 0.11 |
| 60 mm wide | 0.34 | 0.19 |

A single twist snap scores 0.11 against the 60 mm block, so it would take about 2,000 repeats. The torque from a small object's own spread is a few thousandths of a Nm.

**2. Pendulum swing length: yes.** Best possible error (1 sigma), with weight, damping and heading also unknown:

| Pendulum | 4 tilts only | Shakes | Snaps | Mix |
|---|---|---|---|---|
| 300 g, 40 mm | 3.4 mm | 0.09 mm | 0.61 mm | 0.09 mm |
| 150 g, 25 mm | 12 mm | 0.86 mm | 3.7 mm | 0.86 mm |
| 500 g, 60 mm | 1.3 mm | 0.09 mm | 0.14 mm | 0.06 mm |

These are theoretical floors. An agent will do worse.

**3. Ball radius: yes, to about 2 mm.** True radius 22 mm. Radius pinned to a wrong value, everything else re-fitted. Lowest score found:

| Pinned radius | Shakes | Snaps | Mix |
|---|---|---|---|
| 22 mm (true) | 0 | 14 | 0 |
| 20 mm | 100 | 39 | 54 |
| 25 mm | 122 | 80 | 64 |

The true-value row shows the search's own error. This uses the whole signal; wall-hit timing was not tested separately.

**4. Rod length: weak.** True rod 115 mm long, 21 mm thick:

| Best shorter, fatter rod | Shakes | Snaps | Mix |
|---|---|---|---|
| True shape (search's own error) | 29 | 26 | 38 |
| about 105 to 115 mm long, 35 to 43 mm thick | 60 | 49 | 59 |
| about 80 to 90 mm long, 39 to 47 mm thick | 90 | 82 | 77 |

Wrong shapes fit about twice as badly as the search's own error, so this is not settled. Snaps did not clearly help.

**5. Hollow or solid ball: probably separable.** Hollow balls of 20 to 25 mm radius scored 85 to 169 against the solid one. Larger hollow balls were not tried here. In the earlier check with free size the best hollow ball fitted fairly well (misfit 1.24), so don't promise this one.

Nothing left the box in 72 runs from random starts (ball and rod).

## For the smoke test
- Offer tilt, shake and snap, and let the agent choose. Don't hint which is best.
- `compare` should report misfit on time-bin averages, per probe and per joint. Over all raw samples, a score of 40 moves misfit only from 1.00 to about 1.07, which an agent would read as a perfect fit. On 20 bins per probe it is about 1.5.
- Report swing length for the pendulum and radius for the ball as extras. Don't score size for anything fixed.
- Keep the pass mark as it is: right motion and mass within 10%, 4 of 6.

## Limits
One ball, one rod, three pendulums, one start position per search. The fitting simulator is identical to the true one, so a real arm would do worse. The scripts are `snap.py` (probe, fixed block, pendulum), `pm.py` (pendulum, other sets) and `loose.py` (ball and rod); they import `ident.py` from the folder above. The ball rows for shakes and snaps came from an earlier version of `loose.py` with more pinned values and the same search settings.
