import threading
import time
import signal
import sys
import os
from config import VIDEO_DIR, CAPTURE_MODE, MODE, SEGMENT_MINUTES, EXPECTED_SIZE_GB, SERVER_URL
from gopro_interface import GoProInterface
from recorder import Recorder
from uploader import Uploader


class App:
    def __init__(self):
        self.gopro = None
        self.recorder = None
        self.uploader = None
        self._running = False
        self._lock = threading.Lock()

    def run(self):
        self._print_banner()
        os.makedirs(VIDEO_DIR, exist_ok=True)

        self.gopro = GoProInterface(mode=CAPTURE_MODE)
        if not self.gopro.initialize():
            print("GoPro не найдена")
            sys.exit(1)

        print("GoPro подключена\n")

        self.recorder = Recorder(self.gopro)
        self.uploader = Uploader()

        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

        t1 = threading.Thread(target=self.recorder.start_continuous_recording, daemon=True)
        t2 = threading.Thread(target=self.uploader.watch_and_upload, daemon=True)

        self._running = True
        t1.start()
        time.sleep(5)
        t2.start()

        while self._running:
            time.sleep(1)

        self._cleanup()

    def _handle_signal(self, signum, frame):
        print("\nЗавершение...")
        self._running = False

    def _cleanup(self):
        if self.recorder:
            self.recorder.stop()
        if self.uploader:
            self.uploader.stop()
        print("Остановлено")

    def _print_banner(self):
        print("=" * 50)
        print("  GoPro 13 Recorder")
        print("=" * 50)
        print(f"  Режим:     {CAPTURE_MODE}")
        print(f"  Качество:  {MODE.get('resolution', '?')} {MODE.get('fps', '?')}fps")
        print(f"  Сегмент:   {SEGMENT_MINUTES} мин (~{EXPECTED_SIZE_GB} GB)")
        print(f"  Сервер:    {SERVER_URL}")
        print("=" * 50)


if __name__ == "__main__":
    App().run()