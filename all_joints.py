# all_joints.py
# Tests each joint of the Hiwonder ArmPi mini, one at a time.
# The arm uses PWM servos, so use pwm_servo_set_position (not bus_servo).
# Support the arm and keep the area clear before running.

import sys   # lets us tell Python where to find the library
import time  # lets us pause between moves

# Add the folder that holds Hiwonder's library (it sits inside ArmPi-FPV)
sys.path.insert(0, "/home/etatem38/ArmPi-FPV/src/ros_robot_controller/src/ros_robot_controller")
import ros_robot_controller_sdk as rrc

# Open the serial connection from the Pi to the expansion board
board = rrc.Board(device="/dev/ttyAMA0", baudrate=1000000)
time.sleep(0.5)  # give the connection a moment to be ready

# Joint names and servo IDs (found with the nudge test)
JOINTS = [("gripper", 1), ("wrist", 2), ("forearm", 3), ("shoulder", 4), ("base", 5)]

CENTER = 1500  # starting pulse width in microseconds
STEP = 50      # how far to move either side of center (keep small)


def move(servo_id, pos, seconds=2.0):
   """Send one servo to a position, then wait for it to get there."""
   print(f"  ID {servo_id} -> {pos}")
   # First value is the move time in seconds, then a list of [ID, position]
   board.pwm_servo_set_position(seconds, [[servo_id, pos]])
   # Wait a bit longer than the move. The servo does not report back.
   time.sleep(seconds + 0.5)


try:
   # Go through the joints one at a time
   for name, servo_id in JOINTS:
       # Pause so you can get ready and watch the right joint
       input(f"Press Enter to test {name} (ID {servo_id}), Ctrl+C to stop...")
       # Center, a little higher, a little lower, back to center
       for pos in (CENTER, CENTER + STEP, CENTER - STEP, CENTER):
           move(servo_id, pos)
   print("Done. Watch results: did all five joints move?")
except KeyboardInterrupt:
   # Ctrl+C stops new commands. A move already sent may still finish.
   print("\nStopped. No more moves will be sent.")
finally:
   # Always close the connection, even after an error
   board.port.close()
