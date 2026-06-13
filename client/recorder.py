import os
import subprocess
import time
import glob
from datetime import datetime
from config import VIDEO_DIR, SEGMENT_DURATION, SEGMENT_MINUTES, VIDEO_BITRATE


class Recorder:
    """
    Захват видеопотока с GoPro сегментами настраиваемой длительности.
    Использует аппаратное кодирование RPi5 для минимальной нагрузки на CPU.
    """

    def __init__(self, gopro_interface):
        self.gopro = gopro_interface
        self.current_process = None
        self.segment_count = 0
        os.makedirs(VIDEO_DIR, exist_ok=True)
        
        print(f"Рекордер инициализирован: сегменты по {SEGMENT_MINUTES} минут")
        print(f"Битрейт: {VIDEO_BITRATE}, "
              f"примерный размер сегмента: {self._estimate_size()} GB")

    def _estimate_size(self):
        """Расчет примерного размера файла"""
        bitrate_mbps = int(VIDEO_BITRATE.rstrip('M'))
        size_gb = (bitrate_mbps * SEGMENT_DURATION) / (8 * 1024)
        return round(size_gb, 1)

    def start_continuous_recording(self):
        """Непрерывная циклическая запись сегментами"""
        while True:
            try:
                if not self.gopro.is_connected():
                    print("Потеряно соединение с GoPro, ожидание...")
                    time.sleep(5)
                    continue

                self.segment_count += 1
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = os.path.join(
                    VIDEO_DIR, 
                    f"segment_{self.segment_count:04d}_{timestamp}_{SEGMENT_MINUTES}min.mp4"
                )

                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] "
                      f"Сегмент #{self.segment_count} ({SEGMENT_MINUTES} мин) "
                      f"→ {os.path.basename(output_file)}")
                
                start_time = time.time()
                self._record_segment(output_file)
                elapsed = time.time() - start_time

                if os.path.exists(output_file):
                    size_mb = os.path.getsize(output_file) / (1024 * 1024)
                    print(f"✓ Готово за {elapsed:.0f}с: {size_mb:.1f} MB "
                          f"({size_mb/1024:.1f} GB)")
                    self._cleanup_old_segments(output_file)
                else:
                    print("✗ Ошибка: файл не создан")

            except Exception as e:
                print(f"Ошибка записи: {e}")
                time.sleep(5)

    def _record_segment(self, output_path):
        """
        Захват UDP стрима с аппаратным кодированием.
        Использует таймаут с запасом для надежности.
        """
        stream_url = self.gopro.get_stream_url()
        
        # Таймаут с запасом 10% на случай задержек
        timeout = int(SEGMENT_DURATION * 1.1) + 10

        cmd = [
            "ffmpeg",
            "-loglevel", "error",           # Только ошибки в лог
            "-i", stream_url,                # UDP стрим с GoPro
            "-c:v", "h264_v4l2m2m",          # Аппаратный энкодер RPi5
            "-b:v", VIDEO_BITRATE,           # Битрейт из конфига
            "-preset", "ultrafast",          # Минимальная задержка
            "-t", str(SEGMENT_DURATION),     # Длительность из конфига
            "-y",                            # Перезаписывать
            "-fflags", "+genpts",            # Генерация временных меток
            "-avoid_negative_ts", "make_zero",
            output_path
        ]

        self.current_process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE
        )

        try:
            self.current_process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            print(f"⚠ Принудительное завершение (превышен таймаут {timeout}с)")
            self.current_process.terminate()
            try:
                self.current_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.current_process.kill()
                self.current_process.wait()

    def _cleanup_old_segments(self, keep_file):
        """Удаление старых сегментов, кроме указанного"""
        segments = sorted(glob.glob(os.path.join(VIDEO_DIR, "segment_*_*min.mp4")))
        
        deleted = 0
        for segment in segments:
            if segment != keep_file:
                try:
                    os.remove(segment)
                    deleted += 1
                except OSError:
                    pass
        
        if deleted:
            print(f"  Очищено: {deleted} старых сегментов")

    def stop(self):
        """Остановка текущей записи"""
        if self.current_process and self.current_process.poll() is None:
            print("Останавливаем текущую запись...")
            self.current_process.terminate()
            try:
                self.current_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.current_process.kill()
                self.current_process.wait()