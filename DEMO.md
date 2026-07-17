# 💼 PriceOracle - Портфолио проект

## Что это?

Автоматизированная система для мониторинга цен, которая:
- Автоматически собирает данные с сайтов (парсинг)
- Анализирует историю цен
- Строит прогнозы с помощью Machine Learning
- Показывает результаты в веб-интерфейсе

##  Ключевые навыки, которые демонстрирует проект

### Backend разработка
- ✅ Работа с базами данных (SQLAlchemy, SQLite/PostgreSQL)
- ✅ REST API на Flask
- ✅ Асинхронное программирование
- ✅ Работа с внешними API и парсинг

### Data Science / ML
- ✅ Очистка и подготовка данных (Pandas)
- ✅ Построение прогнозов (Linear Regression, scikit-learn)
- ✅ Визуализация данных (Plotly, Matplotlib)
- ✅ Статистический анализ

### DevOps
- ✅ Автоматизация (планировщик задач APScheduler)
- ✅ Docker (контейнеризация)
- ✅ Деплой на Linux сервер
- ✅ Работа с Git

### Software Engineering
- ✅ Чистая архитектура (разделение на модули)
- ✅ Обработка ошибок и логирование
- ✅ Переменные окружения (.env)
- ✅ Production-ready код

## 🚀 Как запустить

```bash
# Клонировать
git clone https://github.com/volkovpavel216-pixel/PriceOracle.git
cd PriceOracle

# Установить зависимости
pip install -r requirements.txt

# Запустить веб-интерфейс
python dashboard/flask_app.py

# Запустить парсер
python scheduler.py
