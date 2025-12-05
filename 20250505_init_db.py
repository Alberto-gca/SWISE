import sqlite3

# Esto puedes ponerlo en un setup inicial
conn = sqlite3.connect('telem.db')
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS telemetry (
    timestamp TEXT,
    msg_id INTEGER,
    data TEXT
)
''')

conn.commit()
conn.close()

