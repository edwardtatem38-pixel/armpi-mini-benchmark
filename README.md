# ArmPi mini: pick, place and stack, from scratch

![The arm picking a block up and carrying it to the Stacking area](media/armpi_stack.gif)

Python code for a **Hiwonder ArmPi mini** robot arm (5 PWM servos, TurboPi HAT,
Raspberry Pi 5), written step by step, from a first "move each joint" test up
to carrying blocks to a stacking area and building a 3-block tower. Every
step was tested on the real arm, filmed, and written up in a project report, so the repository doubles as a
benchmark: each script is a measured, repeatable task.

No vendor demo code or vendor poses are used: every position in this
repository was found by hand on this arm with the jog tools below. The only
vendor numbers used are Hiwonder's published link lengths for the ArmPi mini,
to check the stacking poses with a little geometry (see *Debugging notes*).

## What it does

| Benchmark | Task | Status |
|-----------|------|--------|
| 1 | Pick a block up from the "+" square, lift it, and put it back (`pick_and_place.py`) | ✅ works |
| 2 | Pick a block up and carry it to the Stacking area (`stack_block.py`) | ✅ 5 of 5 clean runs with the low grab |
| 2b | Stack a tower of 3 blocks (`stack_tower.py`) | ✅ works: full 3-block tower filmed, still standing at the end |

Each layer of the tower has its own measured pose (`stack_down`,
`stack_down_1`, `stack_down_2`), found with `jog_pose.py` while holding a block
over the real stack. Layer 2 was first worked out with the geometry below,
then checked and fine-tuned by hand.

## How the code is organised

```
safe_arm.py   toolbox: joint limits, checks, one place that talks to the board
    ^
poses.py      named poses ("reach", "grab", "carry", ...), checked when loaded
    ^
scripts       pick_and_place.py, stack_block.py, stack_tower.py, ...
```

- **Safety first.** Every joint has a tested safe range in `safe_arm.py`.
  Every move is checked against it *before* anything is sent; if any joint in
  a move is out of range, nothing moves at all.
- **Named poses.** Scripts say `poses.go_to("grab")` instead of five numbers,
  so a sequence reads like instructions. Every pose is checked against the
  limits as soon as `poses.py` loads.
- **Dry run.** Every script that moves the arm has `--dry-run`: it swaps in a
  pretend board that prints each command instead of sending it, so a sequence
  can be checked anywhere, even with no arm connected.
- **Exit codes.** The automatic scripts exit with 0 when every step was sent
  and 1 when they stopped early (Ctrl+C or a refused move), so another program
  can tell whether a run worked.

Servo IDs: 1 gripper, 2 wrist, 3 forearm, 4 shoulder, 5 base. PWM 500-2500,
1500 = centre. The arm has PWM servos, so all moves use
`pwm_servo_set_position` (they cannot report their position back).

## Key poses (gripper, wrist, forearm, shoulder, base)

| Pose | Values | Used for |
|------|--------|----------|
| home | 1500, 1500, 1500, 1500, 1500 | start and finish |
| ready | 1650, 1200, 1700, 1600, 1500 | leaning out over the work area |
| reach | 1800, 925, 1600, 2450, 1500 | gripper open, fingers hanging straight down around the block on "+" |
| grab | GRIP, 925, 1600, 2450, 1500 | squeeze the block low down, with most of each finger |
| lift_low | GRIP, 1150, 1875, 1775, 1500 | block lifted half way, arm tucked in |
| carry_low | GRIP, 1150, 1875, 1775, 550 | turned to the Stacking area at that height (`stack_block.py`) |
| tuck | GRIP, 1200, 1700, 1500, 1500 | block held up high, arm tucked in |
| carry | GRIP, 1200, 1700, 1500, 550 | turned to the Stacking area, up high (`stack_tower.py`, clears the tower) |
| stack_down | GRIP, 800, 1650, 2450, 550 | layer 0: block on the table, in the middle of the square (measured) |
| stack_down_1 | GRIP, 700, 1700, 2275, 550 | layer 1: on top of 1 block, wrist angled to line up (measured) |
| stack_down_2 | GRIP, 850, 2075, 1875, 550 | layer 2: on top of 2 blocks (calculated, then measured) |

