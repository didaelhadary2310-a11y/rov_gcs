import queue
import threading
import time
from pymavlink import mavutil

mavlink = mavutil.mavlink

MODES = {"STABILIZE": 0, "ACRO": 1, "ALT_HOLD": 2,
         "POSHOLD": 16, "MANUAL": 19}
MODE_NAMES = {v: k for k, v in MODES.items()}
NEUTRAL = [0, 0, 500, 0]


class MavLink:
    def __init__(self, conn="udpin:0.0.0.0:14550", hb_timeout=3.0,
                 input_timeout=1.0, on_event=None):
        self.conn_str = conn
        self.hb_timeout = hb_timeout
        self.input_timeout = input_timeout
        self.on_event = on_event or (lambda name, data: None)
        self.master = None
        self.last_hb = 0.0
        self.connected = False
        self.armed = False
        self.mode = "UNKNOWN"
        self.depth = None
        self.acks = queue.Queue()
        self._running = False
        self.motion = list(NEUTRAL)
        self._motion_on = False
        self.last_input = time.time()
        self.failsafe = False

    def _emit(self, name, data):
        try:
            self.on_event(name, data)
        except Exception as e:
            print("event handler error:", e)

    def connect(self):
        self.master = mavutil.mavlink_connection(self.conn_str)
        print("Waiting for heartbeat...")
        self.master.wait_heartbeat()
        print("Heartbeat received")
        self.last_hb = time.time()
        self.connected = True
        self._running = True
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._watchdog, daemon=True).start()

    def _reader(self):
        last_conn = True
        while self._running:
            try:
                msg = self.master.recv_match(blocking=True, timeout=1)
            except ConnectionResetError:
                msg = None
                time.sleep(0.2)
            now = time.time()
            if msg is not None:
                t = msg.get_type()
                if t == "HEARTBEAT" and msg.type != mavlink.MAV_TYPE_GCS:
                    self.last_hb = now
                    self.armed = bool(
                        msg.base_mode & mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
                    self.mode = MODE_NAMES.get(
                        msg.custom_mode, str(msg.custom_mode))
                    self._emit("telemetry", {
                        "armed": self.armed, "mode": self.mode,
                        "depth": self.depth})
                elif t == "VFR_HUD":
                    self.depth = msg.alt
                    self._emit("telemetry", {
                        "armed": self.armed, "mode": self.mode,
                        "depth": self.depth})
                elif t == "COMMAND_ACK":
                    self.acks.put(msg)
            self.connected = (now - self.last_hb) < self.hb_timeout
            if self.connected != last_conn:
                last_conn = self.connected
                self._emit("heartbeat_status", {"connected": self.connected})

    def _watchdog(self):
        # R24: if input or link is lost, go neutral and raise an alert
        while self._running:
            now = time.time()
            link_lost = (now - self.last_hb) > self.hb_timeout
            input_lost = (now - self.last_input) > self.input_timeout
            if (link_lost or input_lost) and not self.failsafe:
                self.failsafe = True
                self.motion = list(NEUTRAL)
                reason = "link lost" if link_lost else "input lost"
                print("!! FAILSAFE:", reason)
                self._emit("alert", {"active": True, "reason": reason})
            elif not (link_lost or input_lost) and self.failsafe:
                self.failsafe = False
                print("Failsafe cleared")
                self._emit("alert", {"active": False, "reason": ""})
            time.sleep(0.1)

    def _command(self, command, p1=0, p2=0, timeout=3.0):
        while not self.acks.empty():
            self.acks.get_nowait()
        self.master.mav.command_long_send(
            self.master.target_system, self.master.target_component,
            command, 0, p1, p2, 0, 0, 0, 0, 0)
        end = time.time() + timeout
        while time.time() < end:
            try:
                ack = self.acks.get(timeout=0.2)
            except queue.Empty:
                continue
            if ack.command == command:
                return ack.result == mavlink.MAV_RESULT_ACCEPTED
        return False

    def _wait_for(self, check, timeout=2.0):
        end = time.time() + timeout
        while time.time() < end:
            if check():
                return True
            time.sleep(0.05)
        return False

    def arm(self):
        ok = self._command(mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 1)
        return ok and self._wait_for(lambda: self.armed)

    def disarm(self):
        ok = self._command(mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0)
        return ok and self._wait_for(lambda: not self.armed)

    def set_mode(self, name):
        ok = self._command(mavlink.MAV_CMD_DO_SET_MODE,
                           mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
                           MODES[name])
        return ok and self._wait_for(lambda: self.mode == name)

    def start_motion(self, rate_hz=20):
        self.motion = list(NEUTRAL)
        self.last_input = time.time()
        self._motion_on = True
        threading.Thread(target=self._motion_loop, args=(rate_hz,),
                         daemon=True).start()

    def set_motion(self, surge, sway, heave, yaw):
        # call this whenever the controller/keyboard reports input
        self.last_input = time.time()
        if not self.failsafe:
            self.motion = [surge, sway, heave, yaw]

    def _motion_loop(self, rate_hz):
        period = 1.0 / rate_hz
        while self._motion_on:
            x, y, z, r = self.motion
            self.master.mav.manual_control_send(
                self.master.target_system, x, y, z, r, 0)
            time.sleep(period)

    def stop(self):
        self._running = False
        self._motion_on = False