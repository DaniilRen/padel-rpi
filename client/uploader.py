import os
import time
import requests
import glob
from config import SERVER_URL, API_KEY, VIDEO_DIR, MAX_RETRIES, RETRY_DELAY


class Uploader:
    def __init__(self):
        self.upload_url = f"{SERVER_URL}/upload"
        self.session = requests.Session()
        self.session.headers.update({'X-API-Key': API_KEY})
        self._stop_requested = False

    def watch_and_upload(self):
        uploaded = set()
        while not self._stop_requested:
            try:
                for f in glob.glob(os.path.join(VIDEO_DIR, "*")):
                    if self._stop_requested:
                        break
                    if f not in uploaded and os.path.isfile(f) and self._file_ready(f):
                        if self._upload(f):
                            uploaded.add(f)
                            try:
                                os.remove(f)
                            except OSError:
                                pass
                time.sleep(10)
            except Exception as e:
                print(f"Ошибка отправки: {e}")
                time.sleep(30)

    def _upload(self, file_path):
        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        timeout = max(120, int(size_mb / 5))
        print(f"Отправка: {os.path.basename(file_path)} ({size_mb:.0f} MB)")

        for attempt in range(MAX_RETRIES):
            if self._stop_requested:
                return False
            try:
                with open(file_path, 'rb') as fh:
                    r = self.session.post(
                        self.upload_url,
                        files={'video': (os.path.basename(file_path), fh, 'video/mp4')},
                        timeout=timeout
                    )
                if r.status_code == 200:
                    print("Отправлено")
                    return True
                print(f"Ошибка {r.status_code} (попытка {attempt + 1}/{MAX_RETRIES})")
            except Exception as e:
                print(f"Сбой ({attempt + 1}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES - 1 and not self._stop_requested:
                time.sleep(RETRY_DELAY * (attempt + 1))
        return False

    def _file_ready(self, path, stable=3):
        try:
            s1 = os.path.getsize(path)
            time.sleep(stable)
            return s1 == os.path.getsize(path) and s1 > 0
        except OSError:
            return False

    def stop(self):
        self._stop_requested = True