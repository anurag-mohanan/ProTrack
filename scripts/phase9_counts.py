import sqlite3

PATH = r"C:\Users\anumoh\AppData\Local\protrack-pg\rehearsal\protrack-phase9-snapshot.db"
connection = sqlite3.connect(f"file:{PATH}?mode=ro", uri=True)
names = [
    row[0]
    for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"
    )
]
print("NONEMPTY")
for name in names:
    count = connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    if count:
        print(f"{name} {count}")
connection.close()
