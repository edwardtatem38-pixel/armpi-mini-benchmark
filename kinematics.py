# =============================================================================
# kinematics.py
# -----------------------------------------------------------------------------
# Simple geometry for the ArmPi mini: turns servo values into a gripper
# position, and a gripper position back into servo values.
#
#   forward(wrist, forearm, shoulder) -> (reach_cm, height_cm, tilt_deg)
#   inverse(reach_cm, height_cm, tilt_deg) -> (wrist, forearm, shoulder)
#
# reach  = how far the gripper tip is from the centre of the base (cm)
# height = how high the gripper tip is above the table (cm)
# tilt   = gripper angle: 0 = level, -90 = pointing straight down
#
# This file ONLY works out numbers. Nothing here moves the arm or talks to
# the board, so it runs anywhere, even with no arm connected. A pose worked
# out with it goes into poses.py like any measured pose, where it is checked
# against the limits in safe_arm.py before the arm can use it.
#
# The base and gripper are not included: the base only turns the whole arm,
# and the gripper does not change where the tip is.
#
# It was used to line up the 3-block tower (December 2026): forward() showed
# that the layers reached 17.2, 14.9 and 18.4 cm from the base, and inverse()
# worked out a first guess for layer 2. Servo play and sag make it a few
# millimetres to a centimetre off, so check every calculated pose by hand
# (jog_pose.py) before using it.
#
# Try it:  python3 test_kinematics.py
# =============================================================================

from math import sin, cos, acos, atan2, hypot, radians, degrees

# -----------------------------------------------------------------------------
# The arm's measurements
# -----------------------------------------------------------------------------
# Link lengths in cm, from Hiwonder's ArmPi mini code (the only vendor
# numbers used in this project). Measured between joint centres.
L1 = 8.80   # table to the shoulder joint
L2 = 5.80   # shoulder joint to elbow (forearm) joint
L3 = 6.20   # elbow joint to wrist joint
L4 = 9.50   # wrist joint to the tip of the closed gripper

# PWM 500-2500 covers 0-180 degrees, so one degree is about 11.1 steps.
STEPS_PER_DEGREE = 2000 / 180
CENTRE = 1500  # every joint's middle position (the arm points straight up)


def forward(wrist, forearm, shoulder):
    """Servo values -> (reach_cm, height_cm, tilt_deg), rounded."""
    # Each angle is measured from level (0) and goes up to 90 = straight up.
    # At 1500 the shoulder points straight up; higher values lean it out.
    a2 = 90 - (shoulder - CENTRE) / STEPS_PER_DEGREE  # shoulder link
    # The forearm and wrist bend relative to the link before them.
    a3 = a2 - (forearm - CENTRE) / STEPS_PER_DEGREE   # forearm link
    a4 = a3 + (wrist - CENTRE) / STEPS_PER_DEGREE     # gripper (= tilt)

    # Each link adds length x cos(angle) to the reach, length x sin to the height.
    reach = (L2 * cos(radians(a2)) + L3 * cos(radians(a3))
             + L4 * cos(radians(a4)))
    height = (L1 + L2 * sin(radians(a2)) + L3 * sin(radians(a3))
              + L4 * sin(radians(a4)))
    return round(reach, 2), round(height, 2), round(a4, 1)


def inverse(reach, height, tilt):
    """(reach_cm, height_cm, tilt_deg) -> (wrist, forearm, shoulder).

    Returns None if the arm cannot reach that point at that tilt.
    """
    # 1. Step back from the gripper tip to the wrist joint.
    wx = reach - L4 * cos(radians(tilt))        # wrist joint, out from the base
    wz = height - L1 - L4 * sin(radians(tilt))  # wrist joint, above the shoulder
    d = hypot(wx, wz)                           # shoulder joint to wrist joint
    if d > L2 + L3 or d < abs(L2 - L3):
        return None  # too far (or too close): no triangle can be made

    # 2. Law of cosines on the shoulder - elbow - wrist triangle.
    elbow = acos((L2**2 + L3**2 - d**2) / (2 * L2 * L3))
    bend = 180 - degrees(elbow)                 # how far the forearm bends
    lift = degrees(atan2(wz, wx)                # shoulder link angle
                   + acos((d**2 + L2**2 - L3**2) / (2 * L2 * d)))

    # 3. Angles -> PWM values (the reverse of forward()).
    wrist = round(CENTRE + (tilt - lift + bend) * STEPS_PER_DEGREE)
    forearm = round(CENTRE + bend * STEPS_PER_DEGREE)
    shoulder = round(CENTRE + (90 - lift) * STEPS_PER_DEGREE)
    return wrist, forearm, shoulder


def to_jog_steps(values, step=25):
    """Round servo values to the nearest jog_pose.py step (25 by default)."""
    return tuple(int(round(v / step) * step) for v in values)
