import time
from mav_link import MavLink

link = MavLink()
link.connect()
time.sleep(1.5)

print("Arm:", link.arm(), "| armed =", link.armed)
print("ALT_HOLD:", link.set_mode("ALT_HOLD"), "| mode =", link.mode)
print("MANUAL:", link.set_mode("MANUAL"), "| mode =", link.mode)
print("Disarm:", link.disarm(), "| armed =", link.armed)