#!/usr/bin/env python3
import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

YANDEX_TOKEN = os.getenv("YANDEX_TOKEN", "")
REMOTE_DIR = os.getenv("YANDEX_UPLOAD_DIR", "GoPro Test")


def upload_file(local_path, remote_name=None):
    if not YANDEX_TOKEN:
        print("Ошибка: YANDEX_TOKEN не задан в .env")
        return False

    if not os.path.exists(local_path):
        print(f"Файл не найден: {local_path}")
        return False

    if remote_name is None:
        remote_name = os.path.basename(local_path)

    headers = {"Authorization": f"OAuth {YANDEX_TOKEN}"}

    # Создать папку
    r = requests.put(
        f"https://cloud-api.yandex.net/v1/disk/resources?path={REMOTE_DIR}",
        headers=headers
    )

    # Запросить URL для загрузки
    path = f"{REMOTE_DIR}/{remote_name}"
    r = requests.get(
        f"https://cloud-api.yandex.net/v1/disk/resources/upload?path={path}&overwrite=true",
        headers=headers
    )

    if r.status_code != 200:
        print(f"Ошибка получения ссылки: HTTP {r.status_code}")
        print(r.text)
        return False

    upload_url = r.json()["href"]
    size_mb = os.path.getsize(local_path) / (1024 * 1024)

    print(f"Загрузка: {remote_name} ({size_mb:.1f} MB)...")

    with open(local_path, 'rb') as f:
        r = requests.put(upload_url, data=f, timeout=600)

    if r.status_code in (200, 201):
        print(f"Готово: {REMOTE_DIR}/{remote_name}")
        return True
    else:
        print(f"Ошибка HTTP {r.status_code}")
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование: python ya_upload_test.py <файл>")
        sys.exit(1)

    upload_file(sys.argv[1])