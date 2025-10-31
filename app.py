from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = 'clave_secreta_segura'

# -----------------------------
# CONEXIÓN BASE DE DATOS
# -----------------------------
def get_db_connection():
    conn = sqlite3.connect('encuesta.db')
    conn.row_factory = sqlite3.Row
    return conn

# -----------------------------
# CREAR TABLAS SI NO EXISTEN
# -----------------------------
def init_db():
    conn = get_db_connection()

    # Tabla de usuarios
    conn.execute('''
        CREATE TABLE IF NOT EXISTS personas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            clave TEXT NOT NULL
        )
    ''')

    # Tabla de opciones de encuesta
    conn.execute('''
        CREATE TABLE IF NOT EXISTS opciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            texto TEXT NOT NULL,
            votos INTEGER DEFAULT 0
        )
    ''')

    # Tabla de respuestas de la encuesta
    conn.execute('''
        CREATE TABLE IF NOT EXISTS respuestas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entrevistador TEXT NOT NULL,
            nombre TEXT NOT NULL,
            apellido TEXT NOT NULL,
            telefono TEXT,
            correo TEXT,
            pregunta1 TEXT,
            pregunta2 TEXT,
            pregunta3 TEXT
        )
    ''')

    # Insertar usuarios por defecto si no existen
    usuarios_existentes = conn.execute('SELECT COUNT(*) as total FROM personas').fetchone()['total']
    if usuarios_existentes == 0:
        personas = [
            ('Luis', '1234'),
            ('Ana', 'abcd'),
            ('Carlos', 'clave'),
            ('María', 'pass1'),
            ('Pedro', 'pass2')
        ]
        conn.executemany('INSERT INTO personas (nombre, clave) VALUES (?, ?)', personas)

    # Insertar opciones de encuesta por defecto si no existen
    opciones_existentes = conn.execute('SELECT COUNT(*) as total FROM opciones').fetchone()['total']
    if opciones_existentes == 0:
        opciones = ['Python', 'JavaScript', 'C#', 'Java', 'C++']
        conn.executemany('INSERT INTO opciones (texto) VALUES (?)', [(op,) for op in opciones])

    conn.commit()
    conn.close()

# -----------------------------
# RUTAS
# -----------------------------

@app.route('/')
def index():
    """Página principal"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Página de inicio de sesión"""
    conn = get_db_connection()
    personas = conn.execute('SELECT * FROM personas').fetchall()
    conn.close()

    if request.method == 'POST':
        usuario_id = request.form['usuario']
        clave = request.form['clave']

        conn = get_db_connection()
        persona = conn.execute('SELECT * FROM personas WHERE id = ? AND clave = ?', (usuario_id, clave)).fetchone()
        conn.close()

        if persona:
            session['usuario'] = persona['nombre']
            return redirect(url_for('preguntas'))
        else:
            error = "Contraseña incorrecta."
            return render_template('login.html', personas=personas, error=error)

    return render_template('login.html', personas=personas)

@app.route('/preguntas', methods=['GET', 'POST'])
def preguntas():
    """Página de encuesta con formulario personalizado"""
    if 'usuario' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        nombre = request.form['nombre']
        apellido = request.form['apellido']
        telefono = request.form.get('telefono')
        correo = request.form['correo']
        pregunta1 = request.form['pregunta1']
        pregunta2 = request.form['pregunta2']
        pregunta3 = request.form['pregunta3']

        conn = get_db_connection()
        conn.execute('''
            INSERT INTO respuestas 
            (entrevistador, nombre, apellido, telefono, correo, pregunta1, pregunta2, pregunta3)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (session['usuario'], nombre, apellido, telefono, correo, pregunta1, pregunta2, pregunta3))
        conn.commit()
        conn.close()

        return redirect(url_for('resultados'))

    return render_template('preguntas.html', usuario=session['usuario'])

@app.route('/resultados')
def resultados():
    """Muestra resultados de la encuesta"""
    conn = get_db_connection()

    # Traer solo las opciones con votos > 0
    opciones = conn.execute('SELECT * FROM opciones WHERE votos > 0 ORDER BY votos DESC').fetchall()

    entrevistadores = conn.execute('''
        SELECT entrevistador, COUNT(*) AS puntos
        FROM respuestas
        GROUP BY entrevistador
        ORDER BY puntos DESC
    ''').fetchall()

    conn.close()

    mejor_puntuacion = 0
    mejor_entrevistador = None

    if entrevistadores:
        mejor_puntuacion = entrevistadores[0]['puntos']
        mejor_entrevistador = entrevistadores[0]['entrevistador']

    return render_template('resultados.html', opciones=opciones, entrevistadores=entrevistadores,
                           mejor_entrevistador=mejor_entrevistador, mejor_puntuacion=mejor_puntuacion)


@app.route('/logout')
def logout():
    """Cierra la sesión"""
    session.pop('usuario', None)
    return redirect(url_for('index'))

# -----------------------------
# EJECUCIÓN PRINCIPAL
# -----------------------------
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
