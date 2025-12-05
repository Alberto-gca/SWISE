import sqlite3

# Nombre del archivo de la base de datos (se creará en el mismo directorio)
db_name = 'telem_with_datetime.db'

# Conexión a la base de datos
conn = sqlite3.connect(db_name)
c = conn.cursor()

# Crear tabla si no existe
c.execute('''
CREATE TABLE IF NOT EXISTS telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    datetime TEXT,    -- Fecha y hora local real del sistema (Jetson)
    arduino_millis TEXT,   -- Valor de millis() que viene del Arduino
    msg_id INTEGER,
    data TEXT
)
''')

conn.commit()
conn.close()

print(f"Base de datos '{db_name}' creada con la tabla 'telemetry'")

