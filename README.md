# EstacionaClaro

Aplicación de escritorio para registrar vehículos, ingresos, salidas y suscripciones de un estacionamiento. Calcula cobros en pesos chilenos y permite consultar presentes, historiales y recaudación desde Tkinter.

## Autoría y condición de trabajo

| Integrante confirmada | GitHub | Participación |
| --- | --- | --- |
| Isidora Valverde Santibáñez | isidoraavs | Desarrollo, pruebas y documentación del proyecto con asistencia de IA. |

La usuaria confirmó trabajo individual. La consigna original establece equipos de dos o tres estudiantes; la modalidad individual requiere validación del docente.

Repositorio público: [isidoraavs/proyecto-programacion2-estacionamiento](https://github.com/isidoraavs/proyecto-programacion2-estacionamiento).

## Instalar y ejecutar en Windows

Se necesita Python 3.10 o posterior con Tkinter y una instalación de SQLAlchemy 2.x. Desde la carpeta del proyecto:

Para el inicio sencillo en Windows, abre `INICIAR.bat` con doble clic. Prepara el entorno virtual, instala las dependencias y abre la aplicación con datos de ejemplo. La primera instalación necesita acceso a las dependencias. Los comandos equivalentes permiten elegir explícitamente la base de datos.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Para abrir la aplicación con datos ficticios y elegir una base SQLite propia:

```powershell
.\.venv\Scripts\python.exe main.py --demo --db datos\demostracion.sqlite3
```

`--demo` agrega datos de ejemplo de forma repetible y conserva los registros existentes. `--db` permite elegir un archivo diferente. La base predeterminada es `data/estacionamiento.db`. Para conservar los datos en la siguiente ejecución, utiliza la misma ruta. La aplicación crea las tablas al preparar una base nueva.

Tkinter forma parte de la distribución oficial de Python para Windows. Si la instalación carece de ese componente, agrega Tcl/Tk desde el instalador de Python.

En una base nueva, los ejemplos incluyen `DEMO01` con pago de $160 por minuto, `DEMO02` con $24.000 diarios, `DEMO03` con un contrato de $90.000 y estadía cubierta por $0, y `DEMO04` presente. Ese conjunto inicial suma $114.160 en tres pagos. Las operaciones que se agreguen después modificarán el reporte según corresponda.

## Tarifas y reglas

| Modalidad | Tarifa | Cuándo se registra el pago |
| --- | ---: | --- |
| Por minuto | $80 por minuto iniciado, mínimo un minuto | Al registrar la salida. |
| Diaria | $12.000 por bloque de 24 horas iniciado, mínimo un bloque | Al registrar la salida. |
| Mensual | $90.000 por 30 días consecutivos | Al contratar la suscripción. |

- Una permanencia de un minuto y diez segundos ocupa dos minutos y cuesta $160.
- Exactamente 24 horas cuestan $12.000 con modalidad diaria. Veinticuatro horas y un minuto cuestan $24.000.
- La suscripción cubre desde su inicio, inclusive, hasta su término, exclusive. Una estadía iniciada durante su vigencia sigue cubierta hasta la salida.
- Una estadía cubierta se cierra con monto adicional de $0. El pago mensual queda registrado una vez, al contratar.
- Cada vehículo puede tener una sola estadía activa. Las suscripciones de una patente admiten períodos adyacentes y rechazan períodos superpuestos.
- Los reportes de recaudación filtran la fecha de registro del pago. El límite final de los períodos de consulta es exclusivo.

Las fechas de la aplicación son locales, sin zona horaria. Los formularios aceptan `YYYY-MM-DD HH:MM` o `YYYY-MM-DD HH:MM:SS`; una fecha vacía utiliza el momento de la operación.

## Ejemplo de uso

1. Registra un vehículo con patente y datos de contacto.
2. Registra su ingreso y selecciona cobro por minuto o diario.
3. Registra la salida y revisa duración e importe.
4. Consulta pagos e historial de la misma patente.
5. Para probar la modalidad mensual, contrata una suscripción y registra un ingreso dentro de su período. La salida conserva monto de $0.
6. Cierra el programa y ábrelo usando el mismo archivo SQLite para comprobar que los datos continúan disponibles.

Todas las operaciones mínimas se realizan desde las pestañas o secciones de la interfaz. El sistema registra pagos realizados y genera información para consulta.

## Organización

| Archivo o carpeta | Responsabilidad |
| --- | --- |
| `main.py` | Lee `--demo` y `--db`, crea la ventana y controla el cierre. |
| `estacionamiento/dominio.py` | Vehículo, validaciones y jerarquía de modalidades de cobro. |
| `estacionamiento/funciones.py` | Funciones puras, selección de pagos y elaboración de reportes. |
| `estacionamiento/persistencia.py` | Modelos ORM, restricciones, creación de tablas y sesiones SQLite. |
| `estacionamiento/servicios.py` | Coordina los casos de uso y las operaciones persistentes. |
| `estacionamiento/interfaz.py` | Formularios, tablas, filtros y mensajes de Tkinter. |
| `tests/` | Pruebas automatizadas del dominio, los casos de uso y la persistencia. |
| `docs/` | Matriz de requisitos, pruebas, UML, informe y preparación de la defensa. |

## Verificación y documentación

```powershell
.\.venv\Scripts\python.exe -W error -m unittest discover -v
```

La ejecución conservada aprobó 48 de 48 pruebas de dominio y servicios, sin fallos, errores u omisiones, en 2,471 segundos. El entorno fue Python 3.12.10, SQLAlchemy 2.1.9 y SQLite en archivos temporales. Los resultados obtenidos están en [docs/PRUEBAS.md](docs/PRUEBAS.md), con [salida completa](docs/salida-pruebas.txt) y [registro estructurado](docs/resultados-pruebas.json). La revisión de la interfaz se identifica por separado como confirmación manual de la usuaria.

La matriz de correspondencia está en [docs/MATRIZ_REQUISITOS.md](docs/MATRIZ_REQUISITOS.md). La [guía de defensa](docs/DEFENSA.md) explica POO, programación funcional, transacciones y un recorrido de demostración.

El [informe técnico PDF](docs/INFORME.pdf) incorpora implementación, UML y pruebas. Los [diagramas editables y sus versiones SVG](docs/UML.md) representan las clases actuales; también están disponibles en un [PDF independiente](docs/UML.pdf). La preparación del código y la documentación contó con asistencia de IA; la defensa requiere que la autora pueda explicar los archivos y reproducir sus comprobaciones.
