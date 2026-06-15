import os
from dotenv import load_dotenv

load_dotenv()

CAPTURE_MODE = os.getenv("CAPTURE_MODE", "usb_stream")
SEGMENT_MINUTES = int(os.getenv("SEGMENT_MINUTES", "10"))
SEGMENT_DURATION = SEGMENT_MINUTES * 60

VIDEO_DIR = os.getenv("VIDEO_DIR", "/home/pi/gopro_videos")

STORAGE_TYPE = os.getenv("STORAGE_TYPE", "local")

TEST_SEGMENT_SECONDS = int(os.getenv("TEST_SEGMENT_SECONDS", "60"))
TEST_KEEP_LAST = int(os.getenv("TEST_KEEP_LAST", "3"))

EMULATE_GOPRO = os.getenv("EMULATE_GOPRO", "0") == "1"

YANDEX_TOKEN = os.getenv("YANDEX_TOKEN", "")
YANDEX_WEBDAV_URL = "https://webdav.yandex.ru"
YANDEX_UPLOAD_DIR = os.getenv("YANDEX_UPLOAD_DIR", "GoPro Recordings")

WEBDAV_URL = os.getenv("WEBDAV_URL", "")
WEBDAV_USER = os.getenv("WEBDAV_USER", "")
WEBDAV_PASS = os.getenv("WEBDAV_PASS", "")

GOPRO_IP = "172.29.129.51"
GOPRO_STREAM_PORT = 8554

USB_CONFIG = {
    "resolution": "1920x1080",
    "fps": "60",
    "bitrate": "50M",
    "encoder": "h264_v4l2m2m",
}

SD_CONFIG = {
    "resolution": "5.3K",
    "fps": "60",
    "bitrate_mbps": 120,
}

if CAPTURE_MODE == "usb_stream":
    MODE = USB_CONFIG
elif CAPTURE_MODE == "sd_download":
    MODE = SD_CONFIG
else:
    raise ValueError(f"Неизвестный CAPTURE_MODE: {CAPTURE_MODE}")

if CAPTURE_MODE == "sd_download":
    _bitrate = SD_CONFIG["bitrate_mbps"]
else:
    _bitrate = int(USB_CONFIG["bitrate"].rstrip('M'))

EXPECTED_SIZE_GB = round((_bitrate * SEGMENT_MINUTES * 60) / (8 * 1024), 1)