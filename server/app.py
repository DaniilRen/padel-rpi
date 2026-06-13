import os
import hashlib
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify
from config import UPLOAD_FOLDER, API_KEY, MAX_CONTENT_LENGTH, HOST, PORT

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Создаем директорию для загрузок
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def require_api_key(f):
    """Декоратор для проверки API ключа"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if not api_key or api_key != API_KEY:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated_function


@app.route('/upload', methods=['POST'])
@require_api_key
def upload_video():
    """Прием видео-сегмента от клиента"""
    if 'video' not in request.files:
        return jsonify({"error": "No video file"}), 400

    file = request.files['video']
    if file.filename == '':
        return jsonify({"error": "Empty filename"}), 400

    # Создаем структуру директорий по датам
    date_str = datetime.now().strftime("%Y/%m/%d")
    upload_path = os.path.join(UPLOAD_FOLDER, date_str)
    os.makedirs(upload_path, exist_ok=True)

    # Формируем безопасное имя файла с временной меткой
    timestamp = datetime.now().strftime("%H%M%S")
    safe_filename = f"gopro_{timestamp}_{file.filename}"
    filepath = os.path.join(upload_path, safe_filename)

    # Сохраняем файл с вычислением MD5
    md5_hash = hashlib.md5()
    file.seek(0, os.SEEK_END)
    file_length = file.tell()
    file.seek(0)

    with open(filepath, 'wb') as f:
        while chunk := file.read(8192):
            f.write(chunk)
            md5_hash.update(chunk)

    # Проверка целостности
    actual_size = os.path.getsize(filepath)
    if actual_size != file_length:
        os.remove(filepath)
        return jsonify({"error": "File size mismatch"}), 500

    return jsonify({
        "status": "success",
        "filename": safe_filename,
        "size": actual_size,
        "size_mb": round(actual_size / (1024 * 1024), 2),
        "md5": md5_hash.hexdigest(),
        "path": os.path.join(date_str, safe_filename)
    }), 200


@app.route('/health', methods=['GET'])
def health_check():
    """Проверка состояния сервера"""
    import shutil
    total, used, free = shutil.disk_usage(UPLOAD_FOLDER)

    return jsonify({
        "status": "healthy",
        "storage": {
            "total_gb": round(total / (1024**3), 2),
            "used_gb": round(used / (1024**3), 2),
            "free_gb": round(free / (1024**3), 2),
            "used_percent": round((used / total) * 100, 1)
        }
    }), 200


if __name__ == '__main__':
    print(f"Сервер запущен на {HOST}:{PORT}")
    print(f"Директория загрузок: {UPLOAD_FOLDER}")
    app.run(host=HOST, port=PORT, debug=False)