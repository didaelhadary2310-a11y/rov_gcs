import time
from mav_link import MavLink

link = MavLink()
link.connect()
while True:
    print("Heartbeat:", "OK" if link.connected else "LOST")
    time.sleep(1)