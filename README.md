# ArmPi mini: benchmark code

Code for a Hiwonder ArmPi mini (5 PWM servos, TurboPi HAT, Raspberry Pi 5),
written step by step and recorded in the "Arm Pi Mini Report" Google Doc.
Every .py file here matches its code block in the report.

## Servo IDs
1 gripper, 2 wrist, 3 forearm, 4 shoulder, 5 base. PWM 500-2500, 1500 = centre.
Moves use `pwm_servo_set_position` only (never bus-servo commands).

## Poses (gripper, wrist, forearm, shoulder, base)
| pose  | gripper | wrist | forearm | shoulder | base |
|-------|---------|-------|---------|----------|------|
| home  | 1500 | 1500 | 1500 | 1500 | 1500 |
| ready | 1650 | 1200 | 1700 | 1600 | 1500 |
| reach | 1800 | 1125 | 2075 | 2150 | 1500 |
| grab  | 1625 | 1125 | 2075 | 2150 | 1500 |
| lift  | 1625 | 1200 | 1700 | 1600 | 1500 |

GRIP = 1625 (in poses.py) sets how hard grab and lift squeeze the block.

## Files, in the order they were built
1. all_joints.py: first test, moves each joint a little.
2. jog.py: move one joint at a time to find safe positions.
3. safe_arm.py: toolbox with per-joint limits; refuses unsafe moves.
4. test_safe_arm.py: checks safe_arm.py (no movement).
5. poses.py: named poses, checked against the limits when loaded.
6. test_poses.py, test_ready.py, test_reach.py: step-by-step pose tests.
7. test_grab.py: first pick-up, step by step (Enter before each move).
8. pick_and_place.py: the same pick-up as one automatic run.

## Running (on the Pi, from this folder)
Check without moving the arm:

    /usr/bin/python pick_and_place.py --dry-run

Real run (MOVES THE ARM: quit jog.py, block on the "+" square, hand near power):

    /usr/bin/python pick_and_place.py

## Safety rules
- Ask before running anything that moves the arm.
- Only one script can use the board at a time.
- Ctrl+C stops new moves; a move already sent may still finish.
