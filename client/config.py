# client/config.py
import os
from dotenv import load_dotenv

load_dotenv()

CAPTURE_MODE = os.getenv("CAPTURE_MODE", "usb_stream")
SEGMENT_MINUTES = int(os.getenv("SEGMENT_MINUTES", "10"))
SEGMENT_DURATION = SEGMENT_MINUTES * 60

VIDEO_DIR = os.getenv("VIDEO_DIR", "/home/pi/gopro_videos")

STORAGE_TYPE = os.getenv("STORAGE_TYPE", "local")

YANDEX_TOKEN = os.getenv("YANDEX_TOKEN", "")
YANDEX_UPLOAD_DIR = os.getenv("YANDEX_UPLOAD_DIR", "GoPro Recordings")

GOPRO_IP = "172.29.129.51"
GOPRO_STREAM_PORT = 8554

USB_CONFIG = {
    "resolution": "1920x1080",
    "fps": "60",
    "bitrate": "50M",
    "encoder": "h264_v4l2m2m",
}

MODE = USB_CONFIG

_bitrate = int(USB_CONFIG["bitrate"].rstrip('M'))
EXPECTED_SIZE_GB = round((_bitrate * SEGMENT_MINUTES * 60) / (8 * 1024), 1)