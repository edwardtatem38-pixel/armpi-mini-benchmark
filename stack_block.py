# =============================================================================
# stack_block.py
# -----------------------------------------------------------------------------
# Benchmark 2: picks the block up from the "+" square and carries it to the
# Stacking area, as ONE automatic action:
#   home -> ready -> reach -> grab -> lift_low -> carry_low -> stack_hover ->
#   stack_down -> stack_open -> stack_rise -> ready -> home
# The block is only lifted half way ("lift_low") and turned at that height
# ("carry_low"): less movement, so the block swings less in the gripper. After letting go, "stack_rise" lifts clear with
# the gripper still open, like "rise" in pick_and_place.py.
# No "Press Enter" between steps, so it can be started by a script or by
# Claude Code. Every move still goes through safe_arm's limit checks.
#
# Two ways to run it (from /home/etatem38/armpi-mini-benchmark):
#
#   /usr/bin/python stack_block.py --dry-run
#       Does NOT move the arm. Uses a pretend board that only prints what it
#       would send. Safe to run any time, even with no arm connected.
#
#   /usr/bin/python stack_block.py --move-seconds 1.5 --turn-seconds 2
#       The same real run at a different speed: --move-seconds sets how long
#       each normal move takes (default 1.5), --turn-seconds how long the two
#       base turns take (default 3.0). Used to find the speed that stops the
#       forearm jerk and the drops (see MOVE_SECONDS below).
#
#   /usr/bin/python stack_block.py
#       MOVES THE ARM. Only run it while you are at the arm:
#         - quit jog.py first (only one script can use the board),
#         - put the block squarely on the "+" square,
#         - clear the Stacking area and the path to it,
#         - keep a hand near the power switch.
#       Press Ctrl+C at any time to stop sending moves.
#       Listen at the Stacking area: the base is near its end (550 = STACK_BASE
#       in poses.py). If it buzzes, raise STACK_BASE to 575 or 600.
#
# It ends with exit code 0 if every step was sent, or 1 if it stopped early,
# so another program (or Claude Code) can tell whether it worked.
# =============================================================================

import argparse  # reads the --dry-run option from the command line
import sys       # lets us swap in the pretend board, and set the exit code
import time      # for the countdown and the pauses between moves
import types     # builds the pretend board module for --dry-run

# Move speeds. History: first 3.5 s moves and 3.5 s turns (the block swung
# and fell in the turn), then 7 s turns (the forearm jerked in the middle of
# slow turns, even with no command sent to it and a full battery). Hiwonder's
# own examples use quick moves (about 0.2 to 1.5 s), so faster speeds were
# tested with --move-seconds and --turn-seconds, 5 runs each:
#   moves 1.5 s, turns 2 s: 1 jerk, 2 drops
#   moves 1.5 s, turns 3 s: 0 jerks, 0 drops   <- now the default
MOVE_SECONDS = 1.5   # each normal move
PAUSE_SECONDS = 1.0  # rest between moves, so each step is easy to see
TURN_SECONDS = 3.0   # the two base turns (carry, and the turn back)
COUNTDOWN = 3        # seconds of warning before the first real move

# Each step is (pose name, what it should do), and optionally "turn" for the
# two base turns. Turn steps use the turn time (TURN_SECONDS, or
# --turn-seconds); all the others use the move time (MOVE_SECONDS, or
# --move-seconds).
STEPS = [
    ("home",        "start position"),
    ("ready",       "lean out over the blocks"),
    ("reach",       "go down, gripper wide open around the block"),
    ("grab",        "squeeze the block"),
    ("lift_low",    "lift the block half way"),
    ("carry_low",   "turn to the Stacking area at half-way height", "turn"),
    ("stack_hover", "lower the block to just above the Stacking area"),
    ("stack_down",  "set the block down on the Stacking area"),
    ("stack_open",  "let go"),
    ("stack_rise",  "lift clear of the block, gripper still open"),
    ("ready",       "turn back and close the gripper, up high", "turn"),
    ("home",        "finish"),
]


# -----------------------------------------------------------------------------
# The pretend board for --dry-run
# -----------------------------------------------------------------------------
class _FakePort:
    def close(self):
        print("  [dry run] port closed")


class _FakeBoard:
    """Stands in for Hiwonder's Board. Prints commands instead of sending them."""

    def __init__(self, device=None, baudrate=None):
        self.port = _FakePort()
        print(f"  [dry run] pretend board on {device} (nothing will move)")

    def pwm_servo_set_position(self, seconds, commands):
        print(f"  [dry run] would send over {seconds}s: {commands}")


def use_pretend_board():
    """Make 'import safe_arm' load the pretend board instead of the real one."""
    fake_sdk = types.ModuleType("ros_robot_controller_sdk")
    fake_sdk.Board = _FakeBoard
    sys.modules["ros_robot_controller_sdk"] = fake_sdk


# -----------------------------------------------------------------------------
# The run
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Carry the block from the + square to the Stacking area.")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the moves without moving the arm")
    parser.add_argument("--move-seconds", type=float, default=MOVE_SECONDS,
                        help=f"how long each normal move takes (default {MOVE_SECONDS})")
    parser.add_argument("--turn-seconds", type=float, default=TURN_SECONDS,
                        help=f"how long the two base turns take (default {TURN_SECONDS})")
    args = parser.parse_args()
    for option, value in (("--move-seconds", args.move_seconds), ("--turn-seconds", args.turn_seconds)):
        if not 0.5 <= value <= 10:
            parser.error(f"{option} must be between 0.5 and 10 seconds (got {value})")

    if args.dry_run:
        use_pretend_board()

    # Imported here, AFTER the pretend board is in place for a dry run.
    import safe_arm  # our toolbox, with the limits built in
    import poses     # the named poses, checked against the limits as they load

    if args.dry_run:
        # No real servos, so no need to wait for them.
        safe_arm.time = types.SimpleNamespace(sleep=lambda seconds: None)
        print("DRY RUN: checking every step. The arm will NOT move.")
    else:
        print("REAL RUN: the arm WILL move. Press Ctrl+C at any time to stop.")
    print(f"Speed: moves {args.move_seconds}s, turns {args.turn_seconds}s\n")
    if not args.dry_run:
        for n in range(COUNTDOWN, 0, -1):
            print(f"  starting in {n}...")
            time.sleep(1)
        print()

    safe_arm.connect()
    done = 0
    try:
        for number, (name, what, *own_time) in enumerate(STEPS, start=1):
            seconds = args.turn_seconds if own_time == ["turn"] else args.move_seconds
            print(f"Step {number}/{len(STEPS)}: {name} ({what}, {seconds}s)")
            poses.go_to(name, seconds=seconds)
            done += 1
            if not args.dry_run:
                time.sleep(PAUSE_SECONDS)

        print(f"\nDone: all {len(STEPS)} steps sent.")
        print("Last positions sent:", safe_arm.positions)
        return 0

    except KeyboardInterrupt:
        # Ctrl+C stops new commands. A move already sent may still finish.
        print(f"\nStopped by Ctrl+C after {done} of {len(STEPS)} steps. No more moves will be sent.")
        return 1

    except safe_arm.UnsafeMoveError as error:
        # A pose failed its safety check: nothing was sent for that step.
        print(f"\nRefused at step {done + 1}: {error}")
        return 1

    finally:
        # Always close the connection, even after an error.
        safe_arm.close()


if __name__ == "__main__":
    sys.exit(main())
