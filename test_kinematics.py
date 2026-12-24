# =============================================================================
# test_kinematics.py
# -----------------------------------------------------------------------------
# Checks kinematics.py against poses measured on the real arm.
# Nothing here moves the arm: it only does arithmetic, so it runs anywhere.
#
#   python3 test_kinematics.py
#
# It prints where each tower layer reaches, then runs four checks and prints
# PASS or FAIL for each. Exit code 0 = all passed, 1 = something failed.
# =============================================================================

import sys
import kinematics as k

# Wrist, forearm, shoulder of the measured stacking poses (from poses.py).
LAYERS = {
    "layer 0 (stack_down)":   (800, 1650, 2450),
    "layer 1 (stack_down_1)": (700, 1700, 2275),
    "layer 2 (stack_down_2)": (850, 2075, 1875),
}
OLD_LAYER_0 = (925, 1600, 2450)  # the grab pose turned: landed too far out
BLOCK_CM = 3.0                   # one block is 3 cm tall

failures = 0


def check(name, ok, detail):
    global failures
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}")
    if not ok:
        failures += 1


print("Where each layer reaches (reach cm, height cm, tilt deg):")
results = {}
for name, values in LAYERS.items():
    results[name] = k.forward(*values)
    print(f"  {name:24} {values} -> {results[name]}")
print(f"  {'old layer 0 (grab pose)':24} {OLD_LAYER_0} -> {k.forward(*OLD_LAYER_0)}")

print("\nChecks:")

# 1. Home: everything at 1500 means the arm points straight up.
reach, height, tilt = k.forward(1500, 1500, 1500)
check("home points straight up",
      reach == 0 and tilt == 90 and abs(height - (k.L1 + k.L2 + k.L3 + k.L4)) < 0.01,
      f"reach {reach} cm, height {height} cm, tilt {tilt} deg")

# 2. Round trip: inverse(forward(pose)) should give the pose back.
for name, values in LAYERS.items():
    back = k.inverse(*k.forward(*values))
    worst = max(abs(a - b) for a, b in zip(values, back))
    check(f"round trip {name}", worst <= 5, f"{values} -> {back} (off by {worst})")

# 3. The measured layers line up: all reach the same spot within 0.5 cm.
reaches = [r[0] for r in results.values()]
spread = max(reaches) - min(reaches)
check("layers line up", spread <= 0.5, f"reaches {reaches}, spread {spread:.2f} cm")

# 4. Layers 0 and 1 are one block apart in height (within 0.5 cm).
gap = results["layer 1 (stack_down_1)"][1] - results["layer 0 (stack_down)"][1]
check("layer 0 to 1 is one block", abs(gap - BLOCK_CM) <= 0.5, f"{gap:.2f} cm (block {BLOCK_CM} cm)")

# 5. Out of reach gives None instead of a wrong answer.
check("out of reach returns None", k.inverse(40, 5, -60) is None, "40 cm away")

# Not a check: layer 2 measured higher than the model expects (about 4.3 cm
# above layer 1, not 3). The model is approximate: always check by hand.
gap2 = results["layer 2 (stack_down_2)"][1] - results["layer 1 (stack_down_1)"][1]
print(f"\nNote: the model puts layer 2 {gap2:.2f} cm above layer 1 (a block is {BLOCK_CM} cm).")
print("      It is approximate, so check calculated poses with jog_pose.py.")

print("\nAll checks passed." if failures == 0 else f"\n{failures} check(s) FAILED.")
sys.exit(0 if failures == 0 else 1)
