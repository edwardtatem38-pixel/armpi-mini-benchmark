# =============================================================================
# hold_test.py
# -----------------------------------------------------------------------------
# Holds the arm COMPLETELY STILL for 30 seconds and logs the battery voltage,
# to find out why the forearm sometimes moves when no command is sent to it.
#
# During the hold the script sends NOTHING to the board: it only reads the
# battery voltage. So if the forearm twitches during the hold, the code
# cannot be the cause:
#   - it twitches while holding still  -> the servo's signal or power
#   - it stays steady, but jerks in turns -> the load during the turn
#
# During the hold it prints one line per second (time and voltage), so you
# can note WHEN a twitch happened and look at the voltage at that moment.
# Readings well below the average are marked "<-- dip".
#
#   /usr/bin/python hold_test.py --dry-run
#       Does NOT move the arm. Pretend board, pretend voltages.
#
#   /usr/bin/python hold_test.py
#       MOVES THE ARM, WITH a block (put it squarely on the "+" first):
#         home -> ready -> reach -> grab -> lift_low -> HOLD 30 s ->
#         grab -> reach -> rise -> ready -> home
#       The hold is at lift_low (half-way height, base NOT turned), so no
#       turn happens before the hold.
#
#   /usr/bin/python hold_test.py --pose carry_low
#       The same, but turns to the Stacking area first (carry_low, 7 s),
#       holds there, then turns back before putting the block down.
#
#   /usr/bin/python hold_test.py --no-block
#       The same with the gripper EMPTY (no reach or grab), to compare.
#
#   /usr/bin/python hold_test.py --seconds 60
#       Hold for 60 seconds instead of 30.
#
# Press Ctrl+C at any time to stop sending moves.
# Uses the same poses and speeds as stack_block.py (3.5 s, turns 7 s).
# =============================================================================

import argparse   # reads the options
import sys        # lets us swap in the pretend board, and set the exit code
import threading  # runs the voltage reader alongside the moves
import time       # timing and pauses
import types      # builds the pretend board module for --dry-run

MOVE_SECONDS = 3.5   # same as stack_block.py
PAUSE_SECONDS = 1.0  # same as stack_block.py
TURN_SECONDS = 7.0   # same as stack_block.py: the base turns go slower
HOLD_SECONDS = 30    # default length of the still hold
SETTLE_SECONDS = 1.0 # wait after arriving, before the hold starts
READ_EVERY = 0.05    # seconds between voltage readings
DIP_VOLTS = 0.15     # a reading this far below the hold average is a "dip"

M, T = MOVE_SECONDS, TURN_SECONDS


def build_steps(pose, with_block):
    """Return (steps before the hold, steps after the hold).
    Each step is (pose name, seconds)."""
    if with_block:
        before = [("home", M), ("ready", M), ("reach", M), ("grab", M), ("lift_low", M)]
        after = [("grab", M), ("reach", M), ("rise", M), ("ready", M), ("home", M)]
    else:
        before = [("home", M), ("lift_low", M)]
        after = [("home", M)]
    if pose == "carry_low":
        before.append(("carry_low", T))       # turn to the Stacking area
        after.insert(0, ("lift_low", T))      # turn back before putting down
    return before, after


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
        if self._n % 97 == 0:
            return 7300                        # pretend: an occasional dip
        return 7640 - (self._n % 7) * 10       # pretend: wobbles a little


def use_pretend_board():
    """Make 'import safe_arm' load the pretend board instead of the real one."""
    fake_sdk = types.ModuleType("ros_robot_controller_sdk")
    fake_sdk.Board = _FakeBoard
    sys.modules["ros_robot_controller_sdk"] = fake_sdk


# -----------------------------------------------------------------------------
# The voltage reader
# -----------------------------------------------------------------------------
class VoltageReader:
    """Reads the battery in the background and keeps (time, millivolts)."""

    def __init__(self, board, dry_run):
        self.board = board
        self.dry_run = dry_run
        self.readings = []      # list of (time.monotonic(), millivolts)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            value = self.board.get_battery()
            if value is not None:
                with self._lock:
                    self.readings.append((time.monotonic(), value))
            time.sleep(READ_EVERY if not self.dry_run else 0.001)

    def since(self, start):
        """All readings taken at or after the time 'start'."""
        with self._lock:
            return [(t, v) for t, v in self.readings if t >= start]

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=1)


