#!/bin/bash
# deploy.sh - Скрипт автоматического развертывания PriceOracle на Ubuntu/Debian

echo "🚀 Начало развертывания PriceOracle..."

# Обновление системы
echo "📦 Обновление пакетов..."
sudo apt update && sudo apt upgrade -y

# Установка Python 3.8 и зависимостей
echo "🐍 Установка Python..."
sudo apt install -y python3.8 python3.8-venv python3-pip postgresql postgresql-contrib nginx

# Создание пользователя для приложения
echo "👤 Создание пользователя..."
sudo useradd -m -s /bin/bash priceoracle
sudo su - priceoracle

# Клонирование репозитория (замените на ваш URL)
echo "📥 Клонирование репозитория..."
git clone https://github.com/ВАШ_USERNAME/PriceOracle.git /home/priceoracle/app
cd /home/priceoracle/app

# Создание виртуального окружения
echo "🔧 Создание виртуального окружения..."
python3.8 -m venv venv
source venv/bin/activate

# Установка зависимостей
echo "📚 Установка зависимостей..."
pip install --upgrade pip
pip install -r requirements.txt

# Настройка базы данных PostgreSQL
echo "️ Настройка PostgreSQL..."
sudo -u postgres psql -c "CREATE USER priceoracle WITH PASSWORD 'your_secure_password';"
sudo -u postgres psql -c "CREATE DATABASE priceoracle_db OWNER priceoracle;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE priceoracle_db TO priceoracle;"

# Создание .env файла
echo "️ Создание конфигурации..."
cat > .env << EOF
DATABASE_URL=postgresql://priceoracle:your_secure_password@localhost/priceoracle_db
TELEGRAM_BOT_TOKEN=your_bot_token_here
SECRET_KEY=your_secret_key_here
EOF

# Инициализация базы данных
echo "📊 Инициализация БД..."
python -c "from database.db import init_db; init_db()"

# Настройка systemd сервиса для парсера
echo "⚙️ Настройка сервиса парсера..."
sudo tee /etc/systemd/system/priceoracle-scraper.service << EOF
[Unit]
Description=PriceOracle Scraper Service
After=network.target

[Service]
User=priceoracle
WorkingDirectory=/home/priceoracle/app
Environment="PATH=/home/priceoracle/app/venv/bin"
ExecStart=/home/priceoracle/app/venv/bin/python scheduler.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Настройка systemd сервиса для Flask
echo "⚙️ Настройка сервиса Flask..."
sudo tee /etc/systemd/system/priceoracle-web.service << EOF
[Unit]
Description=PriceOracle Flask Web Service
After=network.target

[Service]
User=priceoracle
WorkingDirectory=/home/priceoracle/app
Environment="PATH=/home/priceoracle/app/venv/bin"
ExecStart=/home/priceoracle/app/venv/bin/python dashboard/flask_app.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Запуск сервисов
echo "▶️ Запуск сервисов..."
sudo systemctl daemon-reload
sudo systemctl enable priceoracle-scraper
sudo systemctl start priceoracle-scraper
sudo systemctl enable priceoracle-web
sudo systemctl start priceoracle-web

# Настройка Nginx
echo "🌐 Настройка Nginx..."
sudo tee /etc/nginx/sites-available/priceoracle << EOF
server {
    listen 80;
    server_name your_domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/priceoracle /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

echo "✅ Развертывание завершено!"
echo " Приложение доступно по адресу: http://your_domain.com"
