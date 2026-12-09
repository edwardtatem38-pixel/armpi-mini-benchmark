# =============================================================================
# test_reach.py
# -----------------------------------------------------------------------------
# Checks the "reach" pose found with jog.py:
#   home -> ready -> reach -> ready -> home, waiting for Enter before each move.
# Keep this file in the same folder as safe_arm.py and poses.py (/home/etatem38).
#
# FIRST RUN: take the block OFF the "+" square, so nothing can be pushed while
# you watch the path down. Once the path looks safe, put the block on the "+"
# and run it again to see the fingers go around it.
#
# Quit jog.py first (type q): only one script can use the board at a time.
# Reach holds the arm stretched out, the hardest work for the shoulder and
# forearm. Keep a hand near the power switch, and listen for humming.
# =============================================================================

import safe_arm  # our toolbox, with the limits built in
import poses     # the named poses, including "ready" and "reach"

MOVE_SECONDS = 3.0  # slow moves, so they are easy to watch

safe_arm.connect()

try:
    for name in ("home", "ready", "reach", "ready", "home"):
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
