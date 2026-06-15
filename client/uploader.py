import os
import time
import glob
import requests
from datetime import datetime
from config import (
    VIDEO_DIR, STORAGE_TYPE,
    YANDEX_TOKEN, YANDEX_WEBDAV_URL, YANDEX_UPLOAD_DIR,
    WEBDAV_URL, WEBDAV_USER, WEBDAV_PASS
)


class BaseUploader:
    def __init__(self):
        self._stop_requested = False

    def upload(self, file_path):
        return True

    def stop(self):
        self._stop_requested = True


class YandexDiskUploader(BaseUploader):
    def __init__(self):
        super().__init__()
        self.base_url = YANDEX_WEBDAV_URL
        self.token = YANDEX_TOKEN
        self.upload_dir = YANDEX_UPLOAD_DIR
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"OAuth {self.token}"})
        self._ensure_dir()

    def _ensure_dir(self):
        try:
            self.session.request("MKCOL", f"{self.base_url}/{self.upload_dir}", timeout=10)
        except Exception:
            pass

    def upload(self, file_path):
        filename = os.path.basename(file_path)
        date_str = datetime.now().strftime("%Y/%m/%d")
        url = f"{self.base_url}/{self.upload_dir}/{date_str}/{filename}"
        self._ensure_path(f"{self.upload_dir}/{date_str}")

        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        print(f"Яндекс.Диск: {filename} ({size_mb:.0f} MB)")

        try:
            with open(file_path, 'rb') as f:
                r = self.session.put(url, data=f, timeout=600)
            if r.status_code in (200, 201):
                return True
            print(f"Ошибка: HTTP {r.status_code}")
            return False
        except Exception as e:
            print(f"Ошибка: {e}")
            return False

    def _ensure_path(self, path):
        current = ""
        for part in path.split('/'):
            if not part:
                continue
            current += f"/{part}"
            try:
                self.session.request("MKCOL", f"{self.base_url}{current}", timeout=5)
            except Exception:
                pass


def create_uploader():
    if STORAGE_TYPE == "yandex":
        return YandexDiskUploader()
    return BaseUploader()


class UploadWatcher:
    def __init__(self):
        self.uploader = create_uploader()
        self.uploaded = set()
        self._stop_requested = False

    def run(self):
        while not self._stop_requested:
            try:
                for f in sorted(glob.glob(os.path.join(VIDEO_DIR, "*"))):
                    if self._stop_requested:
                        break
                    if f in self.uploaded or not os.path.isfile(f):
                        continue
                    if not self._file_ready(f):
                        continue

                    if self.uploader.upload(f):
                        self.uploaded.add(f)
                        try:
                            os.remove(f)
                        except OSError:
                            pass

                time.sleep(10)
            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(30)

    def _file_ready(self, path, stable=3):
        try:
            s1 = os.path.getsize(path)
            time.sleep(stable)
            return s1 == os.path.getsize(path) and s1 > 0
        except OSError:
            return False

    def stop(self):
        self._stop_requested = True
        self.uploader.stop()