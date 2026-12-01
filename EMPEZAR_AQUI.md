# Para abrir, practicar y defender EstacionaClaro

Autora: Isidora Valverde Santibáñez, GitHub `isidoraavs`.

## Abrir el programa

Abre `INICIAR.bat` con doble clic. La aplicación conserva sus datos en `data/estacionamiento.db`. Los cuatro vehículos `DEMO01` a `DEMO04` son ficticios. En una base nueva, los ejemplos muestran $114.160 de recaudación y tres pagos.

Para entregar, el repositorio es https://github.com/isidoraavs/proyecto-programacion2-estacionamiento. El informe está en `docs/INFORME.pdf` y los diagramas en `docs/UML.pdf`. La guía completa de conceptos y preguntas está en `docs/DEFENSA.md`.

## Primera práctica: cobrar 70 segundos

Las fechas del 28/11 siguientes son **datos ficticios para demostrar los cálculos**. No son fechas de desarrollo ni de ejecución de las pruebas del proyecto.

1. En **Vehículos**, registra `DEF001`, responsable `Persona de prueba` y teléfono `912345678`. El correo puede quedar vacío.
2. En **Ingresos y salidas**, registra su ingreso con modalidad **Por minuto** y fecha `2026-11-28 10:00:00`.
3. Registra la salida de la misma patente con fecha `2026-11-28 10:01:10`.
4. Comprueba que el monto sea **$160** y que el vehículo ya no aparezca entre los presentes.
5. En **Historial**, busca `DEF001`: debe existir una visita cerrada y un pago.

Entre ambas horas transcurrieron 70 segundos. Un minuto son 60 segundos: se inició un segundo minuto y se cobra completo. Dos minutos por $80 dan $160. Si repites la demostración, utiliza otra patente de prueba o fechas posteriores a su última salida; la aplicación rechaza duplicados y visitas superpuestas.

## Segunda práctica: distinguir contrato mensual y visita

1. Registra otro vehículo ficticio, `DEF002`.
2. En **Suscripciones**, contrata desde `2026-11-28 10:00:00`. La vigencia termina treinta días después, el `2026-12-28 10:00:00`.
3. El pago de contratación es **$90.000** y su fecha de registro corresponde al momento en que se pulsa y confirma contratar.
4. Registra ingreso de `DEF002` el `2026-11-28 11:00:00`. Puedes elegir Por minuto: el servicio detecta la suscripción y aplica Mensual automáticamente.
5. Registra su salida el `2026-11-28 12:00:00`. El cobro adicional es **$0**. Revisa que la contratación tenga un solo pago y la visita no genere otro.

Una visita iniciada dentro de la vigencia sigue cubierta aunque salga después del vencimiento. Un ingreso nuevo exactamente a la hora de término queda fuera de esa suscripción.

## El recorrido que debes comprender

Cuando pulsas un botón, `interfaz.py` lee los campos. Llama a `servicios.py`, que coordina la operación y valida sus reglas. El cálculo está en `dominio.py`. Los objetos ORM de `persistencia.py` guardan la información. Las funciones de `funciones.py` seleccionan y resumen pagos para los reportes. Después se actualizan las tablas de la ventana.

Un **vehículo** guarda su patente y contacto. Una **estadía** representa una visita concreta. Una **suscripción** cubre un período de treinta días. Un **pago** registra dinero recibido y tiene un único origen: una salida con cobro o una contratación.

## Seis ideas para explicar con tus palabras

- **Encapsulamiento:** `__tarifa` y los atributos privados de `Vehiculo` se leen mediante propiedades. Los setters comprueban los datos antes de modificarlos. `__` reduce accesos accidentales; no es una contraseña.
- **Clase abstracta:** `ModalidadCobro` fija el método que toda modalidad debe implementar. No representa una tarifa concreta por sí sola.
- **Herencia:** `CobroPorMinuto`, `CobroDiario` y `CobroMensual` heredan ese contrato y la propiedad validada de tarifa.
- **Polimorfismo:** el servicio llama a `calcular_importe(ingreso, salida)` sobre la modalidad elegida. Cada subclase ejecuta su regla; el servicio no contiene una cadena de fórmulas según el tipo.
- **Programación funcional:** `filter` elige pagos, `map` transforma sus datos y `reduce` acumula montos. `lambda` expresa las operaciones breves. Estas funciones se ejecutan al consultar los reportes.
- **Persistencia y atomicidad:** SQLAlchemy trabaja con las tablas SQLite. `commit` confirma; `rollback` deshace lo pendiente si falla algo. La salida y su pago se guardan juntas, igual que la suscripción y su pago.

Dos funciones puras fáciles de mostrar son `calcular_unidades` y `esta_vigente`. Reciben las fechas como argumentos, no consultan la base ni el reloj, y no cambian datos externos. Eso permite verificar casos concretos sin esperar minutos o días reales.

## Qué revisar antes de presentar

Abre los cinco apartados de la interfaz. Localiza en el código una propiedad y su setter, la clase abstracta, las tres fórmulas y la llamada polimórfica del servicio. Después localiza `filter`, `map`, `reduce`, `commit` y `rollback`. En `tests/test_servicios.py`, muestra cómo una prueba provoca un fallo en el pago y comprueba que tampoco se guardó el cierre o la suscripción.

El informe conserva la ejecución real de 48 pruebas aprobadas. La comprobación visual de recaudación y del aviso de patente vacía fue confirmada manualmente por la usuaria. Las fechas y tiempos de ese registro son reales; los casos del 28/11 de esta guía son ejemplos de datos.
