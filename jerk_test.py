# =============================================================================
# jerk_test.py
# -----------------------------------------------------------------------------
# Finds out WHY the forearm jerks in the middle of the carry turn, even though
# no command is sent to it and the battery voltage stays steady.
#
# It runs four small tests. After each one it asks "Did the forearm jerk?"
# and at the end prints a table of your answers with what they point to.
#
#   A  Turn ONLY the base, arm upright at home, gripper empty.
#      Almost no load on the forearm.
#   B  Turn ONLY the base at carry height (lift_low), gripper empty.
#      Same arm position as the carry, without the block.
#   C  Hold a block at lift_low and move ONLY the wrist a little, 3 times.
#      The base does not move at all.
#   D  Turn ONLY the base at lift_low, holding the block.
#      The full carry, for comparison.
#
# In every turn ONLY the base gets a command (1500 -> 550 -> 1500, 7 s each
# way). In test C ONLY the wrist gets a command.
#
# How to read the answers:
#   jerks in A           -> not the load: electrical, or the base catching
#   jerks in C           -> another servo moving upsets the forearm: electrical
#   jerks only in D      -> the load of the block during the turn
#   jerks in B and D     -> the arm position during the turn, block or not
#
#   /usr/bin/python jerk_test.py --dry-run
#       Does NOT move the arm. Prints every command, skips the questions.
#
#   /usr/bin/python jerk_test.py
#       MOVES THE ARM. Runs A, B, then asks you to put the block on the "+"
#       and runs C and D, then puts the block back and goes home.
#
#   /usr/bin/python jerk_test.py --only A      (or B, C, D)
#       Runs just one test. C and D pick the block up and put it back.
#
# Press Ctrl+C at any time to stop sending moves.
# =============================================================================

import argparse   # reads the options
import sys        # lets us swap in the pretend board, and set the exit code
import time       # pauses
import types      # builds the pretend board module for --dry-run

MOVE_SECONDS = 3.5   # same as stack_block.py
TURN_SECONDS = 7.0   # same as stack_block.py
PAUSE_SECONDS = 1.0  # same as stack_block.py
WRIST_STEP = 50      # how far the wrist moves each way in test C
WRIST_SECONDS = 1.0  # how long each small wrist move takes
STACK_BASE = 550     # the Stacking area base angle (same as poses.py)
CENTRE_BASE = 1500   # the "+" base angle

TESTS = {
    "A": "turn only the base, arm upright at home, gripper EMPTY",
    "B": "turn only the base at lift_low, gripper EMPTY",
    "C": "hold the block at lift_low, move only the wrist (base still)",
    "D": "turn only the base at lift_low, HOLDING the block",
}


# -----------------------------------------------------------------------------
# The pretend board for --dry-run
# -----------------------------------------------------------------------------
class _FakePort:
    def close(self):
        print("  [dry run] port closed")


class _FakeBoard:
    def __init__(self, device=None, baudrate=None):
        self.port = _FakePort()
        print(f"  [dry run] pretend board on {device} (nothing will move)")

    def pwm_servo_set_position(self, seconds, commands):
        print(f"  [dry run] would send over {seconds}s: {commands}")

    def enable_reception(self, enable=True):
        pass

    def get_battery(self):
        return 8200


def use_pretend_board():
    fake_sdk = types.ModuleType("ros_robot_controller_sdk")
    fake_sdk.Board = _FakeBoard
    sys.modules["ros_robot_controller_sdk"] = fake_sdk


# -----------------------------------------------------------------------------
# Small helpers
# -----------------------------------------------------------------------------
class Runner:
    def __init__(self, safe_arm, poses, dry_run):
        self.safe_arm = safe_arm
        self.poses = poses
        self.dry_run = dry_run

    def pause(self):
        time.sleep(PAUSE_SECONDS if not self.dry_run else 0)

    def pose(self, name, seconds=MOVE_SECONDS):
        print(f"  -> {name} ({seconds}s)")
        self.poses.go_to(name, seconds=seconds)
        self.pause()

    def base_only(self, base):
        print(f"  -> base only to {base} ({TURN_SECONDS}s)  WATCH THE FOREARM")
        self.safe_arm.move_many([("base", base)], TURN_SECONDS)
        self.pause()

    def turn_there_and_back(self):
        self.base_only(STACK_BASE)
        self.base_only(CENTRE_BASE)

    def wrist_only(self, wrist):
        print(f"  -> wrist only to {wrist} ({WRIST_SECONDS}s)  WATCH THE FOREARM")
        self.safe_arm.move_many([("wrist", wrist)], WRIST_SECONDS)
        self.pause()

    def ask(self, question):
        """Ask a question and return the answer, or '-' in a dry run."""
        if self.dry_run:
            print(f"{question} [dry run: skipped]")
            return "-"
        return input(f"{question} ").strip().lower() or "-"

    def wait_for_enter(self, message):
        if self.dry_run:
            print(f"{message} [dry run: skipped]")
        else:
            input(f"{message} ")


