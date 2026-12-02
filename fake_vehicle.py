import socket
import time
from pymavlink import mavutil

mavlink = mavutil.mavlink
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setblocking(False)
mav = mavlink.MAVLink(None, srcSystem=1, srcComponent=1)
GCS = ("127.0.0.1", 14550)

armed = False
mode = 19  # MANUAL
depth = 0.0
last_hb = 0.0
last_hud = 0.0


def send(msg):
    sock.sendto(msg.pack(mav), GCS)


while True:
    now = time.time()
    if now - last_hb >= 1:
        base = mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED
        if armed:
            base |= mavlink.MAV_MODE_FLAG_SAFETY_ARMED
        send(mav.heartbeat_encode(
            mavlink.MAV_TYPE_SUBMARINE,
            mavlink.MAV_AUTOPILOT_ARDUPILOTMEGA,
            base, mode, mavlink.MAV_STATE_ACTIVE))
        last_hb = now

    if now - last_hud >= 0.2:
        send(mav.vfr_hud_encode(0, 0, 0, int(depth), depth, 0))
        last_hud = now

    try:
        data, _ = sock.recvfrom(2048)
    except (BlockingIOError, ConnectionResetError):
        data = None

    if data:
        for msg in mav.parse_buffer(data) or []:
            if msg.get_type() == "MANUAL_CONTROL":
                depth -= (msg.z - 500) / 50000.0   # up key = shallower
                print("MOTION", msg.x, msg.y, msg.z, msg.r)
            if msg.get_type() == "COMMAND_LONG":
                if msg.command == 400:
                    armed = (msg.param1 == 1)
                    print("ARMED" if armed else "DISARMED")
                elif msg.command == 176:
                    mode = int(msg.param2)
                    print("MODE ->", mode)
                send(mav.command_ack_encode(
                    msg.command, mavlink.MAV_RESULT_ACCEPTED))
    time.sleep(0.02)