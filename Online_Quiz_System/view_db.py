import sqlite3

conn = sqlite3.connect('instance/quiz_system.db')
cursor = conn.cursor()

# Get all table names
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [row[0] for row in cursor.fetchall()]

for table in tables:
    print(f"\n==================== {table} ====================")
    cursor.execute(f"SELECT * FROM {table};")
    columns = [desc[0] for desc in cursor.description]
    print(" | ".join(columns))
    print("-" * 50)
    rows = cursor.fetchall()
    if not rows:
        print("(No rows stored yet)")
    for row in rows:
        print(" | ".join(str(val) for val in row))

conn.close()