import os
import time
import requests
import glob
from config import SERVER_URL, API_KEY, VIDEO_DIR, MAX_RETRIES, RETRY_DELAY


class Uploader:
    """
    Отправка готовых видео-сегментов на удаленный сервер.
    Поддерживает повторные попытки и прогресс загрузки.
    """

    def __init__(self):
        self.upload_url = f"{SERVER_URL}/upload"
        self.session = requests.Session()
        self.session.headers.update({'X-API-Key': API_KEY})

    def upload_segment(self, file_path):
        """Отправка одного сегмента с отображением прогресса"""
        if not os.path.exists(file_path):
            return False

        file_size = os.path.getsize(file_path)
        file_size_mb = file_size / (1024 * 1024)
        file_size_gb = file_size / (1024 * 1024 * 1024)

        print(f"\nОтправка: {os.path.basename(file_path)} "
              f"({file_size_gb:.2f} GB)")

        for attempt in range(MAX_RETRIES):
            try:
                start_time = time.time()
                
                with open(file_path, 'rb') as f:
                    files = {
                        'video': (
                            os.path.basename(file_path),
                            f,
                            'video/mp4'
                        )
                    }

                    # Таймаут зависит от размера файла
                    # ~1 минута на каждый GB + запас
                    timeout = max(120, int(file_size_gb * 60 * 1.5))

                    response = self.session.post(
                        self.upload_url,
                        files=files,
                        timeout=timeout
                    )

                elapsed = time.time() - start_time
                speed = file_size_mb / elapsed if elapsed > 0 else 0

                if response.status_code == 200:
                    print(f"✓ Отправлено за {elapsed:.0f}с "
                          f"({speed:.1f} MB/s)")
                    return True
                elif response.status_code == 413:
                    print("✗ Файл слишком большой для сервера")
                    return False
                else:
                    print(f"✗ Ошибка сервера {response.status_code}")

            except requests.exceptions.Timeout:
                print(f"⏱ Таймаут ({attempt + 1}/{MAX_RETRIES})")
            except requests.exceptions.ConnectionError:
                print(f"🔌 Нет соединения ({attempt + 1}/{MAX_RETRIES})")
            except Exception as e:
                print(f"✗ Ошибка ({attempt + 1}/{MAX_RETRIES}): {e}")

            if attempt < MAX_RETRIES - 1:
                delay = RETRY_DELAY * (attempt + 1)
                print(f"  Повтор через {delay}с...")
                time.sleep(delay)

        return False

    def watch_and_upload(self):
        """Мониторинг директории и отправка готовых сегментов"""
        uploaded_files = set()

        while True:
            try:
                segments = sorted(
                    glob.glob(os.path.join(VIDEO_DIR, "segment_*_*min.mp4"))
                )

                for segment in segments:
                    if segment not in uploaded_files and self._is_file_ready(segment):
                        if self.upload_segment(segment):
                            uploaded_files.add(segment)
                            try:
                                os.remove(segment)
                                print(f"  Локальный файл удален")
                            except OSError as e:
                                print(f"  Ошибка удаления: {e}")

                time.sleep(10)

            except Exception as e:
                print(f"Ошибка в цикле отправки: {e}")
                time.sleep(30)

    def _is_file_ready(self, file_path, stable_time=3):
        """
        Проверка что файл полностью записан.
        Размер не меняется stable_time секунд.
        """
        try:
            size1 = os.path.getsize(file_path)
            time.sleep(stable_time)
            size2 = os.path.getsize(file_path)
            return size1 == size2 and size1 > 0
        except OSError:
            return False