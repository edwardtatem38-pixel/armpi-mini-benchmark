# =============================================================================
# test_ready.py
# -----------------------------------------------------------------------------
# Checks the "ready" pose found with jog.py:
#   1. Goes to "home" (every joint at 1500, gripper closed).
#   2. Goes to "ready" (arm leaning out over the blocks, gripper open).
#   3. Goes back to "home".
#   4. Does ready and home once more, so you can watch it twice.
# Keep this file in the same folder as safe_arm.py and poses.py (/home/etatem38).
#
# Quit jog.py first (type q): only one script can use the board at a time.
# Each move uses all five joints at once. Keep the area clear and keep a
# hand near the power switch.
# =============================================================================

import safe_arm  # our toolbox, with the limits built in
import poses     # the named poses, including "ready"

MOVE_SECONDS = 3.0  # slow moves, so they are easy to watch

safe_arm.connect()

try:
    # home -> ready -> home, twice. Each move waits for Enter.
    for name in ("home", "ready", "home", "ready", "home"):
        input(f"Press Enter to go to '{name}'...")
        poses.go_to(name, seconds=MOVE_SECONDS)
        print(f"  sent {name}")

    print("\nDone. The arm should be resting at home.")
    print("Last positions sent:", safe_arm.positions)

except KeyboardInterrupt:
    # Ctrl+C stops new commands. A move already sent may still finish.
    print("\nStopped. No more moves will be sent.")

finally:
    # Always close the connection, even after an error.
    safe_arm.close()
