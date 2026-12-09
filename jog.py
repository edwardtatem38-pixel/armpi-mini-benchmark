# =============================================================================
# jog.py
# -----------------------------------------------------------------------------
# Jog (nudge) one joint of the Hiwonder ArmPi mini at a time, 25 steps per
# command, so you can find each joint's safe LOW and HIGH positions.
#
# How it works:
#   - You type a short command and press Enter.
#   - The script sends a small move to ONE servo, then waits for your next command.
#   - When a joint is as far as it should safely go, you record that position.
#   - When you quit, it prints every limit you recorded.
#
# Important facts about this arm:
#   - The ArmPi mini uses PWM servos, so we use pwm_servo_set_position
#     (NOT bus_servo_set_position, which does nothing on this arm).
#   - PWM servos cannot report their position. The script only knows the last
#     position it SENT, not where the servo actually is.
#   - Pulse values: 500-2500 covers the servo's full 0-180 degrees,
#     1500 is about the middle (90 degrees), and 1 degree is about 11 units.
#
# Safety:
#   - Keep the area around the arm clear.
#   - Watch the joint you are moving.
#   - Cut power if a servo strains, buzzes, or something is about to touch.
# =============================================================================

import sys   # lets us tell Python where to find Hiwonder's library
import time  # lets us pause while a servo moves

# Hiwonder's library is stored inside the ArmPi-FPV folder. Even though that
# folder is for a different arm, the library itself works with our TurboPi HAT.
sys.path.insert(0, "/home/etatem38/ArmPi-FPV/src/ros_robot_controller/src/ros_robot_controller")
import ros_robot_controller_sdk as rrc

# -----------------------------------------------------------------------------
# Settings
# -----------------------------------------------------------------------------

# Servo ID for each joint, found earlier with the nudge test.
# The number on the left is the servo ID; the word is the joint name.
JOINTS = {1: "gripper", 2: "wrist", 3: "forearm", 4: "shoulder", 5: "base"}

CENTER = 1500      # starting position for every joint (about the servo's middle)
STEP = 25          # how far one 'a' or 'd' command moves (25 units = about 2 degrees)

# Safety window: the script refuses any move outside these two values.
# These are cautious bounds from the report, NOT measured joint limits.
# To widen the range later (only once approved), change these two lines,
# for example to 1200 and 1800.
LOW_LIMIT = 1200
HIGH_LIMIT = 1800

MOVE_TIME = 0.3    # seconds each small move takes

# Text shown at the start, and whenever you type '?'
HELP = """
Commands (type one, then press Enter):
  1-5   choose a joint (1 gripper, 2 wrist, 3 forearm, 4 shoulder, 5 base)
  a     move down by 25
  d     move up by 25
  l     record the current position as this joint's safe LOW
  h     record the current position as this joint's safe HIGH
  p     show the last position sent to each joint
  ?     show this help
  q     quit
"""

# -----------------------------------------------------------------------------
# Connect to the arm
# -----------------------------------------------------------------------------

# Open the serial connection from the Pi to the TurboPi HAT.
# /dev/ttyAMA0 is the serial port on the Pi's GPIO pins, where the HAT sits.
board = rrc.Board(device="/dev/ttyAMA0", baudrate=1000000)
time.sleep(0.5)  # give the connection a moment to be ready

# -----------------------------------------------------------------------------
# Memory for this session
# -----------------------------------------------------------------------------

# positions remembers the LAST position we sent to each joint, e.g. {2: 1525}.
# We need this because the servos cannot tell us where they are.
positions = {}

# limits stores the safe LOW/HIGH values you record, e.g. {2: {"low": 1400, "high": 1600}}.
limits = {}


# -----------------------------------------------------------------------------
# The move function: the ONLY place that sends commands to the servos
# -----------------------------------------------------------------------------
def move(servo_id, pos):
    """Send one joint to a position, but only if it is inside the safety window."""

    # Safety check first: if the position is outside the window, send nothing.
    if pos < LOW_LIMIT or pos > HIGH_LIMIT:
        print(f"  Refused: {pos} is outside {LOW_LIMIT}-{HIGH_LIMIT}. Nothing sent.")
        return

    # Send the command: first value is the move time in seconds,
    # then a list of [servo ID, position] pairs (here just one servo).
    board.pwm_servo_set_position(MOVE_TIME, [[servo_id, pos]])

    # Wait a little longer than the move takes. The servo will not tell us
    # when it has arrived, so we just give it enough time.
    time.sleep(MOVE_TIME + 0.2)

    # Remember where we sent this joint, and show it on screen.
    positions[servo_id] = pos
    print(f"  {JOINTS[servo_id]} (ID {servo_id}) -> {pos}")


