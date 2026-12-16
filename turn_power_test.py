# =============================================================================
# turn_power_test.py
# -----------------------------------------------------------------------------
# Watches the battery voltage WHILE the arm does the carry turn, to see if the
# power dips when the base swings (which would make the forearm sag and push
# back up, even though the code never moves the forearm during the turn).
#
# While the arm moves, a background helper reads the battery voltage about
# 20 times a second. At the end it prints the lowest, highest and average
# voltage for every step.
#
#   /usr/bin/python turn_power_test.py --dry-run
#       Does NOT move the arm. Pretend board, pretend voltages.
#
#   /usr/bin/python turn_power_test.py
#       MOVES THE ARM, gripper EMPTY:
#         home -> lift -> tuck -> carry (turn to 550) -> tuck (turn back)
#         -> lift -> home
#       Battery ON, nothing in the gripper, Stacking area clear.
#
#   /usr/bin/python turn_power_test.py --low
#   /usr/bin/python turn_power_test.py --block --low
#       The same, but at half-way height, like stack_block.py:
#       lift_low -> carry_low (turn) -> lift_low (turn back).
#       Run it EMPTY first to check the arm clears everything when turning low.
#
#   /usr/bin/python turn_power_test.py --block --base-only
#       The same, but the two turns send ONLY the base (550 there, 1500
#       back) instead of all five joints. The other joints get no command
#       at all during the turns. Compare the two runs: if the extra forearm
#       movement disappears, re-sending unchanged joints causes it.
#
#   /usr/bin/python turn_power_test.py --block
#       MOVES THE ARM, WITH a block (put it squarely on the "+" first):
#         home -> ready -> reach -> grab -> lift -> tuck -> carry -> tuck ->
#         lift -> grab -> reach -> rise -> ready -> home
#       It picks the block up, does the turn and back, and puts it back on
#       the "+" (lowered while still held, then let go, like pick_and_place).
#
# Press Ctrl+C at any time to stop sending moves.
# Uses the same poses and speeds as stack_block.py (3.5 s, turns 7 s).
# =============================================================================

import argparse   # reads --dry-run and --block
import sys        # lets us swap in the pretend board, and set the exit code
import threading  # runs the voltage reader alongside the moves
import time       # timing and pauses
import types      # builds the pretend board module for --dry-run

MOVE_SECONDS = 3.5   # same as stack_block.py
PAUSE_SECONDS = 1.0  # same as stack_block.py
TURN_SECONDS = 7.0   # same as stack_block.py: the base turns go slower
READ_EVERY = 0.05    # seconds between voltage readings

# Each step is (pose, seconds). The two base turns use TURN_SECONDS.
T, M = TURN_SECONDS, MOVE_SECONDS
EMPTY_STEPS = [("home", M), ("lift", M), ("tuck", M), ("carry", T), ("tuck", T),
               ("lift", M), ("home", M)]
BLOCK_STEPS = [("home", M), ("ready", M), ("reach", M), ("grab", M), ("lift", M),
               ("tuck", M), ("carry", T), ("tuck", T), ("lift", M),
               ("grab", M), ("reach", M), ("rise", M),
               ("ready", M), ("home", M)]
LOW_EMPTY_STEPS = [("home", M), ("lift_low", M), ("carry_low", T), ("lift_low", T), ("home", M)]
LOW_BLOCK_STEPS = [("home", M), ("ready", M), ("reach", M), ("grab", M), ("lift_low", M),
                   ("carry_low", T), ("lift_low", T), ("grab", M), ("reach", M),
                   ("rise", M), ("ready", M), ("home", M)]


# -----------------------------------------------------------------------------
# The pretend board for --dry-run
# -----------------------------------------------------------------------------
class _FakePort:
    def close(self):
        print("  [dry run] port closed")


class _FakeBoard:
    """Stands in for Hiwonder's Board. Prints moves, makes up voltages."""

    def __init__(self, device=None, baudrate=None):
        self.port = _FakePort()
        self._n = 0
        print(f"  [dry run] pretend board on {device} (nothing will move)")

    def pwm_servo_set_position(self, seconds, commands):
        print(f"  [dry run] would send over {seconds}s: {commands}")

    def enable_reception(self, enable=True):
        pass

    def get_battery(self):
        self._n += 1
        return 7640 - (self._n % 7) * 10  # pretend: wobbles a little


