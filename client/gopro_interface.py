import subprocess
import time
import requests
import os
import glob
from config import GOPRO_IP, GOPRO_STREAM_PORT


class GoProInterface:
    def __init__(self, mode):
        self.mode = mode
        self.gopro_ip = GOPRO_IP
        self.stream_port = GOPRO_STREAM_PORT
        self.connected = False
        self.recording = False

    def initialize(self):
        if self.mode == "sd_download":
            return self._init_sd()
        elif self.mode == "usb_stream":
            return self._init_usb()
        return False

    def _init_sd(self):
        print("Поиск GoPro (MTP режим)...")
        for i in range(15):
            if self._check_mtp():
                self.connected = True
                return True
            time.sleep(2)
        return False

    def _check_mtp(self):
        try:
            r = subprocess.run(
                ["gphoto2", "--auto-detect"],
                capture_output=True, text=True, timeout=5
            )
            return "GoPro" in r.stdout or "HERO" in r.stdout
        except Exception:
            return False

    def _init_usb(self):
        if not self._wait_for_interface("usb0", 15):
            return False
        self._configure_usb0()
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

    def _configure_usb0(self):
        try:
            result = subprocess.run(
                ["ip", "-4", "addr", "show", "usb0"],
                capture_output=True, text=True
            )
            if "172.29.129" not in result.stdout:
                subprocess.run(
                    ["sudo", "ip", "addr", "add", "172.29.129.1/24", "dev", "usb0"],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                subprocess.run(
                    ["sudo", "ip", "link", "set", "usb0", "up"],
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
        if self.mode == "sd_download":
            return self.connected
        return self.connected and self._ping_gopro()

    def start_recording(self):
        try:
            r = requests.get(
                f"http://{self.gopro_ip}/gp/gpControl/command/shutter?p=1",
                timeout=5
            )
            if r.status_code == 200:
                self.recording = True
                return True
        except Exception:
            pass
        return False

    def stop_recording(self):
        try:
            r = requests.get(
                f"http://{self.gopro_ip}/gp/gpControl/command/shutter?p=0",
                timeout=5
            )
            if r.status_code == 200:
                self.recording = False
                time.sleep(3)
                return True
        except Exception:
            pass
        return False

    def download_last_video(self, output_dir):
        try:
            result = subprocess.run(
                ["gphoto2", "--list-files"],
                capture_output=True, text=True, timeout=10
            )
            files = self._parse_gphoto_output(result.stdout)
            video_files = [f for f in files if f['name'].upper().endswith('.MP4')]

            if not video_files:
                return None

            last_file = video_files[-1]
            print(f"Скачивание: {last_file['name']}")

            subprocess.run(
                ["gphoto2", "--get-file", str(last_file['index'])],
                capture_output=True, timeout=300,
                cwd=output_dir
            )

            downloaded = glob.glob(os.path.join(output_dir, "*.MP4"))
            if downloaded:
                latest = max(downloaded, key=os.path.getctime)
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                final_path = os.path.join(output_dir, f"gopro_5.3K_{timestamp}.MP4")
                os.rename(latest, final_path)

                subprocess.run(
                    ["gphoto2", "--delete-file", str(last_file['index'])],
                    capture_output=True, timeout=5
                )
                return final_path
        except Exception as e:
            print(f"Ошибка скачивания: {e}")
        return None

    def _parse_gphoto_output(self, output):
        files = []
        for line in output.split('\n'):
            if line.startswith('#'):
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        files.append({
                            'index': int(parts[0].strip('#')),
                            'name': parts[1],
                            'size': parts[2]
                        })
                    except ValueError:
                        pass
        return files