# =============================================================================
# test_safe_arm.py
# -----------------------------------------------------------------------------
# Checks that the safe_arm toolbox works:
#   1. Safe moves on the wrist go through (big, slow moves so they are easy to see).
#   2. An out-of-range move (1900) is refused, and nothing moves.
#   3. A group move with one bad target is refused, and nothing moves.
# Keep this file in the same folder as safe_arm.py (/home/etatem38).
# Keep the area clear and watch the wrist.
# =============================================================================

import safe_arm  # our toolbox, with the limits built in

MOVE_SECONDS = 2.0  # slow moves, so they are easy to watch

safe_arm.connect()

try:
    # --- 1. Safe moves -------------------------------------------------------
    # 1300 to 1700 is about 36 degrees of travel, all inside the wrist's 1200-1800 limits.
    for pos in (1500, 1700, 1300, 1500):
        input(f"Press Enter to move the wrist to {pos} (allowed)...")
        safe_arm.move("wrist", pos, seconds=MOVE_SECONDS)
        print(f"  sent wrist -> {pos}")

    # --- 2. Refused single move ---------------------------------------------
    print("\nNow asking the wrist for 1900 (outside 1200-1800). It should NOT move.")
    try:
        safe_arm.move("wrist", 1900, seconds=MOVE_SECONDS)
        print("  PROBLEM: the move was not refused. Stop and check safe_arm.py.")
    except safe_arm.UnsafeMoveError as error:
        print(f"  Refused as expected: {error}")

    # --- 3. Refused group move ----------------------------------------------
    print("\nNow a group move: wrist to 1700 (fine) and gripper to 1400 (too far closed).")
    print("Because one target is unsafe, NOTHING should move, not even the wrist.")
    try:
        safe_arm.move_many([("wrist", 1700), ("gripper", 1400)], seconds=MOVE_SECONDS)
        print("  PROBLEM: the group move was not refused. Stop and check safe_arm.py.")
    except safe_arm.UnsafeMoveError as error:
        print(f"  Refused as expected: {error}")

    print("\nDone. The wrist should be resting at 1500.")
    print("Last positions sent:", safe_arm.positions)

except KeyboardInterrupt:
    # Ctrl+C stops new commands. A move already sent may still finish.
    print("\nStopped. No more moves will be sent.")

finally:
    # Always close the connection, even after an error.
    safe_arm.close()
