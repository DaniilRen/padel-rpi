import os

# Сервер для отправки данных
SERVER_URL = os.getenv("SERVER_URL", "http://your-server.com:5000")
API_KEY = os.getenv("API_KEY", "your-secret-api-key")

# Локальное хранилище видео на RPi
VIDEO_DIR = os.getenv("VIDEO_DIR", "/home/pi/gopro_videos")

# Длительность сегмента в минутах (можно менять: 10, 15, 30 и т.д)
SEGMENT_MINUTES = int(os.getenv("SEGMENT_MINUTES", "10"))

# Автоматический расчет длительности в секундах
SEGMENT_DURATION = SEGMENT_MINUTES * 60

# Настройки GoPro
GOPRO_IP = "172.29.129.51"
GOPRO_INTERFACE = "usb0"
GOPRO_LOCAL_IP = "172.29.129.1/24"
GOPRO_STREAM_PORT = 8554

# Настройки видео (автоматически подбираются под длительность)
VIDEO_RESOLUTION = "1920x1080"
VIDEO_FRAMERATE = "60"

# Битрейт автоматически снижается для коротких сегментов,
# чтобы файлы не были слишком маленькими
def get_video_bitrate(minutes):
    """Автоматический подбор битрейта под длительность"""
    if minutes <= 5:
        return "50M"    # Высокое качество для коротких
    elif minutes <= 10:
        return "35M"
    elif minutes <= 15:
        return "28M"
    else:
        return "20M"    # Базовое для 30 минут

VIDEO_BITRATE = os.getenv("VIDEO_BITRATE", get_video_bitrate(SEGMENT_MINUTES))

# Размер чанка для отправки (меньше для коротких сегментов)
UPLOAD_CHUNK_SIZE = 1024 * 1024 * 5  # 5MB chunks

# Повторные попытки при ошибках
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", "10"))

# Ожидаемый размер файла (для информации)
EXPECTED_SIZE_GB = round((int(VIDEO_BITRATE.rstrip('M')) * SEGMENT_MINUTES * 60) / (8 * 1024), 1)

print(f"Конфигурация: сегменты по {SEGMENT_MINUTES} мин, "
      f"битрейт {VIDEO_BITRATE}, ~{EXPECTED_SIZE_GB} GB на сегмент")