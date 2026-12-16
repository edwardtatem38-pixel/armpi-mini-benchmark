# =============================================================================
# stack_tower.py
# -----------------------------------------------------------------------------
# Benchmark 2: builds a tower of 3 blocks on the Stacking area.
# Each round picks a block up from the "+" square and puts it on the stack:
#   round 1 -> layer 0 (on the table)
#   round 2 -> layer 1 (on top of 1 block)
#   round 3 -> layer 2 (on top of 2 blocks)
# One round is:
#   ready -> reach -> grab -> lift -> tuck -> carry -> hover -> down -> open ->
#   stack_rise -> ready
# Only hover, down and open change from layer to layer (see LAYERS below).
# The tower starts and ends at "home".
#
# Before each round the script waits for you to put a block on the "+" and
# press Enter, since a person has to bring each new block. Every move still
# goes through safe_arm's limit checks.
#
# How to run it (from /home/etatem38/armpi-mini-benchmark):
#
#   /usr/bin/python stack_tower.py --dry-run
#       Does NOT move the arm. Uses a pretend board that only prints what it
#       would send, and does not wait for Enter. Safe to run any time.
#
#   /usr/bin/python stack_tower.py
#       MOVES THE ARM. Only run it while you are at the arm:
#         - quit jog.py / jog_pose.py first (only one script can use the board),
#         - clear the Stacking area,
#         - have 3 blocks ready next to the table,
#         - keep a hand near the power switch.
#       Press Ctrl+C at any time to stop sending moves.
#
#   /usr/bin/python stack_tower.py --start 1
#       Starts at layer 1 instead of 0, if the bottom block is already on the
#       Stacking area (for example after stopping a run early). --start 2
#       starts at the top layer.
#
# It ends with exit code 0 if every step was sent, or 1 if it stopped early.
# =============================================================================

import argparse  # reads --dry-run and --start from the command line
import sys       # lets us swap in the pretend board, and set the exit code
import time      # for the countdown and the pauses between moves
import types     # builds the pretend board module for --dry-run

MOVE_SECONDS = 3.5   # same speed as stack_block.py
PAUSE_SECONDS = 1.0  # rest between moves, so each step is easy to see
TURN_SECONDS = 7.0   # the base turns go slower, as in stack_block.py: at 3.5 s
                     # the held block swung out of the fingertips
COUNTDOWN = 3        # seconds of warning before the first real move

# The three poses that change with the height of the stack, one row per layer:
#   (hover above the stack, set the block down, let go)
# Layer 0 is the same as stack_block.py. Layers 1 and 2 were measured with
# jog_pose.py (the "hover" poses were not measured: see poses.py).
LAYERS = [
    ("stack_hover",   "stack_down",   "stack_open"),    # layer 0: on the table
    ("stack_hover_1", "stack_down_1", "stack_open_1"),  # layer 1: on 1 block
    ("stack_hover_2", "stack_down_2", "stack_open_2"),  # layer 2: on 2 blocks
]


def round_steps(layer):
    """The steps of one round: fetch a block from the + and put it on `layer`.
    Each step is (pose, what it does), and optionally its own time in seconds."""
    hover, down, release = LAYERS[layer]
    return [
        ("ready",      "lean out over the blocks"),
        ("reach",      "go down, gripper wide open around the block"),
        ("grab",       "squeeze the block"),
        ("lift",       "lift the block"),
        ("tuck",       "pull the block in closer to the base"),
        ("carry",      "turn to the Stacking area, block held up high", TURN_SECONDS),
        (hover,        f"lower the block to just above layer {layer}"),
        (down,         f"set the block down on layer {layer}"),
        (release,      "let go"),
        ("stack_rise", "lift clear of the stack, gripper still open"),
        ("ready",      "turn back and close the gripper, up high", TURN_SECONDS),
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
    parser = argparse.ArgumentParser(description="Stack 3 blocks from the + square on the Stacking area.")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the moves without moving the arm")
    parser.add_argument("--start", type=int, default=0, choices=range(len(LAYERS)),
                        help="first layer to build (0 = table, the default)")
    args = parser.parse_args()

    if args.dry_run:
        use_pretend_board()

    # Imported here, AFTER the pretend board is in place for a dry run.
    import safe_arm  # our toolbox, with the limits built in
    import poses     # the named poses, checked against the limits as they load

    # Check that every pose this script uses exists, before anything moves.
    for row in LAYERS:
        for name in row:
            if name not in poses.POSES:
                print(f"poses.py has no pose called {name!r}. Is poses.py up to date?")
                return 1

    layers = range(args.start, len(LAYERS))
    total = 2 + len(layers) * len(round_steps(0))  # home + rounds + home

    if args.dry_run:
        # No real servos, so no need to wait for them.
        safe_arm.time = types.SimpleNamespace(sleep=lambda seconds: None)
        print("DRY RUN: checking every step. The arm will NOT move.\n")
    else:
        print("REAL RUN: the arm WILL move. Press Ctrl+C at any time to stop.")
        for n in range(COUNTDOWN, 0, -1):
            print(f"  starting in {n}...")
            time.sleep(1)
        print()

    safe_arm.connect()
    done = 0

    def step(name, what, seconds=MOVE_SECONDS):
        nonlocal done
        print(f"Step {done + 1}/{total}: {name} ({what}, {seconds}s)")
        poses.go_to(name, seconds=seconds)
        done += 1
        if not args.dry_run:
            time.sleep(PAUSE_SECONDS)

    try:
        step("home", "start position")

        for layer in layers:
            print(f"\n=== Layer {layer} (block {layer + 1} of {len(LAYERS)}) ===")
            if args.dry_run:
                print("  [dry run] would wait for a block on the + and Enter")
            else:
                input(f"Put block {layer + 1} squarely on the + square, then press Enter (Ctrl+C to stop): ")
            for name, what, *own_time in round_steps(layer):
                step(name, what, *own_time)

        print()
        step("home", "finish")
        print(f"\nDone: all {total} steps sent.")
        print("Last positions sent:", safe_arm.positions)
        return 0

    except (KeyboardInterrupt, EOFError):
        # Ctrl+C (or Ctrl+D at the Enter prompt) stops new commands.
        # A move already sent may still finish.
        print(f"\nStopped after {done} of {total} steps. No more moves will be sent.")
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
