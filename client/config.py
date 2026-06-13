# client/config.py
import os

# РЕЖИМ РАБОТЫ
# "sd_download"  — запись на SD + скачивание (5.3K 120Mbps)
# "usb_stream"   — стрим через USB (1080p 50Mbps)
CAPTURE_MODE = os.getenv("CAPTURE_MODE", "usb_stream")

# СЕРВЕР ДЛЯ ОТПРАВКИ ВИДЕО
SERVER_URL = os.getenv("SERVER_URL", "http://your-server.com:5000")
API_KEY = os.getenv("API_KEY", "your-secret-api-key")

# ХРАНИЛИЩЕ ВИДЕО НА RASPBERRY PI
VIDEO_DIR = os.getenv("VIDEO_DIR", "/home/pi/gopro_videos")

# ДЛИТЕЛЬНОСТЬ СЕГМЕНТА В МИНУТАХ
SEGMENT_MINUTES = int(os.getenv("SEGMENT_MINUTES", "10"))
SEGMENT_DURATION = SEGMENT_MINUTES * 60

# СЕТЕВЫЕ НАСТРОЙКИ GOPRO
GOPRO_IP = "172.29.129.51"
GOPRO_STREAM_PORT = 8554

# РЕЖИМ "SD DOWNLOAD" — МАКСИМАЛЬНОЕ КАЧЕСТВО
# GoPro пишет на SD-карту, RPi скачивает готовые файлы
SD_CONFIG = {
    "resolution": "5.3K",
    "fps": "60",
    "bitrate_mbps": 120,
}

# РЕЖИМ "USB STREAM" — МИНИМАЛЬНАЯ ЗАДЕРЖКА
# Прямой стрим с GoPro на RPi через USB-кабель
USB_CONFIG = {
    "resolution": "1920x1080",
    "fps": "60",
    "bitrate": "50M",
    "encoder": "h264_v4l2m2m",
}

# ВЫБОР АКТИВНОГО РЕЖИМА
if CAPTURE_MODE == "sd_download":
    MODE = SD_CONFIG
elif CAPTURE_MODE == "usb_stream":
    MODE = USB_CONFIG
else:
    raise ValueError(f"Неизвестный режим: {CAPTURE_MODE}. Допустимые: sd_download, usb_stream")

# РАСЧЕТ ПРИМЕРНОГО РАЗМЕРА ФАЙЛА
if CAPTURE_MODE == "sd_download":
    _bitrate = SD_CONFIG["bitrate_mbps"]
else:
    _bitrate = int(USB_CONFIG["bitrate"].rstrip('M'))

EXPECTED_SIZE_GB = round((_bitrate * SEGMENT_MINUTES * 60) / (8 * 1024), 1)

# НАСТРОЙКИ ОТПРАВКИ
MAX_RETRIES = 3
RETRY_DELAY = 10