# scheduler.py
import logging
import sys
import os
from apscheduler.schedulers.blocking import BlockingScheduler
from datetime import datetime

# Добавляем корень в пути для импортов
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from scraper.chitai_gorod import parse_chitai_gorod, save_to_db

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Список книг, которые мы хотим отслеживать
# Добавьте сюда 2-3 ссылки на разные книги
URLS_TO_TRACK = [
    "https://www.chitai-gorod.ru/product/nikogda-nibud-kak-vyyti-iz-tupika-i-nayti-sebya-2945448",
    "https://www.chitai-gorod.ru/product/slovo-o-slovah-3060943",
]

def parsing_job():
    """Задача, которая будет выполняться по расписанию"""
    logging.info("🚀 === Запуск планового парсинга ===")
    for url in URLS_TO_TRACK:
        data = parse_chitai_gorod(url)
        if data and data['price'] > 0:
            save_to_db(data)
        # Небольшая пауза между книгами, чтобы не нагружать сайт
        import time
        time.sleep(2)

if __name__ == "__main__":
    scheduler = BlockingScheduler()

    # Настраиваем расписание: запускать каждые 5 минут (для теста)
    # В реальности поставим 'interval', hours=6
    scheduler.add_job(parsing_job, 'interval', minutes=5, id='parsing_job', next_run_time=datetime.now())

    logging.info("⏰ Планировщик запущен. Парсинг будет идти каждые 5 минут.")
    logging.info("Нажмите Ctrl+C в окне консоли, чтобы остановить.")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logging.info("Остановка планировщика...")
