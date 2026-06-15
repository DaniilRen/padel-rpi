import threading
import time
import signal
import sys
import os
from config import VIDEO_DIR, CAPTURE_MODE, MODE, SEGMENT_MINUTES, EXPECTED_SIZE_GB, STORAGE_TYPE
from gopro_interface import GoProInterface
from recorder import Recorder
from uploader import UploadWatcher


class App:
    def __init__(self):
        self.gopro = None
        self.recorder = None
        self.watcher = None
        self._running = False

    def run(self):
        self._print_banner()
        os.makedirs(VIDEO_DIR, exist_ok=True)

        self.gopro = GoProInterface(mode=CAPTURE_MODE)
        if not self.gopro.initialize():
            print("GoPro не найдена. Проверьте подключение.")
            sys.exit(1)

        print("GoPro подключена\n")

        self.recorder = Recorder(self.gopro)
        self.watcher = UploadWatcher()

        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

        t1 = threading.Thread(target=self.recorder.start_continuous_recording, daemon=True)
        t2 = threading.Thread(target=self.watcher.run, daemon=True)

        self._running = True
        t1.start()
        time.sleep(3)
        t2.start()

        print("Работает. Ctrl+C для остановки.\n")

        while self._running:
            time.sleep(1)

        self._cleanup()

    def _handle_signal(self, signum, frame):
        print("\nЗавершение...")
        self._running = False

    def _cleanup(self):
        if self.recorder:
            self.recorder.stop()
        if self.watcher:
            self.watcher.stop()
        if self.gopro:
            self.gopro.stop()
        print("Остановлено")

    def _print_banner(self):
        print("=" * 50)
        print("  GoPro Recorder")
        print("=" * 50)
        print(f"  Режим:     {CAPTURE_MODE}")
        print(f"  Качество:  {MODE.get('resolution', '?')} {MODE.get('fps', '?')}fps")
        print(f"  Сегмент:   {SEGMENT_MINUTES} мин (~{EXPECTED_SIZE_GB} GB)")
        print(f"  Хранилище: {STORAGE_TYPE}")
        print(f"  Папка:     {VIDEO_DIR}")
        print("=" * 50)


if __name__ == "__main__":
    App().run()