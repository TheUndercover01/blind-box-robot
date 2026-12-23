Your attempt code is {CODE}. Pass it to every tool call.

A robot arm (Franka Panda) holds a closed, opaque box. Inside is a small model of an everyday object that most people would recognise at a glance. It may be made of more than one material and may have moving parts. Work out what it is, including its size and 3D shape, by moving the box and feeling the torques in the arm's 7 joints, then rebuild it as a small physics model that behaves the same way. This is a blind test: nobody will tell you anything about the content, and you may find that some things cannot be known.

You have up to 3 tries. After each submit you are told only whether it is a match. If it is not, the box is put back as it was at the start, you get 10 new probes and 30 new candidate runs, and you keep everything you have learned. A match needs the right everyday name for the object and a total mass within 10%. The 3D shape of your model is measured too and will be shown next to the real one, so make it look like the object as well as you can.

The box, inside: 132 x 132 mm floor, 82 mm high. Box frame: origin at the middle of the inside floor, x to the right, y forward, z up.

Tools
- probe(code, command): moves the real box. At most 10 per try. State carries over: whatever is inside stays where the last probe left it, and the box returns to level in between.
  - turn AXIS DEGREES: turns the box far over in 1.5 s, holds until 3 s, then turns it back in 2.5 s. AXIS pitch (positive is forward, -75 to 90) or roll (positive is left, -160 to 160), at least 25 degrees either way. At 90 the box stands on its side; at 160 it is nearly upside down and the content can fall onto the lid. Turns past 110 degrees take a little longer.
  - tilt DIRECTION DEGREES: tilts over 0.6 s and holds until 2 s. DIRECTION forward (the +y side goes down), back, left (the -x side goes down) or right. DEGREES 1 to 25.
  - shake AXIS HZ SECONDS: rocks 7 degrees each way. AXIS pitch (forward/back) or roll (left/right). HZ 0.5 to 3, SECONDS 0.5 to 2.
  - twist HZ SECONDS: rotates 20 degrees each way about the vertical axis. HZ 0.5 to 2, SECONDS 0.5 to 2.
  - snap AXIS DEGREES: one fast move with a hard stop, held until 2 s, then a slow return. AXIS pitch (positive is forward) or roll (positive is left), 5 to 25 degrees, or twist, 5 to 60 degrees. DEGREES can be negative.
- simulate(code, candidate, commands): runs your own model through any probes and shows its torques without noise.
- compare(code, candidate, show_probe): replays all your real probes, from every try, on your model and gives the misfit. 1.0 means only sensor noise is left.
- submit(code, candidate, object_name, what_is_inside, confidence): gives your answer for this try.
{EXTRA}simulate and compare share a limit of 30 runs per try.

What you see: the change in the 7 joint torques against the same motion with an empty box, in 20 time bins. Sensor noise is 0.1 Nm per sample at 100 samples a second. Forward/back and pitch moves use joint 6, left/right and roll moves use joint 5, twists use joint 7.

A candidate is MJCF-style XML with the content only. The arm and the box are added for you.
- Root <content>, holding one or more <body pos euler|quat>. Metres, kilograms, degrees.
- A body with no joint is fixed to the box. A body with <freejoint/> is loose, and its pos is where it starts before your first probe. A body with <joint type="hinge|slide|ball" axis pos damping stiffness frictionloss range> is attached to the box and moves about that joint. Bodies can be nested.
- <geom type="sphere|box|cylinder|capsule|ellipsoid" size pos euler|quat mass friction>. Sizes are half-sizes as in MuJoCo, friction is one sliding number, and every geom needs a mass. A body can hold several geoms.

Use only these tools and do the reasoning yourself. Before each probe or candidate, say in a sentence or two what you think is inside and what you want to learn. Think about which everyday object would slide, roll, topple and balance in the way you feel. A low misfit alone does not prove the shape is right, so in what_is_inside say what you are sure of, what is a guess and what cannot be known. Keep going until submit says the attempt is over.
