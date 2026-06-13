import subprocess
import time
import requests
import os
import socket


class GoProInterface:
    """
    Работа с GoPro 13 через USB Ethernet + HTTP API + UDP стрим.
    GoPro подключается по USB и эмулирует сетевое устройство.
    """

    def __init__(self, gopro_ip="172.29.129.51", stream_port=8554):
        self.gopro_ip = gopro_ip
        self.stream_port = stream_port
        self.connected = False

    def initialize(self):
        """Настройка USB сети и запуск стрима на GoPro"""
        try:
            # Ждем появления сетевого интерфейса usb0
            if not self._wait_for_interface("usb0", timeout=15):
                print("Интерфейс usb0 не появился")
                return False

            # Настраиваем IP на usb0
            self._configure_usb0()

            # Проверяем доступность GoPro
            if not self._ping_gopro():
                print("GoPro не отвечает")
                return False

            self.connected = True

            # Запускаем стрим на GoPro
            self._start_stream()
            return True

        except Exception as e:
            print(f"Ошибка инициализации GoPro: {e}")
            return False

    def _wait_for_interface(self, interface, timeout):
        """Ожидание появления сетевого интерфейса после подключения USB"""
        start = time.time()
        while time.time() - start < timeout:
            try:
                subprocess.check_call(
                    ["ip", "link", "show", interface],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                return True
            except subprocess.CalledProcessError:
                time.sleep(1)
        return False

    def _configure_usb0(self):
        """Назначение IP адреса на интерфейсе usb0"""
        try:
            result = subprocess.run(
                ["ip", "-4", "addr", "show", "usb0"],
                capture_output=True, text=True
            )

            # Назначаем IP только если его еще нет
            if "172.29.129" not in result.stdout:
                subprocess.run(
                    ["sudo", "ip", "addr", "add", "172.29.129.1/24", "dev", "usb0"],
                    check=True
                )
                subprocess.run(
                    ["sudo", "ip", "link", "set", "usb0", "up"],
                    check=True
                )
                time.sleep(2)

        except subprocess.CalledProcessError as e:
            print(f"Ошибка настройки usb0: {e}")
            raise

    def _ping_gopro(self):
        """Проверка доступности GoPro по сети"""
        try:
            response = subprocess.run(
                ["ping", "-c", "3", "-W", "2", self.gopro_ip],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10
            )
            return response.returncode == 0
        except (subprocess.TimeoutExpired, Exception):
            return False

    def _start_stream(self):
        """Запуск видеопотока на GoPro через HTTP API"""
        try:
            # Включаем стриминг
            response = requests.get(
                f"http://{self.gopro_ip}/gp/gpControl/execute?"
                "p1=gpStream&c1=restart",
                timeout=5
            )

            if response.status_code == 200:
                print("Стрим на GoPro запущен")
            else:
                print(f"Ошибка запуска стрима: HTTP {response.status_code}")

            time.sleep(3)

        except requests.exceptions.RequestException as e:
            print(f"Ошибка HTTP запроса к GoPro: {e}")

    def get_stream_url(self):
        """Возвращает URL для захвата видеопотока"""
        return f"udp://@{self.gopro_ip}:{self.stream_port}"

    def is_connected(self):
        """Проверка активности соединения"""
        return self.connected and self._ping_gopro()