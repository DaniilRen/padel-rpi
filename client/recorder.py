import os
import subprocess
import time
import glob
from datetime import datetime
from config import VIDEO_DIR, SEGMENT_DURATION, SEGMENT_MINUTES, CAPTURE_MODE, MODE


class Recorder:
    def __init__(self, gopro):
        self.gopro = gopro
        self.mode = CAPTURE_MODE
        self.segment_count = 0
        self.current_process = None
        self._stop_requested = False
        os.makedirs(VIDEO_DIR, exist_ok=True)

    def start_continuous_recording(self):
        if self.mode == "sd_download":
            self._loop_sd()
        elif self.mode == "usb_stream":
            self._loop_usb()

    def _loop_sd(self):
        while not self._stop_requested:
            try:
                self.segment_count += 1
                print(f"\nСегмент #{self.segment_count} — запись {SEGMENT_MINUTES} мин (5.3K 60fps)")

                if not self.gopro.start_recording():
                    print("Ошибка запуска записи")
                    time.sleep(5)
                    continue

                self._wait_with_check(SEGMENT_DURATION)

                if not self.gopro.stop_recording():
                    print("Ошибка остановки записи")
                    continue

                downloaded = self.gopro.download_last_video(VIDEO_DIR)
                if downloaded:
                    size_gb = os.path.getsize(downloaded) / (1024**3)
                    print(f"Готово: {os.path.basename(downloaded)} ({size_gb:.2f} GB)")
                    self._cleanup_old(downloaded)
                else:
                    print("Не удалось скачать файл")

            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(5)

    def _loop_usb(self):
        while not self._stop_requested:
            try:
                if not self.gopro.is_connected():
                    print("Нет связи с GoPro, ожидание...")
                    time.sleep(5)
                    continue

                self.segment_count += 1
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                output = os.path.join(VIDEO_DIR, f"seg_{self.segment_count:04d}_{ts}.mp4")

                print(f"\nСегмент #{self.segment_count} — стрим {SEGMENT_MINUTES} мин (1080p 50Mbps)")
                self._record_stream(output)

                if os.path.exists(output):
                    size_gb = os.path.getsize(output) / (1024**3)
                    print(f"Готово: {size_gb:.2f} GB")
                    self._cleanup_old(output)

            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(5)

    def _wait_with_check(self, duration):
        """Ожидание с проверкой флага остановки"""
        interval = 1
        elapsed = 0
        while elapsed < duration and not self._stop_requested:
            time.sleep(interval)
            elapsed += interval

    def _record_stream(self, output_path):
        url = self.gopro.get_stream_url()
        timeout = int(SEGMENT_DURATION * 1.2) + 10

        cmd = [
            "ffmpeg", "-loglevel", "error",
            "-i", url,
            "-c:v", MODE["encoder"],
            "-b:v", MODE["bitrate"],
            "-preset", "ultrafast",
            "-t", str(SEGMENT_DURATION),
            "-y",
            output_path
        ]

        self.current_process = subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
        )

        try:
            self.current_process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.current_process.terminate()
            try:
                self.current_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.current_process.kill()
                self.current_process.wait()

    def _cleanup_old(self, keep_file):
        for f in glob.glob(os.path.join(VIDEO_DIR, "*")):
            if f != keep_file and os.path.isfile(f):
                try:
                    os.remove(f)
                except OSError:
                    pass

    def stop(self):
        self._stop_requested = True
        if self.gopro.recording:
            self.gopro.stop_recording()
        if self.current_process and self.current_process.poll() is None:
            self.current_process.terminate()
            try:
                self.current_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.current_process.kill()
                self.current_process.wait()