def pick_up(run):
    run.wait_for_enter('\nPut the block squarely on the "+", then press Enter.')
    for name in ("home", "ready", "reach", "grab", "lift_low"):
        run.pose(name)


def put_back(run):
    for name in ("grab", "reach", "rise", "ready", "home"):
        run.pose(name)


def did_it_jerk(run, letter):
    answer = run.ask(f"\nTest {letter}: did the forearm jerk? (y/n)")
    return {"y": "YES", "yes": "YES", "n": "no", "no": "no"}.get(answer, answer)


# -----------------------------------------------------------------------------
# The run
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Find out why the forearm jerks during the turn.")
    parser.add_argument("--dry-run", action="store_true", help="print the moves without moving the arm")
    parser.add_argument("--only", choices=list(TESTS), help="run just one test")
    args = parser.parse_args()

    if args.dry_run:
        use_pretend_board()

    # Imported here, AFTER the pretend board is in place for a dry run.
    import safe_arm
    import poses

    wanted = [args.only] if args.only else list(TESTS)

    if args.dry_run:
        safe_arm.time = types.SimpleNamespace(sleep=lambda seconds: None)
        print("DRY RUN: the arm will NOT move.\n")
    else:
        print("REAL RUN: the arm WILL move. Press Ctrl+C at any time to stop.")
        print("Watch the FOREARM (the middle joint) during every move.")
        for n in range(3, 0, -1):
            print(f"  starting in {n}...")
            time.sleep(1)

    board = safe_arm.connect()
    board.enable_reception(True)
    time.sleep(0.5 if not args.dry_run else 0)
    volts = None
    for _ in range(10):
        value = board.get_battery()
        if value is not None:
            volts = value / 1000
            break
        time.sleep(0.1 if not args.dry_run else 0)
    if volts is None:
        print("Battery: no reading. Check the pack is switched on before going on.")
    else:
        print(f"Battery: {volts:.2f} V")
        if volts < 7.0:
            print("That is too low (pack off or empty). Stopping: nothing has moved.")
            safe_arm.close()
            return 1

    run = Runner(safe_arm, poses, args.dry_run)
    results = {}
    holding = False
    try:
        if "A" in wanted:
            print(f"\nTest A: {TESTS['A']}")
            run.pose("home")
            run.turn_there_and_back()
            results["A"] = did_it_jerk(run, "A")

        if "B" in wanted:
            print(f"\nTest B: {TESTS['B']}")
            run.pose("home")
            run.pose("lift_low")
            run.turn_there_and_back()
            run.pose("home")
            results["B"] = did_it_jerk(run, "B")

        if "C" in wanted or "D" in wanted:
            pick_up(run)
            holding = True

            if "C" in wanted:
                print(f"\nTest C: {TESTS['C']}")
                wrist = dict(poses.POSES["lift_low"])["wrist"]
                for _ in range(3):
                    run.wrist_only(wrist - WRIST_STEP)
                    run.wrist_only(wrist + WRIST_STEP)
                run.wrist_only(wrist)
                results["C"] = did_it_jerk(run, "C")

            if "D" in wanted:
                print(f"\nTest D: {TESTS['D']}")
                run.turn_there_and_back()
                results["D"] = did_it_jerk(run, "D")

            print("\nPutting the block back on the \"+\".")
            put_back(run)
            holding = False

        print("\nDone.")
        return 0

    except KeyboardInterrupt:
        print("\nStopped by Ctrl+C. No more moves will be sent.")
        if holding:
            print("The block may still be in the gripper: hold it before switching off.")
        return 1

    except EOFError:
        print("\nNo keyboard input. Stopping. No more moves will be sent.")
        return 1

    except safe_arm.UnsafeMoveError as error:
        print(f"\nRefused: {error}")
        return 1

    finally:
        if results:
            print("\nResults (did the forearm jerk?):")
            for letter in TESTS:
                if letter in results:
                    print(f"  {letter}: {results[letter]:<4} {TESTS[letter]}")
        safe_arm.close()


if __name__ == "__main__":
    sys.exit(main())
