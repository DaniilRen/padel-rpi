#!/usr/bin/env python3
"""
Система циклической записи видео с GoPro 13 на Raspberry Pi 5.
Записывает 30-минутные сегменты и отправляет на удаленный сервер.
"""

import threading
import time
import signal
import sys
import os
from config import VIDEO_DIR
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

        # Обработка сигналов завершения
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Корректное завершение при получении сигнала"""
        print("\nПолучен сигнал завершения...")
        self.stop()
        sys.exit(0)

    def initialize(self):
        """Инициализация всех компонентов"""
        print("=" * 50)
        print("Инициализация системы записи GoPro 13")
        print("=" * 50)

        # Создаем директорию для видео
        os.makedirs(VIDEO_DIR, exist_ok=True)
        print(f"Директория видео: {VIDEO_DIR}")

        # Инициализация GoPro
        print("Подключение к GoPro...")
        self.gopro = GoProInterface()

        retries = 0
        while not self.gopro.initialize() and retries < 10:
            print(f"Ожидание камеры... попытка {retries + 1}/10")
            time.sleep(3)
            retries += 1

        if not self.gopro.connected:
            print("Не удалось подключиться к GoPro. Проверьте USB соединение.")
            return False

        print("GoPro подключена успешно")

        # Инициализация рекордера и загрузчика
        self.recorder = Recorder(self.gopro)
        self.uploader = Uploader()

        return True

    def start(self):
        """Запуск записи и отправки в отдельных потоках"""
        if not self.gopro or not self.gopro.connected:
            print("Система не инициализирована")
            return

        self.running = True

        # Запуск потока записи
        self.recorder_thread = threading.Thread(
            target=self.recorder.start_continuous_recording,
            name="Recorder"
        )
        self.recorder_thread.daemon = True
        self.recorder_thread.start()
        print("Поток записи запущен")

        # Небольшая задержка перед запуском отправки
        time.sleep(5)

        # Запуск потока отправки
        self.uploader_thread = threading.Thread(
            target=self.uploader.watch_and_upload,
            name="Uploader"
        )
        self.uploader_thread.daemon = True
        self.uploader_thread.start()
        print("Поток отправки запущен")

        print("-" * 50)
        print("Система работает. Ctrl+C для остановки")
        print("-" * 50)

        # Основной цикл мониторинга
        try:
            while self.running:
                self._print_status()
                time.sleep(30)

        except KeyboardInterrupt:
            self.stop()

    def _print_status(self):
        """Вывод статуса системы"""
        try:
            disk_usage = self._get_disk_usage()
            print(f"[Статус] Диск: {disk_usage}% | "
                  f"GoPro: {'OK' if self.gopro.is_connected() else 'Нет связи'}")
        except Exception:
            pass

    def _get_disk_usage(self):
        """Использование дискового пространства"""
        try:
            stat = os.statvfs(VIDEO_DIR)
            used_percent = 100 - (stat.f_bavail * 100 / stat.f_blocks)
            return f"{used_percent:.1f}"
        except Exception:
            return "?"

    def stop(self):
        """Остановка всех процессов"""
        print("Завершение работы...")
        self.running = False

        if self.recorder:
            self.recorder.stop()

        print("Система остановлена")


def main():
    recorder_system = GoProRecorder()

    if recorder_system.initialize():
        recorder_system.start()
    else:
        print("Ошибка инициализации. Проверьте подключение GoPro.")
        sys.exit(1)


if __name__ == "__main__":
    main()