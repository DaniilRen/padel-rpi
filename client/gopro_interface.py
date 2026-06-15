# client/gopro_interface.py
import subprocess
import time
import requests
from config import GOPRO_IP, GOPRO_STREAM_PORT


class GoProInterface:
    def __init__(self):
        self.gopro_ip = GOPRO_IP
        self.stream_port = GOPRO_STREAM_PORT
        self.connected = False
        self._iface = None

    def initialize(self):
        for iface in ["usb0", "enp0s20f0u3"]:
            if self._wait_for_interface(iface, 5):
                self._iface = iface
                break
        if not self._iface:
            return False

        self._configure_iface()
        if self._ping_gopro():
            self._start_stream()
            self.connected = True
            return True
        return False

    def _wait_for_interface(self, interface, timeout):
        start = time.time()
        while time.time() - start < timeout:
            try:
                subprocess.check_call(
                    ["ip", "link", "show", interface],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                return True
            except subprocess.CalledProcessError:
                time.sleep(1)
        return False

    def _configure_iface(self):
        try:
            result = subprocess.run(
                ["ip", "-4", "addr", "show", self._iface],
                capture_output=True, text=True
            )
            if "172.29.129" not in result.stdout:
                subprocess.run(
                    ["sudo", "ip", "addr", "add", "172.29.129.1/24", "dev", self._iface],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                subprocess.run(
                    ["sudo", "ip", "link", "set", self._iface, "up"],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                time.sleep(2)
        except subprocess.CalledProcessError:
            pass

    def _ping_gopro(self):
        try:
            r = subprocess.run(
                ["ping", "-c", "2", "-W", "2", self.gopro_ip],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            return r.returncode == 0
        except Exception:
            return False

    def _start_stream(self):
        try:
            requests.get(
                f"http://{self.gopro_ip}/gp/gpControl/execute?p1=gpStream&c1=restart",
                timeout=5
            )
            time.sleep(3)
        except Exception:
            pass

    def get_stream_url(self):
        return f"udp://@{self.gopro_ip}:{self.stream_port}"

    def is_connected(self):
        return self.connected and self._ping_gopro()