def use_pretend_board():
    """Make 'import safe_arm' load the pretend board instead of the real one."""
    fake_sdk = types.ModuleType("ros_robot_controller_sdk")
    fake_sdk.Board = _FakeBoard
    sys.modules["ros_robot_controller_sdk"] = fake_sdk


# -----------------------------------------------------------------------------
# The voltage reader
# -----------------------------------------------------------------------------
class VoltageLog:
    """Reads the battery in the background and files each reading under the
    step that was running at the time."""

    def __init__(self, board, dry_run):
        self.board = board
        self.dry_run = dry_run
        self.step = "start"
        self.readings = {}      # step label -> list of millivolts
        self.order = []         # step labels in the order they ran
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def set_step(self, label):
        self.step = label
        self.order.append(label)
        self.readings.setdefault(label, [])

    def _run(self):
        while not self._stop.is_set():
            value = self.board.get_battery()
            if value is not None:
                self.readings.setdefault(self.step, []).append(value)
            # In a dry run time is not real, so do not read too often.
            time.sleep(READ_EVERY if not self.dry_run else 0.001)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=1)

    def report(self):
        print("\nBattery voltage during each step (lowest / average / highest):")
        lowest_all = None
        for label in self.order:
            values = self.readings.get(label, [])
            if not values:
                print(f"  {label:<22} no readings")
                continue
            low, high = min(values) / 1000, max(values) / 1000
            avg = sum(values) / len(values) / 1000
            print(f"  {label:<22} {low:.2f} / {avg:.2f} / {high:.2f} V  ({len(values)} readings)")
            if lowest_all is None or low < lowest_all[0]:
                lowest_all = (low, label)
        if lowest_all:
            print(f"\nLowest of all: {lowest_all[0]:.2f} V during {lowest_all[1]}")


# -----------------------------------------------------------------------------
# The run
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Read the battery voltage during the carry turn.")
    parser.add_argument("--dry-run", action="store_true", help="print the moves without moving the arm")
    parser.add_argument("--block", action="store_true", help="pick a block up from the + for the test")
    parser.add_argument("--low", action="store_true",
                        help="lift only half way and turn at that height (like stack_block.py)")
    parser.add_argument("--base-only", action="store_true",
                        help="during the two turns, send only the base, not all five joints")
    args = parser.parse_args()

    if args.dry_run:
        use_pretend_board()

    # Imported here, AFTER the pretend board is in place for a dry run.
    import safe_arm
    import poses

    if args.low:
        steps = LOW_BLOCK_STEPS if args.block else LOW_EMPTY_STEPS
    else:
        steps = BLOCK_STEPS if args.block else EMPTY_STEPS

    if args.dry_run:
        safe_arm.time = types.SimpleNamespace(sleep=lambda seconds: None)
        print("DRY RUN: the arm will NOT move.\n")
    else:
        what = "WITH a block from the +" if args.block else "with the gripper EMPTY"
        print(f"REAL RUN {what}: the arm WILL move. Press Ctrl+C at any time to stop.")
        for n in range(3, 0, -1):
            print(f"  starting in {n}...")
            time.sleep(1)
        print()

    board = safe_arm.connect()
    board.enable_reception(True)
    log = VoltageLog(board, args.dry_run)
    log.start()
    done = 0
    try:
        log.set_step("0: before moving")
        time.sleep(1.0 if not args.dry_run else 0.02)  # resting voltage to compare with

        for number, (name, seconds) in enumerate(steps, start=1):
            print(f"Step {number}/{len(steps)}: {name} ({seconds}s)")
            log.set_step(f"{number}: {name}")
            turning = seconds == TURN_SECONDS
            if args.base_only and turning:
                # Only the base: the other joints get no command at all.
                base = dict(poses.POSES[name])["base"]
                print(f"  (base only: base -> {base})")
                safe_arm.move_many([("base", base)], seconds)
            else:
                poses.go_to(name, seconds=seconds)
            done += 1
            # Pause between moves. In a dry run, a short pause so the reader
            # still gets a few pretend readings for each step.
            time.sleep(PAUSE_SECONDS if not args.dry_run else 0.02)

        print(f"\nDone: all {len(steps)} steps sent.")
        return 0

    except KeyboardInterrupt:
        print(f"\nStopped by Ctrl+C after {done} of {len(steps)} steps. No more moves will be sent.")
        return 1

    except safe_arm.UnsafeMoveError as error:
        print(f"\nRefused at step {done + 1}: {error}")
        return 1

    finally:
        log.stop()
        log.report()
        safe_arm.close()


if __name__ == "__main__":
    sys.exit(main())