# -----------------------------------------------------------------------------
# The hold
# -----------------------------------------------------------------------------
def hold_still(reader, seconds, dry_run):
    """Send nothing for 'seconds', printing the voltage once a second.
    Returns the list of (second of the hold, millivolts), where the second
    is the same number printed on screen for that reading."""
    print(f"\nHOLDING STILL for {seconds} s. Nothing is sent to the arm now.")
    print("Watch the forearm. If it moves, note the time shown.\n")
    print("  time    lowest voltage in that second")
    start = time.monotonic()
    tick = 1.0 if not dry_run else 0.01   # a dry run does not wait for real
    shown = 0
    hold = []
    for second in range(1, seconds + 1):
        time.sleep(tick)
        new = reader.since(start)[shown:]
        shown += len(new)
        hold.extend((second, v) for _, v in new)
        if new:
            low = min(v for _, v in new) / 1000
            print(f"  {second:>3} s   {low:.2f} V")
        else:
            print(f"  {second:>3} s   (no reading)")
    return hold


def report(hold):
    """Summary of the hold readings, with dips marked."""
    if not hold:
        print("\nNo voltage readings during the hold.")
        return
    values = [v for _, v in hold]
    avg = sum(values) / len(values)
    print(f"\nDuring the hold: lowest {min(values) / 1000:.2f} V, "
          f"average {avg / 1000:.2f} V, highest {max(values) / 1000:.2f} V "
          f"({len(values)} readings)")
    # One line per second that had a dip, with the lowest reading in it.
    dips = {}
    for second, v in hold:
        if (avg - v) / 1000 >= DIP_VOLTS:
            dips[second] = min(v, dips.get(second, v))
    if dips:
        print(f"Dips of {DIP_VOLTS:.2f} V or more below the average:")
        for second, v in sorted(dips.items()):
            print(f"  during second {second:>3}: {v / 1000:.2f} V  <-- dip")
        print("If the forearm twitched at about these times, power is the likely cause.")
    else:
        print(f"No dips of {DIP_VOLTS:.2f} V or more: the power stayed steady.")


# -----------------------------------------------------------------------------
# The run
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Hold the arm still and log the battery voltage.")
    parser.add_argument("--dry-run", action="store_true", help="print the moves without moving the arm")
    parser.add_argument("--no-block", action="store_true", help="hold with the gripper empty")
    parser.add_argument("--pose", choices=["lift_low", "carry_low"], default="lift_low",
                        help="where to hold: lift_low (no turn, default) or carry_low (after the turn)")
    parser.add_argument("--seconds", type=int, default=HOLD_SECONDS,
                        help=f"how long to hold still (default {HOLD_SECONDS})")
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("--seconds must be 1 or more")

    if args.dry_run:
        use_pretend_board()

    # Imported here, AFTER the pretend board is in place for a dry run.
    import safe_arm
    import poses

    with_block = not args.no_block
    before, after = build_steps(args.pose, with_block)
    total = len(before) + len(after)

    if args.dry_run:
        safe_arm.time = types.SimpleNamespace(sleep=lambda seconds: None)
        print("DRY RUN: the arm will NOT move.\n")
    else:
        what = "WITH a block from the +" if with_block else "with the gripper EMPTY"
        print(f"REAL RUN {what}, holding at {args.pose}: the arm WILL move.")
        print("Press Ctrl+C at any time to stop.")
        for n in range(3, 0, -1):
            print(f"  starting in {n}...")
            time.sleep(1)
        print()

    board = safe_arm.connect()
    board.enable_reception(True)
    reader = VoltageReader(board, args.dry_run)
    reader.start()
    done = 0
    hold = []
    try:
        for name, seconds in before:
            print(f"Step {done + 1}/{total}: {name} ({seconds}s)")
            poses.go_to(name, seconds=seconds)
            done += 1
            time.sleep(PAUSE_SECONDS if not args.dry_run else 0.01)

        time.sleep(SETTLE_SECONDS if not args.dry_run else 0.01)
        hold = hold_still(reader, args.seconds, args.dry_run)
        print("\nHold finished. Putting things back.\n")

        for name, seconds in after:
            print(f"Step {done + 1}/{total}: {name} ({seconds}s)")
            poses.go_to(name, seconds=seconds)
            done += 1
            time.sleep(PAUSE_SECONDS if not args.dry_run else 0.01)

        print(f"\nDone: all {total} steps sent.")
        return 0

    except KeyboardInterrupt:
        print(f"\nStopped by Ctrl+C after {done} of {total} steps. No more moves will be sent.")
        return 1

    except safe_arm.UnsafeMoveError as error:
        print(f"\nRefused at step {done + 1}: {error}")
        return 1

    finally:
        reader.stop()
        report(hold)
        safe_arm.close()


if __name__ == "__main__":
    sys.exit(main())
