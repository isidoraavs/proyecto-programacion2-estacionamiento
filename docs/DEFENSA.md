# Guía de defensa individual

Autora confirmada: **Isidora Valverde Santibáñez**, GitHub **isidoraavs**. La guía prepara una explicación del código y una demostración; los resultados obtenidos se consultan en [PRUEBAS.md](PRUEBAS.md). El trabajo individual requiere la validación del docente porque la consigna establece equipos de dos o tres estudiantes.

## 1. Explicar el programa en un minuto

EstacionaClaro administra un estacionamiento. Primero registra una patente con su responsable. Después abre una estadía y, al salir, calcula el cobro según la modalidad. Una suscripción de treinta días registra un pago al contratar y cubre las estadías iniciadas durante su vigencia. Los datos se conservan en un archivo SQLite y todas las operaciones se realizan desde Tkinter.

## 2. Qué hace cada archivo

| Archivo | Qué explicar |
| --- | --- |
| `main.py` | Lee los argumentos, inicia el servicio, carga ejemplos si se solicita y abre la ventana. Al cerrar, libera el servicio y destruye Tkinter. |
| `dominio.py` | Modela el vehículo y las modalidades. Contiene validaciones y las reglas de cálculo. |
| `funciones.py` | Calcula unidades, compara intervalos, filtra pagos y resume recaudación. Sus funciones puras reciben la información necesaria. |
| `servicios.py` | Coordina las operaciones completas y sus transacciones. Devuelve diccionarios para que la interfaz trabaje con resultados independientes de la sesión ORM. |
| `interfaz.py` | Lee los campos de los formularios, llama al servicio y actualiza tablas y mensajes. |
| `persistencia.py` | Define las tablas, restricciones y relaciones de `VehiculoORM`, `EstadiaORM`, `SuscripcionORM` y `PagoORM`, y prepara la conexión SQLite. |
| `tests/` | Comprueba resultados y errores de forma repetible con datos de prueba. |
| `requirements.txt` | Declara SQLAlchemy como dependencia instalable. Tkinter pertenece a la instalación de Python. |
| `INICIAR.bat` | Prepara el entorno en Windows, instala dependencias y abre el programa con ejemplos. |

Al explicar un ingreso, seguir el recorrido **formulario → servicio → validación de dominio → SQLAlchemy → tabla actualizada**.

## 3. Encapsulamiento, propiedades y validación

Un atributo como `self.__tarifa` pertenece al interior de la clase. Python transforma su nombre para reducir el acceso accidental desde fuera. Una propiedad permite usar `modalidad.tarifa` con una lectura y un setter controlados.

El setter debe verificar que la tarifa sea un entero positivo. Esta validación funciona al construir el objeto y cuando se intenta modificar la propiedad. En `Vehiculo`, las propiedades validan patente y datos del responsable.

`@property` define la lectura. `@tarifa.setter` define qué debe pasar al asignar un valor. Si una asignación es inválida, se genera un error de negocio que la interfaz presenta como mensaje.

## 4. Clase abstracta, herencia y polimorfismo

`ModalidadCobro` hereda de `ABC` y establece el contrato `calcular_importe(ingreso, salida)`. Las clases `CobroPorMinuto`, `CobroDiario` y `CobroMensual` heredan de ella e implementan ese método.

El servicio selecciona un objeto de modalidad y llama al mismo método. Cada objeto resuelve su propia fórmula. Para demostrar polimorfismo, mostrar la llamada y después las tres implementaciones.

La modalidad mensual distingue dos operaciones. `importe_contratacion` proporciona los $90.000 del contrato. `calcular_importe` devuelve $0 para la estadía cubierta. Esa separación evita registrar dos ingresos monetarios por la misma cobertura.

## 5. Minutos, días y límites de la suscripción

| Ejemplo | Unidades | Importe |
| --- | ---: | ---: |
| Un minuto y diez segundos | Dos minutos | $160 |
| Exactamente 24 horas | Un bloque diario | $12.000 |
| 24 horas y un minuto | Dos bloques diarios | $24.000 |

Las fracciones se redondean hacia arriba. La unidad mínima es un minuto o un bloque diario, según corresponda. El cálculo debe conservar la precisión de los segundos y microsegundos para que un excedente pequeño también cuente como fracción.

La suscripción dura **treinta días consecutivos**, incluso si cruza el cambio de mes. Su intervalo es `[inicio, fin)`: el inicio pertenece al período y el fin exacto queda fuera. Dos períodos que se tocan en sus extremos pueden ser adyacentes sin superponerse.

La cobertura se decide al ingresar y se conserva en la estadía. Por eso una salida posterior al vencimiento puede seguir costando $0 si el ingreso ocurrió dentro de la vigencia.

## 6. Programación funcional con los pagos del proyecto

Estos ejemplos reducidos muestran las operaciones aplicadas a los diccionarios de pagos.

