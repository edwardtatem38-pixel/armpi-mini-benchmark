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
# dropped it, so we tried 1625. The block still slipped out during the carry
# turn, so 1600 squeezed one step harder, then 1575 one more. If the gripper
# buzzes loudly or gets warm, go back up by 25.
GRIP = 1575

# Base position that points the arm at the Stacking area, found with jog.py.
# 550 is near the end of the servo's range (500). If the base buzzes or clicks
# there, raise this to 575 or 600: the block still lands inside the square.
STACK_BASE = 550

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
    # Low reach (December 2026), found with jog_pose.py: the shoulder leans
    # further out and the forearm stays straighter, so the fingers hang
    # straight down and reach low on the block. More of each finger touches
    # the block, for more grip. The old reach (1800, 1125, 2075, 2150, 1500)
    # pinched the block near its top with the fingertips, and it spun.
    # The shoulder (2450) is near the servo's end: if it buzzes, try 2425.
    "reach": [
        ("gripper", 1800),
        ("wrist", 925),
        ("forearm", 1600),
        ("shoulder", 2450),
        ("base", 1500),
    ],
    # The same as reach, with the gripper closed on the block. 1650 only just
    # touched the block and it slipped out when lifted, so it squeezes to GRIP.
    "grab": [
        ("gripper", GRIP),
        ("wrist", 925),
        ("forearm", 1600),
        ("shoulder", 2450),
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
    # Lift, with the upper arm pulled in more upright (shoulder 1600 -> 1500),
    # so the block is closer to the base. Found with jog_pose.py. At lift
    # height the arm is stretched far out, the forearm servo works near its
    # limit holding a block, and during the turn it got pushed out of place
    # and jerked (even with no command sent to it). Tucked in, it works less.
    "tuck": [
        ("gripper", GRIP),
        ("wrist", 1200),
        ("forearm", 1700),
        ("shoulder", 1500),
        ("base", 1500),
    ],
    # Half-way lift: the block is lifted only about half way, so it moves and
    # swings less. Found with jog_pose.py: first worked out as half way
    # between "grab" and "lift" (shoulder 1875), which carried the block fine
    # but leaned the arm far out, and the forearm jerked during the turn. So
    # the shoulder was pulled in to 1775 (block closer to the base, still
    # clear of the controller board and the other blocks).
    "lift_low": [
        ("gripper", GRIP),
        ("wrist", 1150),
        ("forearm", 1875),
        ("shoulder", 1775),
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
    # --- Stacking area (Benchmark 2) ---------------------------------------
    # The base turns to STACK_BASE (550) only when the arm is up high and
    # tucked in, so the block and fingers stay clear of the other blocks.
    # Carrying the block: the "tuck" position, turned to the Stacking area.
    "carry": [
        ("gripper", GRIP),
        ("wrist", 1200),
        ("forearm", 1700),
        ("shoulder", 1500),
        ("base", STACK_BASE),
    ],
    # Carrying at half-way height: "lift_low", turned to the Stacking area.
    # Used by stack_block.py (one block on an empty Stacking area). Not for
    # stack_tower.py: a low carry could hit the tower, so that one keeps
    # carrying up high ("carry").
    "carry_low": [
        ("gripper", GRIP),
        ("wrist", 1150),
        ("forearm", 1875),
        ("shoulder", 1775),
        ("base", STACK_BASE),
    ],
    # Lowered over the Stacking area, block just above the table.
    # stack_down with the shoulder pulled in by 100.
    # An estimate, not measured yet: check the clearance.
    # Old (high grab): GRIP, 1125, 1975, 2150, STACK_BASE.
    # 22 December 2026: moved in to match the new stack_down (below).
    # Was GRIP, 925, 1600, 2350.
    "stack_hover": [
        ("gripper", GRIP),
        ("wrist", 800),
        ("forearm", 1650),
        ("shoulder", 2350),
        ("base", STACK_BASE),
    ],
    # Block set down on the Stacking area, still held. The same arm position
    # as "grab", turned to STACK_BASE: the Stacking area is the same distance
    # from the base as the "+". With the old placing height the low-grabbed
    # block was let go in mid-air and fell. Old: GRIP, 1125, 2075, 2150.
    # 22 December 2026: re-measured with jog_pose.py from stack_down_1.
    # The "grab" copy put the block about half a block too far out, partly
    # outside the square, while layer 1 lands centred. This pose reaches
    # 14.8 cm from the base (kinematics maths), the same as layer 1 (14.9 cm);
    # the old one reached 17.2 cm. Was GRIP, 925, 1600, 2450.
    # Note: the shoulder is at its safe limit (2450).
    "stack_down": [
        ("gripper", GRIP),
        ("wrist", 800),
        ("forearm", 1650),
        ("shoulder", 2450),
        ("base", STACK_BASE),
    ],
    # Let go: gripper wide open, arm still down (stack_down, gripper open).
    # 22 December 2026: was 1800, 925, 1600, 2450.
    "stack_open": [
        ("gripper", 1800),
        ("wrist", 800),
        ("forearm", 1650),
        ("shoulder", 2450),
        ("base", STACK_BASE),
    ],
    # Lift clear of the block with the gripper still open (like "rise").
    "stack_rise": [
        ("gripper", 1800),
        ("wrist", 1200),
        ("forearm", 1700),
        ("shoulder", 1600),
        ("base", STACK_BASE),
    ],
    # --- Stacking layers 1 and 2 (Benchmark 2) -----------------------------
    # The poses above (stack_hover, stack_down, stack_open) are layer 0: the
    # block goes on the table. These put a block on top of 1 or 2 blocks.
    # The "down" poses were measured with jog_pose.py: a block was placed on
    # the stack by hand and the gripper closed on it at GRIP.
    #   layer 1 (on 1 block):  only the forearm changed, 2075 -> 1925.
    #   layer 2 (on 2 blocks): wrist, forearm and shoulder all changed, to
    #                          place the block straight on the stack.
    # The "hover" poses were NOT measured: they are the "down" pose with the
    # forearm 100 higher (lower number), so the block comes down onto the
    # stack from above. Check them in the first real run.
    # Layer 1 re-measured for the low grab (21 December 2026) with jog_pose.py
    # from stack_rise: block 2 held at GRIP, lowered and lined up on block 1.
    # The wrist angle (700) lines the block up with the one below.
    # Hover is an estimate: the down pose with the shoulder pulled in by 100.
    # Old (high grab): hover GRIP, 1125, 1825, 2150; down/open 1125, 1925, 2150.
    "stack_hover_1": [
        ("gripper", GRIP),
        ("wrist", 700),
        ("forearm", 1700),
        ("shoulder", 2175),
        ("base", STACK_BASE),
    ],
    # Measured: block held on top of 1 block.
    "stack_down_1": [
        ("gripper", GRIP),
        ("wrist", 700),
        ("forearm", 1700),
        ("shoulder", 2275),
        ("base", STACK_BASE),
    ],
    "stack_open_1": [
        ("gripper", 1800),
        ("wrist", 700),
        ("forearm", 1700),
        ("shoulder", 2275),
        ("base", STACK_BASE),
    ],
    # Layer 2 (22 December 2026): first calculated with the kinematics maths
    # (GRIP, 800, 2000, 1975), then measured with jog_pose.py from that
    # hover, holding block 3 on the green+red tower. Measured pose reaches
    # 15.0 cm from the base (tower: 14.9 cm), gripper at about -54 degrees.
    # The old values (from before the low grab) reached 18.4 cm and put the
    # block beside the tower (video, 21 December).
    # Old: hover GRIP, 975, 1675, 2000; down/open 975, 1775, 2000.
    # Hover: the down pose with the shoulder pulled in by 100 (about 2.4 cm
    # up). An estimate: check the clearance in the first run.
    "stack_hover_2": [
        ("gripper", GRIP),
        ("wrist", 850),
        ("forearm", 2075),
        ("shoulder", 1775),
        ("base", STACK_BASE),
    ],
    # Block held on top of 2 blocks (measured).
    "stack_down_2": [
        ("gripper", GRIP),
        ("wrist", 850),
        ("forearm", 2075),
        ("shoulder", 1875),
        ("base", STACK_BASE),
    ],
    "stack_open_2": [
        ("gripper", 1800),
        ("wrist", 850),
        ("forearm", 2075),
        ("shoulder", 1875),
        ("base", STACK_BASE),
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
