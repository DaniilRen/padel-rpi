import os

# Сервер для отправки видео
SERVER_URL = os.getenv("SERVER_URL", "http://your-server.com:5000")
API_KEY = os.getenv("API_KEY", "your-secret-api-key")

# Локальное хранилище видео на RPi
VIDEO_DIR = os.getenv("VIDEO_DIR", "/home/pi/gopro_videos")

# Настройки записи
SEGMENT_DURATION = 30 * 60  # 30 минут в секундах

# Настройки GoPro
GOPRO_IP = "172.29.129.51"         # Стандартный IP GoPro в USB режиме
GOPRO_INTERFACE = "usb0"            # Сетевой интерфейс для GoPro
GOPRO_LOCAL_IP = "172.29.129.1/24"  # IP для RPi на интерфейсе usb0
GOPRO_STREAM_PORT = 8554            # Порт для UDP стрима

# Настройки видео
VIDEO_BITRATE = "20M"    # 20 Mbps — хороший баланс качество/размер
VIDEO_RESOLUTION = "1920x1080"
VIDEO_FRAMERATE = "60"

# Повторные попытки при ошибках отправки
MAX_RETRIES = 3
RETRY_DELAY = 10