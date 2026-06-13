import os
import subprocess
import time
import glob
from datetime import datetime
from config import VIDEO_DIR, SEGMENT_DURATION, VIDEO_BITRATE


class Recorder:
    """
    Захват видеопотока с GoPro сегментами по 30 минут.
    Использует аппаратное кодирование RPi5 для минимальной нагрузки на CPU.
    """

    def __init__(self, gopro_interface):
        self.gopro = gopro_interface
        self.current_process = None
        os.makedirs(VIDEO_DIR, exist_ok=True)

    def start_continuous_recording(self):
        """Непрерывная циклическая запись сегментами"""
        while True:
            try:
                # Проверяем соединение с GoPro
                if not self.gopro.is_connected():
                    print("Потеряно соединение с GoPro, ожидание...")
                    time.sleep(5)
                    continue

                # Формируем имя файла с временной меткой
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = os.path.join(VIDEO_DIR, f"segment_{timestamp}.mp4")

                print(f"Начало записи: {output_file}")
                self._record_segment(output_file)

                # Проверяем результат
                if os.path.exists(output_file):
                    size_mb = os.path.getsize(output_file) / (1024 * 1024)
                    print(f"Сегмент готов: {size_mb:.1f} MB")
                    self._cleanup_old_segments(output_file)
                else:
                    print("Ошибка: файл не создан")

            except Exception as e:
                print(f"Ошибка записи: {e}")
                time.sleep(5)

    def _record_segment(self, output_path):
        """
        Захват UDP стрима с аппаратным кодированием.
        h264_v4l2m2m использует аппаратный энкодер RPi5.
        """
        stream_url = self.gopro.get_stream_url()

        cmd = [
            "ffmpeg",
            "-i", stream_url,              # UDP стрим с GoPro
            "-c:v", "h264_v4l2m2m",        # Аппаратный энкодер RPi5
            "-b:v", VIDEO_BITRATE,          # Битрейт видео
            "-preset", "ultrafast",         # Минимальная задержка
            "-t", str(SEGMENT_DURATION),    # Длительность сегмента
            "-y",                           # Перезаписывать
            "-fflags", "+genpts",           # Генерация временных меток
            "-avoid_negative_ts", "make_zero",
            output_path
        ]

        self.current_process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE
        )

        try:
            self.current_process.wait(timeout=SEGMENT_DURATION + 30)
        except subprocess.TimeoutExpired:
            print("Принудительное завершение записи сегмента")
            self.current_process.terminate()
            try:
                self.current_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.current_process.kill()
                self.current_process.wait()

    def _cleanup_old_segments(self, keep_file):
        """Удаление всех сегментов кроме указанного"""
        segments = glob.glob(os.path.join(VIDEO_DIR, "segment_*.mp4"))
        for segment in segments:
            if segment != keep_file:
                try:
                    os.remove(segment)
                    print(f"Удален старый сегмент: {os.path.basename(segment)}")
                except OSError:
                    pass

    def stop(self):
        """Остановка текущей записи"""
        if self.current_process and self.current_process.poll() is None:
            self.current_process.terminate()