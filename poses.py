# =============================================================================
# poses.py
# -----------------------------------------------------------------------------
# Named poses for the Hiwonder ArmPi mini: saved arm positions with names,
# so a script can say go_to("home") instead of listing five numbers.
#
#     import safe_arm
#     import poses
#     safe_arm.connect()
#     poses.go_to("home")
#     safe_arm.close()
#
# Every pose is sent through safe_arm.move_many(), so it is checked against
# the joint limits before anything moves. Poses are also checked once when
# this file is loaded, so a bad number is caught before the arm is touched.
#
# This file does nothing on its own. Run a script that imports it,
# such as test_poses.py.
# =============================================================================

import safe_arm  # our toolbox: limits, check() and move_many()

# -----------------------------------------------------------------------------
# The poses
# -----------------------------------------------------------------------------
# Each pose is a list of (joint, position) pairs.
# A pose only moves the joints it lists; the others stay where they are.
# To add a pose: find the positions with jog.py, then add a line here.

# How hard the gripper squeezes a block, used by "grab" and "lift".
# Lower = tighter (1500 = fully closed). 1650 only just touched the block and
# dropped it, so we try 1625. If the gripper buzzes, go back up by 25.
GRIP = 1625

POSES = {
    # Safe resting position: every joint centred, gripper closed.
    "home": [
        ("gripper", 1500),
        ("wrist", 1500),
        ("forearm", 1500),
        ("shoulder", 1500),
        ("base", 1500),
    ],
    # Arm leaning out over the blocks, gripper level and part open, camera
    # facing the work area. Found with jog.py; the step before reaching down.
    "ready": [
        ("gripper", 1650),
        ("wrist", 1200),
        ("forearm", 1700),
        ("shoulder", 1600),
        ("base", 1500),
    ],
    # Gripper pointing straight down, fingertips just above the table on the
    # "+" square, wide open around a block. Found with jog.py.
    "reach": [
        ("gripper", 1800),
        ("wrist", 1125),
        ("forearm", 2075),
        ("shoulder", 2150),
        ("base", 1500),
    ],
    # The same as reach, with the gripper closed on the block. 1650 only just
    # touched the block and it slipped out when lifted, so it squeezes to GRIP.
    "grab": [
        ("gripper", GRIP),
        ("wrist", 1125),
        ("forearm", 2075),
        ("shoulder", 2150),
        ("base", 1500),
    ],
    # The ready arm position, but the gripper keeps squeezing at GRIP, so the
    # block stays held on the way up. (Going to "ready" would loosen it to 1650.)
    "lift": [
        ("gripper", GRIP),
        ("wrist", 1200),
        ("forearm", 1700),
        ("shoulder", 1600),
        ("base", 1500),
    ],
    # The ready arm position with the gripper still WIDE OPEN. Used after
    # letting go: the arm lifts clear of the block first, then closes at
    # "ready". (Going straight from reach to ready closed the fingers on the
    # way up and dragged the block off the "+" square.)
    "rise": [
        ("gripper", 1800),
        ("wrist", 1200),
        ("forearm", 1700),
        ("shoulder", 1600),
        ("base", 1500),
    ],
    # Gripper only (1650 = holds a block, 1500 = closed).
    "gripper_open": [("gripper", 1650)],
    "gripper_closed": [("gripper", 1500)],
}

# Check every pose when this file is loaded. check() only checks, it never
# moves anything, so this is safe to do before connecting.
for _name, _targets in POSES.items():
    for _joint, _pos in _targets:
        safe_arm.check(_joint, _pos)


# -----------------------------------------------------------------------------
# Moving to a pose
# -----------------------------------------------------------------------------
def go_to(name, seconds=2.0):
    """Move to a named pose, e.g. go_to("home"). All its joints move together."""
    if name not in POSES:
        raise safe_arm.UnsafeMoveError(f"Unknown pose: {name!r}. Known poses: {', '.join(POSES)}")
    safe_arm.move_many(POSES[name], seconds)