`GRIP` (in `poses.py`, now 1575) is how hard the gripper squeezes: lower is tighter. The full list, with a
comment on how each pose was found, is in `poses.py`.

## Running it

On the Pi, from this folder. Check first, without moving anything:

    /usr/bin/python stack_block.py --dry-run

Real run (moves the arm: block squarely on the "+", battery switched on,
hand near the power switch, Ctrl+C stops new moves):

    /usr/bin/python stack_block.py

The speed can be changed for testing: `--move-seconds` (default 1.5) and
`--turn-seconds` (default 3.0).

Only one script can use the board at a time, so quit any jog tool first.

## Files, in the order they were built

| File | What it is |
|------|------------|
| `all_joints.py` | first test: moves each joint a little |
| `jog.py` | nudge one joint at a time, to find each joint's safe range |
| `safe_arm.py` | the toolbox: limits, checks, connect/close |
| `test_safe_arm.py` | checks that safe_arm refuses bad moves (no movement) |
| `poses.py` | the named poses |
| `test_poses.py`, `test_ready.py`, `test_reach.py` | step-by-step pose tests |
| `test_grab.py` | first pick-up, one move per Enter press |
| `pick_and_place.py` | Benchmark 1 as one automatic run |
| `stack_block.py` | Benchmark 2: carry a block to the Stacking area |
| `jog_pose.py` | start at a named pose, nudge joints from there, print the values (used to measure the stacking heights) |
| `stack_tower.py` | stack 3 blocks, waiting for a new block on the "+" before each one |
| `check_battery.py` | read the battery voltage (never moves the arm) |
| `turn_power_test.py` | log the battery voltage during every step of the carry turn (`--block`, `--base-only`, `--low`) |
| `hold_test.py` | hold the arm completely still for 30 s and log the voltage (does a joint move with no command?) |
| `jerk_test.py` | four one-joint-at-a-time tests to find what makes the forearm jerk |
| `kinematics.py` | geometry helper: servo values to gripper reach and height (`forward`) and back (`inverse`); never moves the arm |
| `test_kinematics.py` | checks `kinematics.py` against the measured tower layers (no movement) |

## Debugging notes (the interesting part)

Robots fail in the real world, not in the code. Some things this project ran into:

- **Weak, jerky servos: the battery pack was switched off** (twice). The arm
  still moved, powered through the Pi, but weakly: `check_battery.py` showed
  about 4.5 V instead of 7.6 to 8.3 V with the pack on, and in a 30 s hold
  the forearm sagged with no command sent. Now every session starts with a
  battery check.
- **Dragging the block after letting go.** Going straight from "reach" to
  "ready" closed the fingers on the way up and pulled the block off the
  square. Fix: a "rise" pose that lifts clear with the gripper still open.
- **The block falling out during the turn to the Stacking area.**
  `turn_power_test.py` logged the voltage during each step: it dips only about
  0.2 V while holding a block (normal load), and jumps back the moment the
  block falls, which pinpointed *when* it fell. Frame-by-frame video showed
  the block held by its fingertips and swinging when the base starts and
  stops. Fixes: a slower turn (7 s), a stronger grip (`GRIP` 1650 → 1575),
  and carrying the block only half way up, so it has less room to swing.
- **The forearm jumping up during the turn, with no command sent to it.**
  The code sends the same forearm position before and during the turn
  (checked with `--dry-run`), the battery was full (8.3 V), and it still
  happened when the turn sent *only* the base (`turn_power_test.py
  --base-only`). The first guess was the load: with the arm leaning far
  out, the block's weight pushing the forearm servo out of position.
  Tucking the shoulder in while carrying (1600 → 1500 up high, 1875 → 1775
  at half-way height) made it rarer, but it kept coming back.
