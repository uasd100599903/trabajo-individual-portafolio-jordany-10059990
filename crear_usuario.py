import getpass
from werkzeug.security import generate_password_hash
import app as sistema

sistema.crear_tablas()
usuario = input('Usuario: ').strip()
clave = getpass.getpass('Contraseña (mínimo 8 caracteres): ')

if usuario == '' or len(clave) < 8:
    print('El usuario no puede estar vacío y la contraseña debe tener al menos 8 caracteres.')
else:
    conexion = sistema.conectar()
    conexion.execute('DELETE FROM usuarios WHERE usuario = ?', (usuario,))
    conexion.execute('INSERT INTO usuarios (usuario, clave_hash) VALUES (?, ?)', (usuario, generate_password_hash(clave)))
    conexion.commit()
    conexion.close()
    print('Usuario guardado.')
