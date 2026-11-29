# Trabajo individual - Panel de Control integrado (Lab Programación III)

Nombre: Jordany Sosa | Matrícula: 100599903 | Sección: INF5170-1
Asignatura: Lab Lenguaje de Programación III

## De qué trata
Un sistema web que reúne los ejercicios del laboratorio en un solo menú. Hay que iniciar sesión para entrar.

## Requisitos del trabajo
| Requisito | Cómo se cumple |
|---|---|
| Login con usuario y contraseña | Pantalla de login. Las contraseñas se guardan con hash (nunca en texto normal). |
| Formulario de múltiples páginas guardado en BD | Menú Ejercicios > Registro en varias páginas: 3 pasos y una página de resumen. Al confirmar se guarda en la tabla `registros`. |
| Menú con el ejercicio de menú dinámico | El menú se carga con JavaScript desde `static/menu.json`. |
| Todo en la Web | Se publica en PythonAnywhere (ver abajo). |
| Lenguaje libre | Python con Flask y SQLite. |
| Uso de IA | Usé Claude como apoyo (ver abajo). |
| Documentado en GitHub | Este repositorio. |

## Qué incluye el Panel de Control (16 actividades)
| Act | Contenido | Tipo |
|---|---|---|
| 1 | Opinión sobre el material de estudio | PDF |
| 2 | Mi Página Web (portafolio) | Página web |
| 3 | 102 etiquetas HTML | Página web |
| 4 | Web Banco | Página web |
| 5 | Menú dinámico | Página web |
| 6 | Pruebas automatizadas (Playwright) | Sistema interno |
| 7 | Pruebas BDD (Gherkin) | Sistema interno |
| 8 | Performance (k6) | Sistema interno |
| 9, 10, 11 | Resúmenes XML, JSON y AJAX | PDF |
| 12 | Formulario de varias páginas con BD | Aplicación web |
| 13 | MVC (teoría) | PDF |
| 14 | Validador de cédula (módulo 10) | Aplicación web |
| 15 | Spring Framework | PDF |
| 16 | Chatbot con IA (proyecto final) | Sistema interno |

Además: **Clientes** (insertar, consultar, modificar y borrar en la BD) y enlaces a los repositorios de GitHub.
El menú lateral y las tarjetas se generan con JavaScript desde `static/menu.json` (para agregar una actividad solo se edita ese archivo).

## Seguridad
- Contraseñas con hash (`werkzeug`).
- Token CSRF en todos los formularios que envían datos.
- Consultas SQL con parámetros (evita inyección SQL).
- Las plantillas escapan el texto (evita inyección de código HTML).
- La clave de las sesiones se genera sola y no se sube a GitHub.
- No hay contraseñas escritas en el código: el usuario se crea con `crear_usuario.py`.

## Cómo ejecutarlo en mi computadora
```
pip install -r requirements.txt
python crear_usuario.py
python app.py
```
Luego abrir http://127.0.0.1:5000

## Cómo publicarlo en la Web (PythonAnywhere, cuenta gratis)
1. Crear la cuenta en https://www.pythonanywhere.com
2. En la pestaña **Consoles** abrir una consola **Bash** y escribir:
```
git clone https://github.com/USUARIO/REPOSITORIO.git
cd REPOSITORIO
python3 crear_usuario.py
```
3. Instalar las librerías: `pip3 install --user -r requirements.txt`
4. En la pestaña **Web** pulsar **Add a new web app**, escoger **Manual configuration** y la versión de Python.
5. Abrir el archivo WSGI (enlace en la pestaña Web), borrar su contenido y escribir:
```python
import sys
ruta = '/home/USUARIO_PYTHONANYWHERE/REPOSITORIO'
if ruta not in sys.path:
    sys.path.insert(0, ruta)
from app import app as application
```
6. Pulsar **Reload**. La dirección queda: https://USUARIO_PYTHONANYWHERE.pythonanywhere.com

## Credenciales
Las credenciales para la profesora se entregan en la plataforma, no se escriben en GitHub.

## Uso de inteligencia artificial
Usé Claude como apoyo para planear la estructura, escribir el código, buscar errores y mejorar la seguridad. Después probé el sistema y lo ajusté.

## Estructura
```
app.py  crear_usuario.py  requirements.txt
templates/  (páginas HTML)
static/  menu.json  menu.js  estilos.css  etiquetas.html  banco/  portafolio/  menu_dinamico/
docs/  (README y código de las pruebas y el chatbot; docs/pdf = resúmenes en PDF)
```
