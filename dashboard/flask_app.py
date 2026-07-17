# dashboard/flask_app.py
from flask import Flask, render_template, jsonify, request
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database.db import SessionLocal
from database.models import Product
from analytics.main import get_product_data, calculate_metrics, forecast_price
import plotly.graph_objs as go
import plotly.utils
import json
from datetime import datetime

app = Flask(__name__)

def get_plotly_json(df_with_forecast, metrics):
    """Создает Plotly график и возвращает JSON для встраивания"""
    history = df_with_forecast[df_with_forecast['is_forecast'] == False]
    forecast = df_with_forecast[df_with_forecast['is_forecast'] == True]

    # Создаем трек для истории
    trace_history = go.Scatter(
        x=history['recorded_at'],
        y=history['price'],
        mode='lines+markers',
        name='История',
        line=dict(color='#1f77b4', width=3),
        marker=dict(size=6)
    )

    # Создаем трек для прогноза
    trace_forecast = None
    if not forecast.empty:
        trace_forecast = go.Scatter(
            x=forecast['recorded_at'],
            y=forecast['price'],
            mode='lines+markers',
            name='Прогноз',
            line=dict(color='#d62728', width=3, dash='dash'),
            marker=dict(size=6, symbol='x')
        )

    # Линия медианы
    hline = go.Scatter(
        x=[history['recorded_at'].min(), history['recorded_at'].max()],
        y=[metrics['median_price'], metrics['median_price']],
        mode='lines',
        name=f'Медиана ({metrics["median_price"]} руб.)',
        line=dict(color='green', width=2, dash='dot')
    )

    traces = [trace_history, hline]
    if trace_forecast:
        traces.append(trace_forecast)

    layout = go.Layout(
        title='Динамика цены',
        xaxis=dict(title='Дата', tickangle=45),
        yaxis=dict(title='Цена (руб.)'),
        hovermode='closest',
        showlegend=True,
        margin=dict(l=50, r=50, t=50, b=50)
    )

    fig = go.Figure(data=traces, layout=layout)
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

@app.route('/')
def index():
    """Главная страница со списком книг"""
    session = SessionLocal()
    books = session.query(Product).all()
    session.close()
    return render_template('index.html', books=books)

@app.route('/book/<int:book_id>')
def book_detail(book_id):
    """Страница с аналитикой по конкретной книге"""
    session = SessionLocal()
    book = session.query(Product).filter(Product.id == book_id).first()
    session.close()

    if not book:
        return "Книга не найдена", 404

    # Получаем данные
    df = get_product_data(book.url)
    if df.empty:
        return "Нет данных", 404

    metrics = calculate_metrics(df)
    df_with_forecast = forecast_price(df, days_ahead=7)
    plotly_json = get_plotly_json(df_with_forecast, metrics)

    return render_template('book_detail.html',
                         book=book,
                         metrics=metrics,
                         plotly_json=plotly_json,
                         history=df.to_dict('records'))

@app.route('/api/books')
def api_books():
    """API: список всех книг"""
    session = SessionLocal()
    books = session.query(Product).all()
    session.close()
    return jsonify([{
        'id': b.id,
        'title': b.title,
        'url': b.url,
        'created_at': b.created_at.isoformat() if b.created_at else None
    } for b in books])

@app.route('/api/book/<int:book_id>')
def api_book(book_id):
    """API: данные по книге"""
    session = SessionLocal()
    book = session.query(Product).filter(Product.id == book_id).first()
    session.close()

    if not book:
        return jsonify({'error': 'Not found'}), 404

    df = get_product_data(book.url)
    metrics = calculate_metrics(df)

    return jsonify({
        'title': book.title,
        'url': book.url,
        'current_price': metrics['current_price'],
        'median_price': metrics['median_price'],
        'min_price': metrics['min_price'],
        'max_price': metrics['max_price'],
        'is_good_deal': metrics['is_good_deal'],
        'records_count': metrics['records_count']
    })

if __name__ == '__main__':
    print("=" * 50)
    print(" PriceOracle Dashboard")
    print("=" * 50)
    print(" Запуск сервера...")
    print("📍 Откройте в браузере: http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