# -----------------------------------------------------------------------------
# Main loop: read a command, act on it, repeat until 'q'
# -----------------------------------------------------------------------------

current = None  # the joint being jogged right now (None = no joint chosen yet)
print(HELP)

try:
    while True:
        # Build the prompt, e.g. "[wrist 1525] > " or "[no joint] > "
        prompt = f"[{JOINTS[current]} {positions[current]}] > " if current else "[no joint] > "

        # Wait for you to type something and press Enter.
        # strip() removes spaces; lower() makes 'D' and 'd' the same.
        cmd = input(prompt).strip().lower()

        # --- Choose a joint (1-5) ---------------------------------------------
        if cmd in ("1", "2", "3", "4", "5"):
            servo_id = int(cmd)  # turn the text "2" into the number 2

            # If we have never moved this joint, we don't know where it is.
            if servo_id not in positions:
                # First move after power-on: the board doesn't know where the servo is,
                # so it may jump to 1500 quickly instead of moving slowly.
                answer = input(f"  {JOINTS[servo_id]} will go to {CENTER} and may jump. "
                               "Press Enter to continue, or type n to cancel: ")
                if answer.strip().lower() == "n":
                    print("  Cancelled.")
                    continue  # go back to the prompt without moving
                move(servo_id, CENTER)

            current = servo_id
            print(f"  Now jogging {JOINTS[current]} (ID {current}).")

        # --- Move or record (a, d, l, h) --------------------------------------
        elif cmd in ("a", "d", "l", "h"):
            # These commands need a joint to work on.
            if current is None:
                print("  Choose a joint first (1-5).")
                continue

            if cmd == "a":
                # Move down one step from the last position we sent.
                move(current, positions[current] - STEP)
            elif cmd == "d":
                # Move up one step from the last position we sent.
                move(current, positions[current] + STEP)
            elif cmd == "l":
                # Record the current position as this joint's safe LOW limit.
                # setdefault creates an empty record for the joint if it has none yet.
                limits.setdefault(current, {})["low"] = positions[current]
                print(f"  Recorded {JOINTS[current]} LOW = {positions[current]}")
            elif cmd == "h":
                # Record the current position as this joint's safe HIGH limit.
                limits.setdefault(current, {})["high"] = positions[current]
                print(f"  Recorded {JOINTS[current]} HIGH = {positions[current]}")

        # --- Show positions ---------------------------------------------------
        elif cmd == "p":
            if not positions:
                print("  No moves sent yet.")
            # sorted() lists the joints in ID order: 1, 2, 3...
            for servo_id, pos in sorted(positions.items()):
                print(f"  {JOINTS[servo_id]} (ID {servo_id}): {pos}")

        # --- Help -------------------------------------------------------------
        elif cmd == "?":
            print(HELP)

        # --- Quit -------------------------------------------------------------
        elif cmd == "q":
            break  # leave the loop; the 'finally' section below still runs

        # --- Anything else ----------------------------------------------------
        else:
            print("  Unknown command. Type ? for help.")

except KeyboardInterrupt:
    # Ctrl+C stops new commands. A move already sent may still finish.
    print("\nStopped. No more moves will be sent.")

finally:
    # This section ALWAYS runs: after 'q', after Ctrl+C, or after an error.

    # Print a summary of the limits you recorded, so you can copy them into your report.
    print("\nRecorded limits:")
    if not limits:
        print("  None recorded.")
    for servo_id, rec in sorted(limits.items()):
        # rec.get('low', '-') shows '-' if that limit was never recorded.
        print(f"  {JOINTS[servo_id]} (ID {servo_id}): low={rec.get('low', '-')}  high={rec.get('high', '-')}")

    # Close the serial connection cleanly so the port is free for the next script.
    board.port.close()