```python
minuto = list(filter(lambda pago: pago["modalidad"] == "minuto", pagos))
montos = list(map(lambda pago: pago["monto"], minuto))
total = reduce(lambda acumulado, monto: acumulado + monto, montos, 0)
```

- `filter` selecciona pagos que cumplen una condición.
- `map` transforma cada pago en la información necesaria.
- `reduce`, importado de `functools`, acumula valores a partir de cero.
- `lambda` expresa una función breve usada por esas operaciones.

Localizar el uso real en `filtrar_pagos` y `resumir_recaudacion`, y seguir su llamada desde el servicio y la sección de reportes. El reporte filtra por **fecha de pago**. El historial de estadías filtra por **fecha de ingreso**.

Una función pura obtiene su resultado solo de los argumentos y conserva los datos externos. `esta_vigente(inicio, fin, referencia)` recibe la fecha de referencia. `calcular_unidades(ingreso, salida, segundos_bloque)` recibe las fechas que necesita. Así se pueden probar límites concretos sin esperar el reloj ni abrir la interfaz.

## 7. SQLAlchemy, commit, rollback y atomicidad

SQLAlchemy relaciona objetos Python con tablas SQLite. Las claves primarias identifican los registros. Las claves foráneas conectan una estadía o suscripción con su vehículo y cada pago con la operación que lo originó.

`flush()` envía los cambios pendientes a SQLite dentro de la transacción y permite obtener el identificador asignado; todavía no confirma la operación. En `registrar_vehiculo`, se usa para obtener el ID del vehículo. En `contratar_suscripcion`, obtiene el ID de la suscripción para relacionar su pago.

`commit()` confirma la transacción. `rollback()` revierte los cambios aún no confirmados cuando falla la operación, incluidos los enviados con `flush()`. Una salida con cobro debe confirmar juntas la estadía cerrada y su pago. Una contratación debe confirmar juntas la suscripción y su pago.

La atomicidad significa que ambas partes se guardan o ambas se revierten. Para explicarla, mostrar una prueba que provoca un fallo en el pago y comprueba que la otra parte tampoco quedó guardada.

El servicio inicia las escrituras con `BEGIN IMMEDIATE`. SQLite reserva el turno de escritura antes de consultar y modificar los registros. Además, un índice único parcial permite una sola estadía con salida nula por vehículo. `PagoORM` exige un único origen, estadía o suscripción, y un monto positivo; las estadías cubiertas de $0 se cierran sin crear otro pago.

El archivo SQLite permanece después de cerrar el programa. Volver a abrir el mismo archivo permite recuperar los registros. Un SQLite en memoria usado por una prueba tiene un ciclo de vida diferente y desaparece al cerrar sus conexiones.

## 8. Cinco preguntas para practicar

1. **¿Dónde hay encapsulamiento y qué evita el setter?** Mostrar un atributo con `__`, su propiedad y el rechazo de una tarifa no positiva.
2. **¿Cómo funcionan las tres modalidades sin repetir condiciones de cálculo?** Seguir `calcular_importe` en la clase abstracta y las subclases, incluyendo contratación mensual frente a estadía $0.
3. **¿Por qué una salida posterior al vencimiento puede costar cero?** Explicar el intervalo `[inicio, fin)` y la cobertura guardada al ingresar.
4. **¿Dónde se usan realmente map, filter, reduce y lambda?** Mostrar la función, los pagos de entrada y el reporte que utiliza el resultado.
5. **¿Qué ocurre si falla la escritura del pago?** Explicar transacción, commit/rollback y la comprobación de persistencia después de volver a abrir SQLite.

Practicar respuestas señalando el código, los datos de entrada y el resultado esperado. Estas preguntas son preparación y no un registro de un ensayo ya realizado.

## 9. Guion propuesto de demostración de cinco minutos

| Tiempo orientativo | Acción | Explicación |
| --- | --- | --- |
| 0:00–0:40 | Abrir con `--demo` y mostrar los módulos | Identificar Tkinter, servicio, dominio y SQLite. |
| 0:40–1:30 | Registrar un vehículo, ingresar y salir con fechas predefinidas | Mostrar el caso de un minuto y diez segundos y el monto de $160. |
| 1:30–2:20 | Mostrar dos casos diarios | Comparar exactamente 24 horas con 24 horas y un minuto. |
| 2:20–3:15 | Contratar una suscripción y cerrar una estadía cubierta | Distinguir el pago de $90.000 y el monto adicional de $0. |
| 3:15–4:10 | Intentar ingreso duplicado y consultar reporte filtrado | Mostrar el mensaje y explicar las funciones de procesamiento. |
| 4:10–5:00 | Cerrar y volver a abrir la misma base; localizar las pruebas | Mostrar persistencia y una prueba de rollback. |

Los tiempos son un guion de preparación, no una medición. El recorrido completo debe ensayarse con el entorno y los datos elegidos.
