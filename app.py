import os
import re
import secrets
import sqlite3
import time
from functools import wraps

import markdown
from flask import Flask, send_from_directory, render_template, request, redirect, url_for, session, abort, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

CARPETA = os.path.dirname(os.path.abspath(__file__))
BASE_DE_DATOS = os.path.join(CARPETA, 'datos.db')
TIPOS_DE_CUENTA = ['Ahorro', 'Corriente', 'Nómina']

app = Flask(__name__)


def clave_secreta():
    # la clave de las sesiones se guarda en un archivo que no se sube a GitHub
    if os.environ.get('SECRET_KEY'):
        return os.environ['SECRET_KEY']
    ruta = os.path.join(CARPETA, 'secret.key')
    if not os.path.exists(ruta):
        with open(ruta, 'w') as archivo:
            archivo.write(secrets.token_hex(32))
    with open(ruta) as archivo:
        return archivo.read().strip()


app.config.update(SECRET_KEY=clave_secreta(), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')


# ---------- base de datos ----------
def conectar():
    conexion = sqlite3.connect(BASE_DE_DATOS)
    conexion.row_factory = sqlite3.Row
    return conexion


def crear_tablas():
    conexion = conectar()
    conexion.executescript('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT NOT NULL UNIQUE,
            clave_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            correo TEXT NOT NULL UNIQUE,
            telefono TEXT,
            tipo_cuenta TEXT NOT NULL,
            saldo REAL NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS registros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            apellido TEXT NOT NULL,
            fecha_nacimiento TEXT NOT NULL,
            correo TEXT NOT NULL,
            telefono TEXT NOT NULL,
            direccion TEXT NOT NULL,
            ciudad TEXT NOT NULL,
            tipo_cuenta TEXT NOT NULL,
            monto_inicial REAL NOT NULL,
            creado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    conexion.commit()
    conexion.close()


# ---------- seguridad: login y CSRF ----------
def token_csrf():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(16)
    return session['csrf']


app.jinja_env.globals['csrf_token'] = token_csrf


@app.before_request
def proteger_formularios():
    if request.method == 'POST':
        token = session.get('csrf')
        if not token or request.form.get('csrf') != token:
            abort(400)


def login_requerido(funcion):
    @wraps(funcion)
    def envoltura(*args, **kwargs):
        if 'usuario' not in session:
            return redirect(url_for('login'))
        return funcion(*args, **kwargs)
    return envoltura


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ''
    if request.method == 'POST':
        usuario = request.form.get('usuario', '').strip()
        clave = request.form.get('clave', '')
        conexion = conectar()
        fila = conexion.execute('SELECT * FROM usuarios WHERE usuario = ?', (usuario,)).fetchone()
        conexion.close()
        if fila and check_password_hash(fila['clave_hash'], clave):
            session.clear()
            session['usuario'] = usuario
            return redirect(url_for('inicio'))
        time.sleep(1)
        error = 'Usuario o contraseña incorrectos.'
    return render_template('login.html', error=error)


@app.route('/salir', methods=['POST'])
def salir():
    session.clear()
    return redirect(url_for('login'))


@app.route('/')
@login_requerido
def inicio():
    return render_template('inicio.html')


# ---------- validar cédula (módulo 10) ----------
def validar_cedula(texto):
    numeros = re.sub(r'[\s-]', '', texto)
    if not re.fullmatch(r'\d{11}', numeros):
        return False, 'La cédula debe tener 11 dígitos.'
    suma = 0
    for i, letra in enumerate(numeros[:10]):
        producto = int(letra) * (1 if i % 2 == 0 else 2)
        suma += producto // 10 + producto % 10
    digito = (10 - suma % 10) % 10
    if digito == int(numeros[10]):
        return True, 'Cédula válida.'
    return False, 'Cédula inválida: el dígito verificador debería ser ' + str(digito) + '.'


@app.route('/cedula', methods=['GET', 'POST'])
@login_requerido
def cedula():
    cedula_escrita, resultado = '', None
    if request.method == 'POST':
        cedula_escrita = request.form.get('cedula', '').strip()
        resultado = validar_cedula(cedula_escrita)
    return render_template('cedula.html', cedula=cedula_escrita, resultado=resultado)


@app.route('/api/cedula/<numero>')
@login_requerido
def api_cedula(numero):
    valida, mensaje = validar_cedula(numero)
    return jsonify({'cedula': numero, 'valida': valida, 'mensaje': mensaje})


# ---------- clientes (insertar, consultar, modificar, borrar) ----------
@app.route('/clientes')
@login_requerido
def clientes():
    buscar = request.args.get('buscar', '').strip()
    editar = request.args.get('editar', '')
    conexion = conectar()
    texto = '%' + buscar + '%'
    lista = conexion.execute('SELECT * FROM clientes WHERE nombre LIKE ? OR correo LIKE ? ORDER BY id DESC',
                             (texto, texto)).fetchall()
    cliente = None
    if editar.isdigit():
        cliente = conexion.execute('SELECT * FROM clientes WHERE id = ?', (editar,)).fetchone()
    conexion.close()
    return render_template('clientes.html', lista=lista, cliente=cliente, buscar=buscar, tipos=TIPOS_DE_CUENTA)


@app.route('/clientes/guardar', methods=['POST'])
@login_requerido
def guardar_cliente():
    id_cliente = request.form.get('id', '')
    nombre = request.form.get('nombre', '').strip()
    correo = request.form.get('correo', '').strip()
    telefono = request.form.get('telefono', '').strip()
    tipo = request.form.get('tipo_cuenta', '')
    destino = url_for('clientes', editar=id_cliente) if id_cliente else url_for('clientes')

    try:
        saldo = float(request.form.get('saldo', '0'))
    except ValueError:
        saldo = -1
    if nombre == '' or len(nombre) > 60:
        flash('El nombre es obligatorio (máximo 60 letras).')
    elif '@' not in correo or '.' not in correo:
        flash('El correo no es válido.')
    elif tipo not in TIPOS_DE_CUENTA:
        flash('Escoge un tipo de cuenta.')
    elif saldo < 0:
        flash('El saldo debe ser un número mayor o igual a 0.')
    else:
        conexion = conectar()
        try:
            if id_cliente == '':
                conexion.execute('INSERT INTO clientes (nombre, correo, telefono, tipo_cuenta, saldo) VALUES (?, ?, ?, ?, ?)',
                                 (nombre, correo, telefono, tipo, saldo))
                flash('Cliente agregado.')
            else:
                conexion.execute('UPDATE clientes SET nombre = ?, correo = ?, telefono = ?, tipo_cuenta = ?, saldo = ? WHERE id = ?',
                                 (nombre, correo, telefono, tipo, saldo, id_cliente))
                flash('Cliente modificado.')
            conexion.commit()
            destino = url_for('clientes')
        except sqlite3.IntegrityError:
            flash('Ese correo ya está registrado.')
        conexion.close()
    return redirect(destino)


@app.route('/clientes/eliminar/<int:id_cliente>', methods=['POST'])
@login_requerido
def eliminar_cliente(id_cliente):
    conexion = conectar()
    conexion.execute('DELETE FROM clientes WHERE id = ?', (id_cliente,))
    conexion.commit()
    conexion.close()
    flash('Cliente eliminado.')
    return redirect(url_for('clientes'))


# ---------- formulario de varias páginas (se guarda en la base de datos) ----------
CAMPOS = {
    1: ['nombre', 'apellido', 'fecha_nacimiento', 'correo'],
    2: ['telefono', 'direccion', 'ciudad'],
    3: ['tipo_cuenta', 'monto_inicial'],
}


def validar_paso(paso, valores):
    for campo, valor in valores.items():
        if valor == '' or len(valor) > 80:
            return 'Todos los campos son obligatorios (máximo 80 letras).'
    if paso == 1:
        if '@' not in valores['correo'] or '.' not in valores['correo']:
            return 'El correo no es válido.'
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', valores['fecha_nacimiento']):
            return 'La fecha de nacimiento no es válida.'
    if paso == 2 and not re.fullmatch(r'[0-9 +()-]{7,20}', valores['telefono']):
        return 'El teléfono no es válido.'
    if paso == 3:
        if valores['tipo_cuenta'] not in TIPOS_DE_CUENTA:
            return 'Escoge un tipo de cuenta.'
        try:
            if float(valores['monto_inicial']) < 0:
                return 'El monto no puede ser negativo.'
        except ValueError:
            return 'El monto debe ser un número.'
    return ''


@app.route('/registro/<int:paso>', methods=['GET', 'POST'])
@login_requerido
def registro(paso):
    if paso not in (1, 2, 3, 4):
        abort(404)
    datos = session.get('registro', {})
    anteriores = [c for p in range(1, paso) for c in CAMPOS[p]]
    if any(c not in datos for c in anteriores):
        return redirect(url_for('registro', paso=1))

    if request.method == 'POST':
        if paso == 4:
            conexion = conectar()
            conexion.execute('''INSERT INTO registros (nombre, apellido, fecha_nacimiento, correo, telefono,
                                direccion, ciudad, tipo_cuenta, monto_inicial) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                             (datos['nombre'], datos['apellido'], datos['fecha_nacimiento'], datos['correo'],
                              datos['telefono'], datos['direccion'], datos['ciudad'], datos['tipo_cuenta'],
                              float(datos['monto_inicial'])))
            conexion.commit()
            conexion.close()
            session.pop('registro', None)
            flash('Registro guardado en la base de datos.')
            return redirect(url_for('registros'))
        valores = {c: request.form.get(c, '').strip() for c in CAMPOS[paso]}
        error = validar_paso(paso, valores)
        if error:
            datos.update(valores)
            return render_template('registro.html', paso=paso, datos=datos, error=error, tipos=TIPOS_DE_CUENTA)
        datos.update(valores)
        session['registro'] = datos
        return redirect(url_for('registro', paso=paso + 1))
    return render_template('registro.html', paso=paso, datos=datos, error='', tipos=TIPOS_DE_CUENTA)


@app.route('/registros')
@login_requerido
def registros():
    conexion = conectar()
    lista = conexion.execute('SELECT * FROM registros ORDER BY id DESC').fetchall()
    conexion.close()
    return render_template('registros.html', lista=lista)


# ---------- actividades: PDF, páginas web y documentos internos ----------
DOCUMENTOS_PDF = {
    'OPINION': 'Act 1: Opinión sobre el material de estudio',
    'XML': 'Act 9: Resumen de XML y su uso',
    'JSON': 'Act 10: Resumen de JSON y su uso',
    'AJAX': 'Act 11: Resumen de AJAX y su funcionamiento',
    'MVC': 'Act 13: MVC en el desarrollo web moderno',
    'SPRING': 'Act 15: Spring Framework',
}
DOCUMENTOS_INTERNOS = {
    'playwright': ('playwright.md', ['ui.spec.js', 'api.spec.js']),
    'gherkin': ('gherkin.md', ['menu_dinamico.feature']),
    'k6': ('k6.md', ['prueba_carga.js']),
    'chatbot': ('chatbot.md', ['servidor.js', 'buscador.js']),
}


@app.route('/ver/pdf/<clave>')
@login_requerido
def ver_pdf(clave):
    if clave not in DOCUMENTOS_PDF:
        abort(404)
    return render_template('marco.html', titulo=DOCUMENTOS_PDF[clave],
                           origen=url_for('archivo_pdf', clave=clave))


@app.route('/archivo/pdf/<clave>')
@login_requerido
def archivo_pdf(clave):
    if clave not in DOCUMENTOS_PDF:
        abort(404)
    return send_from_directory(os.path.join(CARPETA, 'docs', 'pdf'), clave + '.pdf')


@app.route('/ver/web/<path:ruta>')
@login_requerido
def ver_web(ruta):
    # solo se muestran páginas que están dentro de static/
    base = os.path.realpath(os.path.join(CARPETA, 'static'))
    destino = os.path.realpath(os.path.join(base, ruta))
    if not destino.startswith(base + os.sep) or not os.path.isfile(destino):
        abort(404)
    return render_template('marco.html', titulo=ruta, origen=url_for('static', filename=ruta))


@app.route('/doc/<clave>')
@login_requerido
def documento(clave):
    if clave not in DOCUMENTOS_INTERNOS:
        abort(404)
    archivo, codigos = DOCUMENTOS_INTERNOS[clave]
    with open(os.path.join(CARPETA, 'docs', archivo), encoding='utf-8') as f:
        html = markdown.markdown(f.read(), extensions=['fenced_code', 'tables'])
    lista = []
    for nombre in codigos:
        with open(os.path.join(CARPETA, 'docs', 'codigo', nombre), encoding='utf-8') as f:
            lista.append((nombre, f.read()))
    return render_template('doc.html', contenido=html, codigos=lista)


crear_tablas()

if __name__ == '__main__':
    app.run(debug=True)
