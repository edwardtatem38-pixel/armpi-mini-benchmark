# ArmPi mini: pick, place and stack, from scratch

![The arm picking a block up and carrying it to the Stacking area](media/armpi_stack.gif)

Python code for a **Hiwonder ArmPi mini** robot arm (5 PWM servos, TurboPi HAT,
Raspberry Pi 5), written step by step, from a first "move each joint" test up
to carrying blocks to a stacking area. Every step was tested on the real arm,
filmed, and written up in a project report, so the repository doubles as a
benchmark: each script is a measured, repeatable task.

No vendor demo code or vendor poses are used: every position in this
repository was found by hand on this arm with the jog tools below.

## What it does

| Benchmark | Task | Status |
|-----------|------|--------|
| 1 | Pick a block up from the "+" square, lift it, and put it back (`pick_and_place.py`) | ✅ works |
| 2 | Pick a block up and carry it to the Stacking area (`stack_block.py`) | ✅ works in most runs (see *Known issues*) |
| 2b | Stack a tower of 3 blocks (`stack_tower.py`) | 🔧 in progress |

The stacking heights for layers 1 and 2 were measured with `jog_pose.py`
(no ruler needed: put a block on the stack and close the gripper on it).
The tower is still being tuned: see *Known issues* below.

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
| reach | 1800, 1125, 2075, 2150, 1500 | gripper open around the block on "+" |
| grab | GRIP, 1125, 2075, 2150, 1500 | squeeze the block |
| lift_low | GRIP, 1150, 1875, 1775, 1500 | block lifted half way, arm tucked in |
| carry_low | GRIP, 1150, 1875, 1775, 550 | turned to the Stacking area at that height (`stack_block.py`) |
| tuck | GRIP, 1200, 1700, 1500, 1500 | block held up high, arm tucked in |
| carry | GRIP, 1200, 1700, 1500, 550 | turned to the Stacking area, up high (`stack_tower.py`, clears the tower) |
| stack_down | GRIP, 1125, 2075, 2150, 550 | layer 0: block on the table |
| stack_down_1 | GRIP, 1125, 1925, 2150, 550 | layer 1: on top of 1 block (measured) |
| stack_down_2 | GRIP, 975, 1775, 2000, 550 | layer 2: on top of 2 blocks (measured) |

`GRIP` (in `poses.py`, now 1575) is how hard the gripper squeezes: lower is tighter. The full list, with a
comment on how each pose was found, is in `poses.py`.

## Running it

On the Pi, from this folder. Check first, without moving anything:

    /usr/bin/python stack_block.py --dry-run

Real run (moves the arm: block squarely on the "+", battery switched on,
hand near the power switch, Ctrl+C stops new moves):

    /usr/bin/python stack_block.py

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
| `stack_tower.py` | stack 3 blocks, waiting for a new block on the "+" before each one (in progress) |
| `check_battery.py` | read the battery voltage (never moves the arm) |
| `turn_power_test.py` | log the battery voltage during every step of the carry turn (`--block`, `--base-only`, `--low`) |

## Debugging notes (the interesting part)

Robots fail in the real world, not in the code. Some things this project ran into:

- **Weak, jerky servos: the battery pack was switched off.** The arm still
  moved, powered through the Pi, but weakly. `check_battery.py` showed
  4.54 V instead of 7.64 V with the pack on. Now every session starts with a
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
  --base-only`). So the cause was physical: with the arm leaning far out,
  the weight of the block was pushing the forearm servo out of position.
  Fix: tuck the shoulder in while carrying (1600 → 1500 up high,
  1875 → 1775 at half-way height), found by hand with `jog_pose.py`.

### Known issues

- **An occasional forearm jerk** still happens in a minority of runs, even
  with the tucked carry. Next test: hold the carry pose still for 30 s. If
  it twitches with nothing moving, the cause is the servo's signal or power;
  if only during the turn, it is the load.
- **An occasional dropped block.** Probably placement: a block slightly off
  the "+" is pinched near its bottom and tips. Next test: a tape mark at the
  grab spot.
- **The 3-block tower** (`stack_tower.py`) is not reliable yet.

## Hardware

- Hiwonder ArmPi mini, 5 PWM servos
- TurboPi HAT (serial `/dev/ttyAMA0`, 1 000 000 baud), battery pack
- Raspberry Pi 5
- Hiwonder's `ros_robot_controller_sdk` (only its `Board` class is used)

---

Built with help from Claude Code (AI pair programming): the code was planned,
explained and reviewed step by step, then run and tested on the real arm.