- **What fixed the forearm jerk: quicker moves.** More
  tests ruled out, one at a time: the battery (`hold_test.py` holding still
  for 30 s at 8.2 V: no movement), the cable (wiggled during a hold: no
  twitch), interference from other servos and the block's weight
  (`jerk_test.py`: no jerk when moving one joint at a time). Hiwonder's own
  examples use quick moves (about 0.2 to 1.5 s), while this code used 3.5 s
  moves and a 7 s turn, and at that speed the forearm jerked in many turns.
  Quicker speeds, 5 runs each:

  | Moves | Turn | Forearm jerks | Drops |
  |-------|------|---------------|-------|
  | 1.5 s | 2 s | 1 of 5 | 2 of 5 |
  | 1.5 s | 3 s | 0 of 5 | 0 of 5 |

  1.5 s moves and a 3 s turn are now the defaults in `stack_block.py`.
- **The block spinning in the gripper: a grab that was too high.** The old
  grab pinched the block near its top with the fingertips, at an angle, so
  it pivoted between them. Squeezing harder did not help: even with the
  gripper closed far past the block, it still spun. The fix was the grab
  position. The safe limits were widened (forearm and shoulder to 2450,
  gripper to 700) and a new low reach was found with `jog_pose.py`: the
  shoulder leans further out and the forearm stays straighter, so the
  fingers hang straight down and hold the block low, with most of each
  finger. The placing poses were then matched to it (with the old ones, the
  low-held block was let go in mid-air and fell). Result: 5 of 5 clean runs
  at the default speed.
- **The tower leaning out of line: each layer reached a different
  distance.** Layer 0 was a copy of the grab pose, turned to the Stacking
  area. Photos showed block 1 landing half a block further from the base
  than block 2, and video showed block 3 placed *beside* the tower. To see
  why, the joint values were turned into a gripper position with simple
  geometry, using Hiwonder's link lengths for the ArmPi mini (8.8, 5.8, 6.2
  and 9.5 cm) and about 11 PWM steps per degree:

  | Pose | Reach from the base |
  |------|---------------------|
  | old layer 0 (grab, turned) | 17.2 cm |
  | layer 1 (measured) | 14.9 cm |
  | old layer 2 | 18.4 cm |

  Layer 0 was re-measured to reach 14.8 cm. The geometry then said the two
  measured layers were 2.9 cm apart in height (a block is 3 cm), so it was
  good enough to work out layer 2: same reach, one block higher. That pose
  was checked by hand and fine-tuned (it reaches 15.0 cm). With all three
  layers at the same reach, the full tower stacked and stayed standing.
  The maths is in `kinematics.py`; `python3 test_kinematics.py` checks it
  against the measured layers.

### Known issues

- **Small samples:** the results above are 5 runs each; more runs will firm
  up the numbers.
- **The shoulder works near its end** (2450 of 2500) in the low grab and in
  layer 0 of the tower. If it buzzes, 2425 is the first thing to try.
- **The 3-block tower** has one full filmed run so far: more runs will give
  a success count. It still uses the older, slower speed (3.5 s moves, 7 s
  turns) that made the forearm jerk in `stack_block.py`; it did not jerk in
  the tower run, but 1.5 s / 3 s is the next thing to try.
- **The geometry is approximate.** Servo play and sag mean it is a few
  millimetres to a centimetre off, so calculated poses are checked by hand
  before they are used.

## Hardware

- Hiwonder ArmPi mini, 5 PWM servos
- TurboPi HAT (serial `/dev/ttyAMA0`, 1 000 000 baud), battery pack
- Raspberry Pi 5
- Hiwonder's `ros_robot_controller_sdk` (only its `Board` class is used)

---

Built with help from Claude Code (AI pair programming): the code was planned,
explained and reviewed step by step, then run and tested on the real arm.
