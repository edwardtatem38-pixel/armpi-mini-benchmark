# =============================================================================
# check_battery.py
# -----------------------------------------------------------------------------
# Reads the battery voltage from the TurboPi HAT. It NEVER moves the arm:
# it only listens to the board for a few seconds.
#
#   /usr/bin/python check_battery.py
#
# Quit jog.py / jog_pose.py first (only one script can use the board).
#
# How to read the result (typical 2-cell battery):
#   8.0 - 8.4 V   full
#   7.4 - 8.0 V   fine
#   7.0 - 7.4 V   getting low: servos may get weak or twitchy
#   under 7.0 V   charge it now
# =============================================================================

import time  # for waiting between readings

import safe_arm  # opens the board the same way every other script does

LISTEN_SECONDS = 5.0  # how long to collect readings


def main():
    board = safe_arm.connect()
    try:
        # The board only passes on what it hears after this is switched on.
        board.enable_reception(True)

        readings = []
        end = time.time() + LISTEN_SECONDS
        print(f"Listening for the battery voltage for {LISTEN_SECONDS:.0f} seconds...")
        while time.time() < end:
            value = board.get_battery()  # millivolts, or None if nothing new yet
            if value is not None:
                readings.append(value)
                print(f"  reading: {value} mV = {value / 1000:.2f} V")
            time.sleep(0.2)

        if not readings:
            print("No reading came back. Is the arm's power switch on?")
            return 1

        volts = sum(readings) / len(readings) / 1000
        if volts >= 8.0:
            verdict = "full"
        elif volts >= 7.4:
            verdict = "fine"
        elif volts >= 7.0:
            verdict = "getting low: servos may get weak or twitchy"
        else:
            verdict = "LOW: charge the battery before running the arm"
        print(f"\nBattery: {volts:.2f} V average of {len(readings)} readings ({verdict})")
        return 0

    finally:
        # Always close the connection, so the port is free for the next script.
        safe_arm.close()


if __name__ == "__main__":
    raise SystemExit(main())
