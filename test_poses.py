# =============================================================================
# test_poses.py
# -----------------------------------------------------------------------------
# Checks that poses.py works:
#   1. Goes to "home" (every joint at 1500, gripper closed).
#   2. Opens and closes the gripper.
#   3. Goes back to "home".
#   4. Asks for a pose that does not exist. It is refused, and nothing moves.
# Keep this file in the same folder as safe_arm.py and poses.py (/home/etatem38).
#
# IMPORTANT: the first move to "home" moves ALL joints at once. The servos
# cannot report where they are, so after power-up a joint may jump straight
# to its target. Support the arm, keep the area clear, and keep a hand
# near the power switch.
# =============================================================================

import safe_arm  # our toolbox, with the limits built in
import poses     # the named poses

MOVE_SECONDS = 3.0  # slow moves, so they are easy to watch

safe_arm.connect()

try:
    # --- 1. First move: home -------------------------------------------------
    input("Press Enter to go to 'home' (ALL joints move to 1500)...")
    poses.go_to("home", seconds=MOVE_SECONDS)
    print("  sent home")

    # Answers the open question: does the board ignore the first command?
    answer = input("Did the arm move (or was it already at home)? Type y, n or already: ")
    print(f"  noted: {answer}")

    # --- 2. Gripper ----------------------------------------------------------
    for name in ("gripper_open", "gripper_closed"):
        input(f"Press Enter to go to '{name}'...")
        poses.go_to(name, seconds=MOVE_SECONDS)
        print(f"  sent {name}")

    # --- 3. Back home --------------------------------------------------------
    input("Press Enter to go back to 'home'...")
    poses.go_to("home", seconds=MOVE_SECONDS)
    print("  sent home")

    # --- 4. Refused pose -----------------------------------------------------
    print("\nNow asking for a pose called 'dance' that does not exist. Nothing should move.")
    try:
        poses.go_to("dance")
        print("  PROBLEM: the pose was not refused. Stop and check poses.py.")
    except safe_arm.UnsafeMoveError as error:
        print(f"  Refused as expected: {error}")

    print("\nDone. The arm should be resting at home.")
    print("Last positions sent:", safe_arm.positions)

except KeyboardInterrupt:
    # Ctrl+C stops new commands. A move already sent may still finish.
    print("\nStopped. No more moves will be sent.")

finally:
    # Always close the connection, even after an error.
    safe_arm.close()
