# server/app.py
import os
import hashlib
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify
from config import UPLOAD_FOLDER, API_KEY, MAX_CONTENT_LENGTH, HOST, PORT

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def require_api_key(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if request.headers.get('X-API-Key') != API_KEY:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapped


@app.route('/upload', methods=['POST'])
@require_api_key
def upload_video():
    if 'video' not in request.files:
        return jsonify({"error": "No video file"}), 400

    file = request.files['video']
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    date_str = datetime.now().strftime("%Y/%m/%d")
    upload_path = os.path.join(UPLOAD_FOLDER, date_str)
    os.makedirs(upload_path, exist_ok=True)

    timestamp = datetime.now().strftime("%H%M%S")
    filename = f"gopro_{timestamp}_{file.filename}"
    filepath = os.path.join(upload_path, filename)

    md5_hash = hashlib.md5()
    file.seek(0, os.SEEK_END)
    expected_size = file.tell()
    file.seek(0)

    with open(filepath, 'wb') as f:
        while chunk := file.read(8192):
            f.write(chunk)
            md5_hash.update(chunk)

    actual_size = os.path.getsize(filepath)
    if actual_size != expected_size:
        os.remove(filepath)
        return jsonify({"error": "Size mismatch"}), 500

    return jsonify({
        "status": "success",
        "filename": filename,
        "size_mb": round(actual_size / (1024 * 1024), 2),
        "md5": md5_hash.hexdigest()
    }), 200


@app.route('/health', methods=['GET'])
def health():
    import shutil
    total, used, free = shutil.disk_usage(UPLOAD_FOLDER)
    return jsonify({
        "status": "healthy",
        "storage": {
            "total_gb": round(total / (1024**3), 2),
            "free_gb": round(free / (1024**3), 2)
        }
    })


if __name__ == '__main__':
    app.run(host=HOST, port=PORT, debug=False)