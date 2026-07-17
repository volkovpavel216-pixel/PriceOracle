# scraper/chitai_gorod.py
import requests
from bs4 import BeautifulSoup
import time
import random
import logging
from datetime import datetime
import sys
import os

# --- КОСТЫЛЬ ДЛЯ ИМПОРТОВ ---
# Добавляем корень проекта в пути, чтобы импорты из папки database работали
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database.db import SessionLocal, init_db
from database.models import Product, PriceHistory

# Настраиваем логирование
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 6.1; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 6.1; WOW64; rv:109.0) Gecko/20100101 Firefox/115.0",
    "Mozilla/5.0 (Windows NT 6.1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36"
]

def get_random_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3",
        "Connection": "keep-alive",
    }

def parse_chitai_gorod(url: str) -> dict:
    """
    Парсит страницу книги на сайте Читай-город.
    Возвращает словарь с данными или None, если произошла ошибка.
    """
    logging.info(f"Начинаем парсинг: {url}")

    try:
        # Делаем запрос с таймаутом 10 секунд
        response = requests.get(url, headers=get_random_headers(), timeout=10)

        # Проверяем, что сайт вернул успешный ответ (код 200)
        if response.status_code == 403:
            logging.error("Ошибка 403: Доступ запрещен. Сайт распознал нас как бота.")
            return None
        elif response.status_code != 200:
            logging.error(f"Ошибка HTTP: {response.status_code}")
            return None

        # Передаем HTML-код в BeautifulSoup для удобного поиска элементов
        soup = BeautifulSoup(response.text, 'lxml')

        # --- ИЗВЛЕЧЕНИЕ ДАННЫХ ---
        # Примечание: Классы на сайте могут меняться, поэтому используем максимально устойчивые селекторы

        # 1. Название книги (обычно это главный заголовок h1)
        title_tag = soup.find('h1')
        title = title_tag.get_text(strip=True) if title_tag else "Название не найдено"

        # 2. Цена (ищем элементы, содержащие символ рубля или классы с ценой)
        # На Читай-городе цена часто лежит в блоке с data-testid или специфичным классом
        price_tag = soup.find(attrs={'data-testid': 'product-price'})
        if not price_tag:
            # Запасной вариант: ищем любой span или div, содержащий '₽' и цифры
            price_tag = soup.find(string=lambda text: text and '₽' in text and any(char.isdigit() for char in text))
            if price_tag:
                price_tag = price_tag.parent # Берем родительский элемент для надежности

        if price_tag:
            # Очищаем цену от пробелов и символа рубля, оставляем только цифры
            raw_price = price_tag.get_text(strip=True)
            # Оставляем только цифры (например, из "1 250 ₽" делаем "1250")
            clean_price = ''.join(filter(str.isdigit, raw_price))
            price = float(clean_price) if clean_price else 0.0
        else:
            price = 0.0
            logging.warning("Цена не найдена на странице.")

        # 3. Наличие (ищем слова "В наличии", "Под заказ" и т.д.)
        availability = "Неизвестно"
        availability_tags = soup.find_all(string=lambda text: text and ("в наличии" in text.lower() or "под заказ" in text.lower()))
        if availability_tags:
            availability = availability_tags[0].get_text(strip=True)

        # Собираем результат
        result = {
            "url": url,
            "title": title,
            "price": price,
            "currency": "RUB",
            "availability": availability,
            "parsed_at": datetime.now().isoformat()
        }

        logging.info(f"Успешно спарсено: '{title}' за {price} руб.")
        return result

    except requests.exceptions.Timeout:
        logging.error("Таймаут при запросе. Сайт не отвечает.")
        return None
    except requests.exceptions.RequestException as e:
        logging.error(f"Ошибка сети: {e}")
        return None
    except Exception as e:
        logging.error(f"Непредвиденная ошибка при парсинге: {e}")
        return None

# --- НОВАЯ ФУНКЦИЯ СОХРАНЕНИЯ В БД ---
def save_to_db(data: dict):
    """Сохраняет данные в БД с проверкой на аномалии"""
    init_db() # Гарантируем, что таблицы созданы
    db = SessionLocal()

    try:
        # 1. Ищем товар в БД по URL
        product = db.query(Product).filter(Product.url == data['url']).first()

        # Если товара нет - создаем его
        if not product:
            product = Product(title=data['title'], url=data['url'])
            db.add(product)
            db.commit()
            db.refresh(product)
            logging.info(f"Новый товар добавлен в БД: {data['title']}")

        # 2. ОЧИСТКА ДАННЫХ (Защита от аномалий)
        # Ищем последнюю записанную цену для этого товара
        last_price_record = db.query(PriceHistory) \
            .filter(PriceHistory.product_id == product.id) \
            .order_by(PriceHistory.recorded_at.desc()) \
            .first()

        if last_price_record and last_price_record.price > 0:
            last_price = last_price_record.price
            new_price = data['price']

            # Считаем процент изменения
            change_percent = abs(new_price - last_price) / last_price

            # Если цена скакнула более чем на 80% - это похоже на ошибку парсера
            if change_percent > 0.80:
                logging.warning(f"⚠️ АНОМАЛИЯ: Цена для '{data['title']}' скакнула с {last_price} до {new_price}. Пропускаем запись.")
                return

        # 3. Если все ок, записываем новую цену
        new_price_record = PriceHistory(product_id=product.id, price=data['price'])
        db.add(new_price_record)
        db.commit()
        logging.info(f"✅ Цена {data['price']} руб. для '{data['title']}' успешно сохранена в БД.")

    except Exception as e:
        db.rollback()
        logging.error(f"❌ Ошибка при работе с БД: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    # Для теста берем ссылку, которую вы использовали на 2 этапе
    TEST_URL = "https://www.chitai-gorod.ru/product/master-i-margarita-podarocnoe-izdanie-3120029"

    logging.info("=== Тестовый запуск с сохранением в БД ===")
    time.sleep(random.uniform(1.0, 2.0))

    book_data = parse_chitai_gorod(TEST_URL)

    if book_data and book_data['price'] > 0:
        save_to_db(book_data)
    else:
        logging.error("Не удалось получить данные или цена равна 0.")
