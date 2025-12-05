import sqlite3

# Esto puedes ponerlo en un setup inicial
conn = sqlite3.connect('20250506_telem.db')
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS telemetry(
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    frecuencia_millis BIGINT,
    msg_id INTEGER,
    data TEXT
)
''')

conn.commit()
conn.close()

