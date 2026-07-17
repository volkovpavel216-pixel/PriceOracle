# analytics/main.py
import sys
import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg') # ВАЖНО: Позволяет сохранять графики в файл без открытия окна
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from datetime import datetime, timedelta

# Добавляем корень проекта в пути для импорта БД
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from database.db import engine

def get_product_data(product_url: str) -> pd.DataFrame:
    """Загружает историю цен из БД в DataFrame"""
    query = """
        SELECT ph.price, ph.recorded_at
        FROM price_history ph
        JOIN products p ON ph.product_id = p.id
        WHERE p.url = :url
        ORDER BY ph.recorded_at ASC
    """
    df = pd.read_sql(query, engine, params={'url': product_url})
    df['recorded_at'] = pd.to_datetime(df['recorded_at'])
    return df

def calculate_metrics(df: pd.DataFrame) -> dict:
    """Считает базовую аналитику"""
    if df.empty:
        return {}

    current_price = df['price'].iloc[-1]
    median_price = df['price'].median()
    min_price = df['price'].min()
    max_price = df['price'].max()

    # Логика определения "Выгодной покупки"
    # Если текущая цена на 15% ниже медианы
    is_good_deal = current_price < (median_price * 0.85)

    return {
        "current_price": current_price,
        "median_price": round(median_price, 2),
        "min_price": min_price,
        "max_price": max_price,
        "is_good_deal": is_good_deal,
        "records_count": len(df)
    }

def forecast_price(df: pd.DataFrame, days_ahead: int = 7) -> pd.DataFrame:
    """Прогнозирует цену на N дней вперед с помощью Линейной Регрессии"""

    # Всегда добавляем метку is_forecast для исторических данных
    df = df.copy()  # Создаем копию, чтобы не менять оригинал
    df['is_forecast'] = False

    if len(df) < 5: # Недостаточно данных для прогноза
        print("⚠️  Недостаточно данных для ML-прогноза (нужно минимум 5 записей). Показываем только историю.")
        return df

    # Подготавливаем данные для ML
    # Превращаем даты в числовой формат (количество дней с начала эпохи)
    df['date_ordinal'] = df['recorded_at'].apply(lambda x: x.toordinal())

    X = df[['date_ordinal']]
    y = df['price']

    # Обучаем модель
    model = LinearRegression()
    model.fit(X, y)

    # Генерируем даты для прогноза
    last_date = df['recorded_at'].max()
    future_dates = [last_date + timedelta(days=i) for i in range(1, days_ahead + 1)]
    future_ordinals = [[d.toordinal()] for d in future_dates]

    # Предсказываем цены
    predicted_prices = model.predict(future_ordinals)
    # Защита от отрицательных цен (минус линейной регрессии)
    predicted_prices = [max(0, p) for p in predicted_prices]

    # Создаем DataFrame с прогнозом
    forecast_df = pd.DataFrame({
        'recorded_at': future_dates,
        'price': predicted_prices,
        'is_forecast': [True] * days_ahead
    })

    return pd.concat([df, forecast_df], ignore_index=True)

def plot_and_save(df: pd.DataFrame, metrics: dict, product_url: str):
    """Рисует график и сохраняет его в папку data"""
    if df.empty:
        return

    plt.figure(figsize=(10, 6))

    # Рисуем исторические данные
    history = df[df['is_forecast'] == False]
    plt.plot(history['recorded_at'], history['price'], marker='o', linestyle='-', color='blue', label='Историческая цена')

    # Рисуем прогноз
    forecast = df[df['is_forecast'] == True]
    if not forecast.empty:
        plt.plot(forecast['recorded_at'], forecast['price'], marker='x', linestyle='--', color='red', label='Прогноз (ML)')

    # Рисуем линию медианы ("Справедливая цена")
    if metrics.get('median_price'):
        plt.axhline(y=metrics['median_price'], color='green', linestyle=':', label=f'Медиана ({metrics["median_price"]} руб.)')

    plt.title(f"Анализ цены: {metrics.get('current_price')} руб.")
    plt.xlabel("Дата")
    plt.ylabel("Цена (руб.)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()

    # Сохраняем в файл
    os.makedirs('data/charts', exist_ok=True)
    # Используем безопасное имя файла
    safe_name = product_url.split('/')[-2] if len(product_url.split('/')) > 2 else "book"
    filename = f"data/charts/{safe_name}_chart.png"

    plt.savefig(filename, dpi=100)
    plt.close() # Освобождаем память
    print(f"✅ График сохранен: {filename}")


if __name__ == "__main__":
    # Вставьте сюда ссылку на книгу, которую вы уже парсили на 2-3 этапах!
    TEST_URL = "https://www.chitai-gorod.ru/product/slovo-o-slovah-3060943"

    print("🔍 Загрузка данных из БД...")
    df = get_product_data(TEST_URL)

    if df.empty:
        print("❌ Нет данных в БД для этой ссылки. Сначала запустите парсер!")
    else:
        print(" Расчет метрик...")
        metrics = calculate_metrics(df)
        print(f"Текущая цена: {metrics['current_price']}")
        print(f"Медиана (справедливая цена): {metrics['median_price']}")
        print(f"Это выгодная покупка? {'ДА 🔥' if metrics['is_good_deal'] else 'НЕТ'}")

        print("🤖 Запуск ML-прогнозирования...")
        df_with_forecast = forecast_price(df, days_ahead=7)

        print("🎨 Отрисовка графика...")
        plot_and_save(df_with_forecast, metrics, TEST_URL)
