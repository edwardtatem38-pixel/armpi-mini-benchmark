# =============================================================================
# jog_pose.py
# -----------------------------------------------------------------------------
# Start the arm at a named pose from poses.py, then nudge one joint at a time
# to find a NEW pose (for example layer 1 of a tower on the Stacking area).
#
# Differences from jog.py:
#   - It starts from a pose you name, so you begin close to where you need to be.
#   - It uses safe_arm.py's limits for each joint (no window to widen by hand).
#     Anything outside them is refused, and nothing is sent.
#   - Choosing a joint does NOT jump it to 1500.
#   - 'p' prints all five numbers at once, in poses.py order.
#
# Getting to the start pose safely: home -> up high at the start pose's base
# (the "lift" height) -> the start pose. So the base only turns while the arm
# is up high, never down near the blocks.
#
# Run it (from /home/etatem38/armpi-mini-benchmark):
#   /usr/bin/python jog_pose.py stack_hover            (MOVES THE ARM)
#   /usr/bin/python jog_pose.py stack_hover --dry-run  (prints only, no moves)
#
# Before a real run: quit jog.py and every other arm script first (only one
# script can use the board), clear the area, keep a hand near the power switch.
# =============================================================================

import argparse  # reads the pose name and --dry-run from the command line
import sys       # lets us swap in the pretend board for --dry-run
import types     # builds the pretend board module for --dry-run

STEP = 25            # how far one 'a' or 'd' moves (about 2 degrees)
JOG_SECONDS = 0.3    # time for one small nudge
POSE_SECONDS = 3.0   # time for the bigger moves to and from the start pose

# The "lift" height: arm up high, clear of the blocks. The base only turns here.
HIGH = [("wrist", 1200), ("forearm", 1700), ("shoulder", 1600)]

ORDER = ["gripper", "wrist", "forearm", "shoulder", "base"]  # same as poses.py
IDS = {"gripper": 1, "wrist": 2, "forearm": 3, "shoulder": 4, "base": 5}
NAMES = {v: k for k, v in IDS.items()}

HELP = """
Commands (type one, then press Enter):
  1-5   choose a joint (1 gripper, 2 wrist, 3 forearm, 4 shoulder, 5 base)
  a     move the chosen joint down by 25
  d     move the chosen joint up by 25
  o     open the gripper wide (1800)
  g     close the gripper to GRIP (squeeze a block)
  p     print all five positions (copy these and send them)
  ?     show this help
  q     quit (asks whether to go back home first)
"""


# -----------------------------------------------------------------------------
# The pretend board for --dry-run (same idea as pick_and_place.py)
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


def use_pretend_board():
    fake_sdk = types.ModuleType("ros_robot_controller_sdk")
    fake_sdk.Board = _FakeBoard
    sys.modules["ros_robot_controller_sdk"] = fake_sdk


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def show_all(safe_arm):
    """Print every joint's last sent position, in poses.py order."""
    print("  Current positions (gripper, wrist, forearm, shoulder, base):")
    for name in ORDER:
        print(f"    {name} (ID {IDS[name]}): {safe_arm.positions.get(IDS[name], '?')}")
    values = ", ".join(str(safe_arm.positions.get(IDS[n], "?")) for n in ORDER)
    print(f"  As one line: {values}")


def high_at(base, gripper):
    """The lift height at a given base position, with a given gripper value."""
    return [("gripper", gripper)] + HIGH + [("base", base)]


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Start at a named pose, then jog one joint at a time.")
    parser.add_argument("pose", help="the pose to start from, e.g. stack_hover")
    parser.add_argument("--dry-run", action="store_true", help="print the moves without moving the arm")
    args = parser.parse_args()

    if args.dry_run:
        use_pretend_board()

    # Imported here, AFTER the pretend board is in place for a dry run.
    import safe_arm
    import poses

    if args.dry_run:
        safe_arm.time = types.SimpleNamespace(sleep=lambda seconds: None)
        print("DRY RUN: nothing will move.")

    if args.pose not in poses.POSES:
        print(f"Unknown pose {args.pose!r}. Known poses: {', '.join(poses.POSES)}")
        return 1

    start = dict(poses.POSES[args.pose])
    if set(start) != set(ORDER):
        print(f"{args.pose!r} does not set all five joints. Pick a full pose, e.g. stack_hover.")
        return 1

    safe_arm.connect()
    current = None  # the joint being jogged (None = not chosen yet)
    try:
        # Get to the start pose safely: home, up high at its base, then the pose.
        print(f"Going to '{args.pose}': home -> up high at base {start['base']} -> {args.pose}")
        poses.go_to("home", seconds=POSE_SECONDS)
        safe_arm.move_many(high_at(start["base"], start["gripper"]), POSE_SECONDS)
        poses.go_to(args.pose, seconds=POSE_SECONDS)
        print(f"At '{args.pose}'.")
        show_all(safe_arm)
        print(HELP)

        while True:
            if current:
                prompt = f"[{NAMES[current]} {safe_arm.positions[current]}] > "
            else:
                prompt = "[no joint] > "
            cmd = input(prompt).strip().lower()

            try:
                if cmd in ("1", "2", "3", "4", "5"):
                    current = int(cmd)
                    low, high = safe_arm.LIMITS[current]
                    print(f"  Now jogging {NAMES[current]} (ID {current}), safe range {low}-{high}.")

                elif cmd in ("a", "d"):
                    if current is None:
                        print("  Choose a joint first (1-5).")
                        continue
                    target = safe_arm.positions[current] + (STEP if cmd == "d" else -STEP)
                    safe_arm.move(current, target, seconds=JOG_SECONDS)
                    print(f"  {NAMES[current]} (ID {current}) -> {target}")

                elif cmd == "o":
                    safe_arm.move("gripper", 1800, seconds=1.0)
                    print("  gripper -> 1800 (wide open)")

                elif cmd == "g":
                    safe_arm.move("gripper", poses.GRIP, seconds=1.0)
                    print(f"  gripper -> {poses.GRIP} (GRIP)")

                elif cmd == "p":
                    show_all(safe_arm)

                elif cmd == "?":
                    print(HELP)

                elif cmd == "q":
                    break

                elif cmd:
                    print("  Unknown command. Type ? for help.")

            except safe_arm.UnsafeMoveError as error:
                # Outside the safe limits: nothing was sent.
                print(f"  Refused: {error}. Nothing sent.")

        # Quitting: show the final numbers, then offer the safe way home.
        show_all(safe_arm)
        answer = input("Go back home now (up high first, then home)? Enter = yes, n = stay here: ")
        if answer.strip().lower() != "n":
            here = safe_arm.positions
            grip_now = here[IDS["gripper"]]
            safe_arm.move_many(high_at(here[IDS["base"]], grip_now), POSE_SECONDS)
            # Home for the arm, but the gripper stays where it is: if it is
            # holding a block, home's 1500 would squeeze it far too hard.
            home_arm = [(j, p) for j, p in poses.POSES["home"] if j != "gripper"]
            safe_arm.move_many([("gripper", grip_now)] + home_arm, POSE_SECONDS)
            print(f"Back at home (gripper left at {grip_now}; open it with jog.py or by hand).")
        return 0

    except KeyboardInterrupt:
        # Ctrl+C stops new commands. A move already sent may still finish.
        print("\nStopped by Ctrl+C. No more moves will be sent.")
        show_all(safe_arm)
        return 1

    finally:
        # Always close the connection, even after an error.
        safe_arm.close()


if __name__ == "__main__":
    sys.exit(main())
