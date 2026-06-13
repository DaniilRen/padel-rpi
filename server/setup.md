# Установка сервера для приема видео с GoPro

## Требования
- VPS или хостинг с Python 3.9+
- Минимум 2GB RAM
- Достаточно дискового пространства (каждый 30-минутный файл ~20-30GB в 5.3K)
- Статический IP или домен

## Установка

### 1. Создать Python окружение
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Конфигурация
* Создание директории для загрузок
```
sudo mkdir -p /var/uploads/gopro_videos
sudo chown -R $USER:$USER /var/uploads/gopro_videos
```
* Настройка переменных окружения
```
export UPLOAD_FOLDER="/var/uploads/gopro_videos"
export API_KEY="your-secret-api-key-here"  # Должен совпадать с клиентским
export PORT=5000
```

### 3. Запуск для разработки
```
source venv/bin/activate
python app.py
```

### 4. Production-запуск с Gunicorn и Nginx
* Создать /etc/systemd/system/gopro-server.service:
```
[Unit]
Description=GoPro Video Receiver
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/gopro-server/server
Environment="UPLOAD_FOLDER=/var/uploads/gopro_videos"
Environment="API_KEY=your-secret-api-key"
Environment="PORT=8000"
ExecStart=/opt/gopro-server/server/venv/bin/gunicorn -w 4 -b 0.0.0.0:8000 --timeout 300 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```
* Запустить сервис:
```
sudo systemctl enable gopro-server
sudo systemctl start gopro-server
```

* Nginx конфигурация
```
server {
    listen 80;
    server_name your-domain.com;
    client_max_body_size 32G;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
}
```

### Проверка работы
* API health check
```
curl http://localhost:5000/health
```

* Тестовая загрузка
dd if=/dev/zero of=test.mp4 bs=1M count=10
curl -X POST http://localhost:5000/upload \
  -H "X-API-Key: your-secret-api-key" \
  -F "video=@test.mp4"

### Логи
* Логи сервера
```
journalctl -u gopro-server -f
```

* Логи Nginx
```
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

### Firewall 
* Проставить разрешения если есть сложности сс получением данных
```
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### HTTPS
* опционально для сверки сертификатов
```
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```