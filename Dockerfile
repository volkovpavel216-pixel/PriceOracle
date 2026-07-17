# Dockerfile для PriceOracle
FROM python:3.8-slim

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Установка рабочей директории
WORKDIR /app

# Копирование зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода
COPY . .

# Создание директории для данных
RUN mkdir -p data/charts

# Переменные окружения
ENV PYTHONUNBUFFERED=1
ENV FLASK_ENV=production

# Экспонирование порта
EXPOSE 5000

# Запуск приложения через Gunicorn (production WSGI сервер)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "3", "dashboard.flask_app:app"]
