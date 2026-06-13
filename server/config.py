# server/config.py
import os

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "/var/uploads/gopro_videos")
API_KEY = os.getenv("API_KEY", "your-secret-api-key")
MAX_CONTENT_LENGTH = 32 * 1024 * 1024 * 1024
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5000))