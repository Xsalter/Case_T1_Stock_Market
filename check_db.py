import sqlite3

connection = sqlite3.connect("validation.db")
cursor = connection.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

print("Таблицы в базе данных:")
for table in tables:
    print(f"  - {table[0]}")

print()
print("Последние запуски:")
cursor.execute(
    "SELECT id, scenario_code, business_date, status FROM validation_runs "
    "ORDER BY created_at DESC LIMIT 5"
)
for row in cursor.fetchall():
    print(f"  {row[0]}  {row[1]}  {row[2]}  {row[3]}")

connection.close()
