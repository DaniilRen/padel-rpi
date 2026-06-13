import os

# Директория для сохранения загруженных видео
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "/var/uploads/gopro_videos")

# API ключ для аутентификации клиента (должен совпадать с клиентским)
API_KEY = os.getenv("API_KEY", "your-secret-api-key")

# Максимальный размер загружаемого файла (32 GB для 30-минутных 5.3K видео)
MAX_CONTENT_LENGTH = 32 * 1024 * 1024 * 1024

# Разрешенные расширения файлов
ALLOWED_EXTENSIONS = {'mp4', 'mov', 'avi', 'ts', 'mkv'}

# Настройки сервера
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5000))

# Настройки для production (gunicorn)
WORKERS = int(os.getenv("WORKERS", 4))
TIMEOUT = int(os.getenv("TIMEOUT", 300))  # 5 минут на загрузку

# Логирование
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")