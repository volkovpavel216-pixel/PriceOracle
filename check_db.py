# check_db.py
import sqlite3

conn = sqlite3.connect('data/price_oracle.db')
cursor = conn.cursor()

# Проверяем, есть ли таблица products
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("📁 Таблицы в базе:", [t[0] for t in tables])

# Смотрим все книги
print("\n📚 Книги в таблице products:")
cursor.execute("SELECT id, title, url FROM products")
rows = cursor.fetchall()

if not rows:
    print("   ⚠️  Таблица products ПУСТАЯ! Парсер еще не сохранял данные.")
else:
    for row in rows:
        print(f"   ID {row[0]}: {row[1][:50]}...")
        print(f"      URL: {row[2]}")
        print()

conn.close()
