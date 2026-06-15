import subprocess
import time
import requests
import os
import glob
import shutil
from datetime import datetime
from config import GOPRO_IP, GOPRO_STREAM_PORT, EMULATE_GOPRO


class GoProInterface:
    def __init__(self, mode):
        self.mode = mode
        self.gopro_ip = GOPRO_IP
        self.stream_port = GOPRO_STREAM_PORT
        self.connected = False
        self.recording = False
        self._stream_process = None
        self._iface = None
        self._test_video = os.path.expanduser("~/gopro/test_source.mp4")

    def initialize(self):
        if EMULATE_GOPRO:
            return self._init_emulated()

        if self.mode == "usb_stream":
            return self._init_usb()
        elif self.mode == "sd_download":
            return self._init_sd()
        return False

    def _init_emulated(self):
        print("Эмуляция GoPro...")
        os.makedirs(os.path.dirname(self._test_video), exist_ok=True)

        if not os.path.exists(self._test_video):
            subprocess.run([
                "ffmpeg", "-f", "lavfi",
                "-i", "testsrc=duration=3600:size=1920x1080:rate=30",
                "-f", "lavfi", "-i", "sine=frequency=1000:duration=3600",
                "-vf", "drawtext=text='TEST':fontsize=40:fontcolor=white:x=10:y=10",
                "-c:v", "libx264", "-preset", "ultrafast", "-b:v", "10M",
                "-c:a", "aac", "-b:a", "128k",
                "-y", self._test_video,
                "-loglevel", "error"
            ], check=True)

        if self.mode == "usb_stream":
            cmd = [
                "ffmpeg", "-re", "-stream_loop", "-1",
                "-i", self._test_video,
                "-c", "copy", "-f", "mpegts",
                f"udp://{self.gopro_ip}:{self.stream_port}",
                "-loglevel", "error"
            ]
            self._stream_process = subprocess.Popen(
                cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            time.sleep(2)

        self.connected = True
        return True

    def _init_usb(self):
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

    def _init_sd(self):
        for _ in range(5):
            try:
                r = subprocess.run(
                    ["gphoto2", "--auto-detect"],
                    capture_output=True, text=True, timeout=5
                )
                if "GoPro" in r.stdout or "HERO" in r.stdout:
                    self.connected = True
                    return True
            except Exception:
                pass
            time.sleep(2)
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
        if EMULATE_GOPRO:
            return self.connected
        if self.mode == "sd_download":
            return self.connected
        return self.connected and self._ping_gopro()

    def start_recording(self):
        if EMULATE_GOPRO:
            self.recording = True
            return True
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
        if EMULATE_GOPRO:
            self.recording = False
            return True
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
        if EMULATE_GOPRO:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            dest = os.path.join(output_dir, f"gopro_emu_{ts}.MP4")
            shutil.copy2(self._test_video, dest)
            return dest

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
            subprocess.run(
                ["gphoto2", "--get-file", str(last_file['index'])],
                capture_output=True, timeout=300, cwd=output_dir
            )
            downloaded = glob.glob(os.path.join(output_dir, "*.MP4"))
            if downloaded:
                latest = max(downloaded, key=os.path.getctime)
                ts = time.strftime("%Y%m%d_%H%M%S")
                final_path = os.path.join(output_dir, f"gopro_{ts}.MP4")
                os.rename(latest, final_path)
                subprocess.run(
                    ["gphoto2", "--delete-file", str(last_file['index'])],
                    capture_output=True, timeout=5
                )
                return final_path
        except Exception:
            pass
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

    def stop(self):
        if self._stream_process:
            self._stream_process.terminate()
            try:
                self._stream_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._stream_process.kill()
            self._stream_process = None