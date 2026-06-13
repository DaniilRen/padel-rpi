# Установка клиента для записи с GoPro 13

## Принцип работы

GoPro 13 подключается к RPi5 через обычный USB-C кабель. Камера эмулирует сетевое устройство (USB Ethernet), получает IP `172.29.129.51`. RPi5 настраивает интерфейс `usb0` с IP `172.29.129.1`. Видео передается как UDP стрим, RPi5 сохраняет его 30-минутными сегментами и отправляет на сервер. Записи на SD-карту камеры не происходит.

## Требования к оборудованию
- Raspberry Pi 5 с Raspbian OS
- GoPro 13 Hero, подключенная через USB

## Установка зависимостей

### 1. Системные компоненты (для Linux)
* обновить систему
```
sudo apt update && sudo apt upgrade -y
```
* установить пакеты
```
sudo apt install -y gphoto2 ffmpeg python3-pip python3-venv v4l-utils
```

### 2. После подключения GoPro по USB посмотреть, что камера видна системе:
``` bash
lsusb | grep -i gopro
v4l2-ctl --list-devices
```

### 3. Настройка Python окружения
* Создание виртуального окружения
```
cd /path/to/client
python3 -m venv venv
source venv/bin/activate
```
* Установка зависимостей
```
pip install -r requirements.txt
```

### 4. Конфигурация
* добавить эти строки в ~/.bashrc
```
export SERVER_URL="http://your-server.com:5000"
export API_KEY="your-secret-api-key"
export VIDEO_DIR="/home/pi/gopro_videos"
```
* Задать правило udev для автоматической настройки USB
`sudo nano /etc/udev/rules.d/99-gopro.rules` :
```
ACTION=="add", SUBSYSTEM=="net", ATTR{idVendor}=="2672", ATTR{idProduct}=="0059", RUN+="/usr/local/bin/gopro-network.sh"
```
* cоздать скрипт
`sudo nano /usr/local/bin/gopro-network.sh` :
```
#!/bin/bash
sleep 2
ip link set usb0 up
ip addr add 172.29.129.1/24 dev usb0 2>/dev/null || true
```
* дать разрешения:
```
sudo chmod +x /usr/local/bin/gopro-network.sh
sudo udevadm control --reload-rules
```

### 5. Запуск
* Активируйте окружение
`source venv/bin/activate`

* Запустите клиент
`python main.py`


#### 6. Автозапуск (systemd service)
* создать /etc/systemd/system/gopro-recorder.service
```
[Unit]
Description=GoPro Video Recorder
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/gopro-recorder/client
Environment="SERVER_URL=http://your-server.com:5000"
Environment="API_KEY=your-secret-api-key"
Environment="VIDEO_DIR=/home/pi/gopro_videos"
ExecStart=/home/pi/gopro-recorder/client/venv/bin/python /home/pi/gopro-recorder/client/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

* запустить сервис:
```
sudo systemctl enable gopro-recorder.service
sudo systemctl start gopro-recorder.service
sudo systemctl status gopro-recorder.service
```

### Проверка работы
* Статус сервиса
sudo systemctl status gopro-recorder.service

* Логи
journalctl -u gopro-recorder.service -f

* Проверка соединения с GoPro
ping 172.29.129.51

* Проверка API GoPro
curl http://172.29.129.51/gp/gpControl/info