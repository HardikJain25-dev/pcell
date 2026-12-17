from app.db.turso import get_connection

connection = get_connection()

rows = connection.execute("""
    SELECT sql
    FROM sqlite_master
    WHERE sql IS NOT NULL
    ORDER BY type, name
""").fetchall()

with open("schema_current_backup.sql", "w", encoding="utf-8") as f:
    for row in rows:
        f.write(row[0] + ";\n\n")

connection.close()

print("Current database schema exported to schema_current_backup.sql")