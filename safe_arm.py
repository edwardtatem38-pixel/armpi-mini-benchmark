# =============================================================================
# safe_arm.py
# -----------------------------------------------------------------------------
# A small "toolbox" for moving the Hiwonder ArmPi mini SAFELY.
#
# Other scripts import this file instead of talking to the board directly:
#
#     import safe_arm
#     safe_arm.connect()
#     safe_arm.move("wrist", 1600)
#     safe_arm.close()
#
# Every move is checked against each joint's recorded limits first.
# If a move is out of range, it is REFUSED: nothing is sent, and an
# UnsafeMoveError is raised so the mistake is obvious straight away.
#
# This file does nothing on its own. Run a script that imports it,
# such as test_safe_arm.py.
# =============================================================================

import sys   # lets us tell Python where to find Hiwonder's library
import time  # lets us pause while servos move

# Hiwonder's library sits inside the ArmPi-FPV folder (it works with our TurboPi HAT).
sys.path.insert(0, "/home/etatem38/ArmPi-FPV/src/ros_robot_controller/src/ros_robot_controller")
import ros_robot_controller_sdk as rrc

# -----------------------------------------------------------------------------
# Settings
# -----------------------------------------------------------------------------

# The servo's own full range (0-180 degrees). Our joints never get close to
# this, but it acts as a second safety net in case a limit below is mistyped.
SERVO_MIN = 500
SERVO_MAX = 2500

# Shortest move time allowed, in seconds, so no script can snap a joint instantly.
MIN_MOVE_TIME = 0.3

# Joint names and their servo IDs (found with the nudge test).
JOINTS = {"gripper": 1, "wrist": 2, "forearm": 3, "shoulder": 4, "base": 5}

# Safe (low, high) limits for each servo ID, measured with jog.py.
# To widen a joint later, change its line here (and record why in the report).
LIMITS = {
    1: (1500, 1800),  # gripper: 1500 = closed, 1800 = wide open (reach session)
    2: (700, 1800),   # wrist:    tested down to 700 in the reach session
    3: (1200, 2075),  # forearm:  tested up to 2075 in the reach session
    4: (1200, 2150),  # shoulder: tested up to 2150 in the reach session
    5: (550, 1800),   # base:     550 = turned to the Stacking area (Benchmark 2).
                      #           550 is near the servo's end (500): if it buzzes
                      #           there, try 575 or 600 instead.
}

# Check the table itself when this file is loaded, so a typo like 18000
# instead of 1800 is caught before anything can move.
for _id, (_low, _high) in LIMITS.items():
    if not (SERVO_MIN <= _low < _high <= SERVO_MAX):
        raise ValueError(f"LIMITS for servo {_id} look wrong: {_low}-{_high}")

# -----------------------------------------------------------------------------
# State
# -----------------------------------------------------------------------------

_board = None   # the connection to the board (None until connect() is called)
positions = {}  # last position SENT to each servo ID (servos cannot report back)


class UnsafeMoveError(Exception):
    """Raised when a move is refused because it is unknown or out of range."""


# -----------------------------------------------------------------------------
# Connect and close
# -----------------------------------------------------------------------------
def connect():
    """Open the serial connection to the TurboPi HAT (same setup as all_joints.py)."""
    global _board
    if _board is None:
        _board = rrc.Board(device="/dev/ttyAMA0", baudrate=1000000)
        time.sleep(0.5)  # give the connection a moment to be ready
    return _board


def close():
    """Close the connection cleanly so the port is free for the next script."""
    global _board
    if _board is not None:
        _board.port.close()
        _board = None


# -----------------------------------------------------------------------------
# Checking a target
# -----------------------------------------------------------------------------
def check(joint, pos):
    """
    Check one target without moving anything.
    joint can be a name ("wrist") or a servo ID (2).
    Returns the servo ID if the target is safe; raises UnsafeMoveError if not.
    """
    # Turn a joint name into its servo ID.
    if isinstance(joint, str):
        if joint.lower() not in JOINTS:
            raise UnsafeMoveError(f"Unknown joint name: {joint!r}")
        servo_id = JOINTS[joint.lower()]
    else:
        servo_id = joint

    if servo_id not in LIMITS:
        raise UnsafeMoveError(f"Unknown servo ID: {servo_id!r}")

    # Positions must be whole numbers (e.g. 1600, not 1600.5 or "1600").
    if isinstance(pos, bool) or not isinstance(pos, int):
        raise UnsafeMoveError(f"Position must be a whole number, got {pos!r}")

    # Second safety net: never outside the servo's own range.
    if not (SERVO_MIN <= pos <= SERVO_MAX):
        raise UnsafeMoveError(f"{pos} is outside the servo range {SERVO_MIN}-{SERVO_MAX}")

    # Main check: inside this joint's recorded safe limits.
    low, high = LIMITS[servo_id]
    if not (low <= pos <= high):
        raise UnsafeMoveError(f"servo {servo_id}: {pos} is outside its safe limits {low}-{high}")

    return servo_id


# -----------------------------------------------------------------------------
# Moving
# -----------------------------------------------------------------------------
def move_many(targets, seconds=1.0):
    """
    Move several joints together, e.g. move_many([("wrist", 1600), ("base", 1400)]).
    EVERY target is checked first. If any one is unsafe, nothing moves at all.
    """
    if _board is None:
        raise RuntimeError("Not connected. Call safe_arm.connect() first.")

    # Check everything before sending anything.
    commands = []
    used = set()
    for joint, pos in targets:
        servo_id = check(joint, pos)
        if servo_id in used:
            raise UnsafeMoveError(f"servo {servo_id} appears twice in one move")
        used.add(servo_id)
        commands.append([servo_id, pos])

    if not commands:
        return

    # Never faster than the minimum move time.
    seconds = max(seconds, MIN_MOVE_TIME)

    # All checks passed: send one command for all the joints together.
    _board.pwm_servo_set_position(seconds, commands)

    # Wait for the move to finish. The servos do not tell us when they arrive.
    time.sleep(seconds + 0.2)

    # Remember what we sent.
    for servo_id, pos in commands:
        positions[servo_id] = pos


def move(joint, pos, seconds=1.0):
    """Move one joint, e.g. move("wrist", 1600). Refused if out of range."""
    move_many([(joint, pos)], seconds)
