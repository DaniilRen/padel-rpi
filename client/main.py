#!/usr/bin/env python3
"""
Система циклической записи видео с GoPro 13 на Raspberry Pi 5.
Длительность сегментов настраивается в config.py (SEGMENT_MINUTES).
"""

import threading
import time
import signal
import sys
import os
from config import (
    VIDEO_DIR, SEGMENT_MINUTES, VIDEO_BITRATE, 
    EXPECTED_SIZE_GB, SERVER_URL
)
from gopro_interface import GoProInterface
from recorder import Recorder
from uploader import Uploader


class GoProRecorder:
    """Основной класс управления системой записи"""

    def __init__(self):
        self.gopro = None
        self.recorder = None
        self.uploader = None
        self.recorder_thread = None
        self.uploader_thread = None
        self.running = False
        self.start_time = None

        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Корректное завершение при получении сигнала"""
        print("\nЗавершение работы...")
        self.stop()
        sys.exit(0)

    def initialize(self):
        """Инициализация всех компонентов"""
        print("=" * 60)
        print("  GoPro 13 → Raspberry Pi 5 Recorder")
        print("=" * 60)
        print(f"  Сегменты: {SEGMENT_MINUTES} минут")
        print(f"  Битрейт:  {VIDEO_BITRATE}")
        print(f"  Размер:   ~{EXPECTED_SIZE_GB} GB на сегмент")
        print(f"  Сервер:   {SERVER_URL}")
        print("=" * 60)

        os.makedirs(VIDEO_DIR, exist_ok=True)
        print(f"\nВидео: {VIDEO_DIR}")

        print("Подключение к GoPro...")
        self.gopro = GoProInterface()

        retries = 0
        while not self.gopro.initialize() and retries < 10:
            print(f"  Попытка {retries + 1}/10...")
            time.sleep(3)
            retries += 1

        if not self.gopro.connected:
            print("\nНе удалось подключиться к GoPro.")
            print("Проверьте:")
            print("  1. USB-кабель (должен быть data-кабель)")
            print("  2. Камера включена")
            print("  3. Выполните: lsusb | grep GoPro")
            return False

        print("GoPro подключена ✓")

        self.recorder = Recorder(self.gopro)
        self.uploader = Uploader()
        self.start_time = time.time()

        return True

    def start(self):
        """Запуск записи и отправки в отдельных потоках"""
        if not self.gopro or not self.gopro.connected:
            print("Система не инициализирована")
            return

        self.running = True

        self.recorder_thread = threading.Thread(
            target=self.recorder.start_continuous_recording,
            name="Recorder"
        )
        self.recorder_thread.daemon = True
        self.recorder_thread.start()
        print("\nЗапись запущена")

        time.sleep(5)

        self.uploader_thread = threading.Thread(
            target=self.uploader.watch_and_upload,
            name="Uploader"
        )
        self.uploader_thread.daemon = True
        self.uploader_thread.start()
        print("Отправка запущена")

        print("\n" + "-" * 60)
        print("Система работает. Ctrl+C для остановки")
        print("-" * 60 + "\n")

        try:
            while self.running:
                self._print_status()
                time.sleep(30)

        except KeyboardInterrupt:
            self.stop()

    def _print_status(self):
        """Вывод статуса системы"""
        try:
            uptime = time.time() - self.start_time
            hours = int(uptime // 3600)
            minutes = int((uptime % 3600) // 60)
            
            disk_free = self._get_free_space()
            gopro_status = "✓" if self.gopro.is_connected() else "✗"
            
            print(f"[{hours:02d}:{minutes:02d}] "
                  f"Диск: {disk_free} GB свободно | "
                  f"GoPro: {gopro_status}")
        except Exception:
            pass

    def _get_free_space(self):
        """Свободное место в GB"""
        try:
            stat = os.statvfs(VIDEO_DIR)
            free_gb = (stat.f_bavail * stat.f_frsize) / (1024**3)
            return f"{free_gb:.0f}"
        except Exception:
            return "?"

    def stop(self):
        """Остановка всех процессов"""
        print("\nЗавершение работы...")
        self.running = False

        if self.recorder:
            self.recorder.stop()

        print("Система остановлена")


def main():
    recorder_system = GoProRecorder()

    if recorder_system.initialize():
        recorder_system.start()
    else:
        print("\nОшибка инициализации.")
        sys.exit(1)


if __name__ == "__main__":
    main()