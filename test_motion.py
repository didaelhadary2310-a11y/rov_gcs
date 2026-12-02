import time
import keyboard
from mav_link import MavLink


def on_event(name, data):
    if name == "telemetry":
        print("TELEMETRY", data)
    elif name == "alert":
        print("ALERT", data)
    elif name == "heartbeat_status":
        print("HEARTBEAT", data)


link = MavLink(on_event=on_event)
link.connect()
link.start_motion()
print("W/S = forward/back, A/D = left/right, "
      "Up/Down = ascend/descend, Q/E = yaw. Esc = quit")

SPEED = 500
while not keyboard.is_pressed("esc"):
    surge = SPEED * (keyboard.is_pressed("w") - keyboard.is_pressed("s"))
    sway = SPEED * (keyboard.is_pressed("d") - keyboard.is_pressed("a"))
    heave = 500 + 300 * (keyboard.is_pressed("up") - keyboard.is_pressed("down"))
    yaw = SPEED * (keyboard.is_pressed("e") - keyboard.is_pressed("q"))
    link.set_motion(surge, sway, heave, yaw)
    time.sleep(0.02)

link.set_motion(0, 0, 500, 0)
time.sleep(0.2)
link.stop()