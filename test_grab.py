# =============================================================================
# test_grab.py
# -----------------------------------------------------------------------------
# First pick-up: picks the block up from the "+" square, lifts it, puts it back
# down and lets go. Waits for Enter before each move.
# After letting go it does "rise" (gripper still open) before "ready", so the
# fingers do not close on the block and drag it on the way up.
# Keep this file in the same folder as safe_arm.py and poses.py (/home/etatem38).
#
# Before running:
#   - Quit jog.py first (type q): only one script can use the board at a time.
#   - Put the block squarely inside the "+" square outline.
#   - Keep a hand near the power switch. Listen for the gripper buzzing while
#     it holds the block. If it buzzes, press Ctrl+C: the grip is too tight.
#   - If the block slips out while lifting, the grip needs to be tighter:
#     lower GRIP in poses.py by 25.
#   - Don't open jog.py while the arm is holding the block: selecting the
#     gripper there sends it to 1500 (fully closed).
# =============================================================================

import safe_arm  # our toolbox, with the limits built in
import poses     # the named poses, including "reach", "grab" and "lift"

MOVE_SECONDS = 3.0  # slow moves, so they are easy to watch

# Each step is (pose name, what it should do), so you know what to watch for.
STEPS = [
    ("home",  "start position"),
    ("ready", "lean out over the blocks"),
    ("reach", "go down, gripper wide open around the block"),
    ("grab",  "squeeze the block. LISTEN before the next Enter: buzzing = Ctrl+C"),
    ("lift",  "LIFT: the block should come up with the gripper"),
    ("grab",  "lower the block back onto the \"+\" square"),
    ("reach", "let go: open the gripper"),
    ("rise",  "lift clear of the block, gripper still open"),
    ("ready", "close the gripper, high above the block"),
    ("home",  "finish"),
]

safe_arm.connect()

try:
    for name, what in STEPS:
        input(f"Press Enter to go to '{name}' ({what})...")
        poses.go_to(name, seconds=MOVE_SECONDS)
        print(f"  sent {name}")

    print("\nDone. The arm should be resting at home, the block back on the \"+\".")
    print("Last positions sent:", safe_arm.positions)

except KeyboardInterrupt:
    # Ctrl+C stops new commands. A move already sent may still finish.
    print("\nStopped. No more moves will be sent.")

finally:
    # Always close the connection, even after an error.
    safe_arm.close()
