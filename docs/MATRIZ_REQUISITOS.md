# Matriz de requisitos

Referencia de trabajo: *Proyecto_Programacion2.pdf*, apartados 1 a 11 y rúbrica de desarrollo. Las ubicaciones corresponden al código implementado. La ejecución de dominio y servicios aprobó 48 pruebas; el resultado de cada caso y el alcance de la confirmación manual de Tkinter se conservan en [PRUEBAS.md](PRUEBAS.md).

| ID | Requisito | Ubicación que debe demostrarlo | Comprobación |
| --- | --- | --- | --- |
| R01 | Registrar y consultar vehículos con patente y contacto | `dominio.Vehiculo`, servicio e interfaz | Alta válida, búsqueda y rechazo de patente repetida o vacía. |
| R02 | Registrar ingreso, fecha y modalidad | `ServicioEstacionamiento.registrar_ingreso` | V1 y V6. |
| R03 | Registrar salida, duración y monto | `registrar_salida` y jerarquía de cobro | V1, V2 y V3. |
| R04 | Contratar suscripción de 30 días y registrar su pago | `contratar_suscripcion` | V4 y V8. |
| R05 | Mostrar vehículos presentes | `listar_presentes` e interfaz | Una estadía abierta aparece y desaparece al cerrar. |
| R06 | Consultar historiales por patente, fechas y modalidad | `historial_estadias`, `historial_pagos` y controles de Tkinter | Filtros individuales y combinados. |
| R07 | Recaudación total y distribución por modalidad | `reporte_recaudacion` y `resumir_recaudacion` | V8 y fechas de pago. |
| R08 | Atributos de dominio con `__` y acceso validado | `Vehiculo` y `ModalidadCobro` | Setters y propiedades rechazan valores inválidos. |
| R09 | Clase abstracta, herencia y polimorfismo | `ModalidadCobro`, `CobroPorMinuto`, `CobroDiario`, `CobroMensual` | Mismo método `calcular_importe` con tres comportamientos. |
| R10 | Distinguir contratación mensual y estadía cubierta | `importe_contratacion` y `CobroMensual.calcular_importe` | Contrato $90.000, estadía $0 y un solo pago. |
| R11 | Usar `map`, `filter`, `reduce` y `lambda` en consultas reales | `funciones.py` y llamada desde servicios | Datos seleccionados y totales utilizados por la aplicación. |
| R12 | Al menos dos funciones puras con fechas explícitas | `calcular_unidades`, `esta_vigente`, `periodos_se_superponen` | Mismos argumentos producen mismo resultado y conservan las entradas. |
| R13 | Persistir vehículos, estadías, suscripciones y pagos mediante ORM | `persistencia.py` y operaciones SQLAlchemy del servicio | V7, claves y relaciones de los diagramas. |
| R14 | Crear tablas y conservar datos al reiniciar | Inicialización del servicio y archivo SQLite | V7. |
| R15 | Confirmar o revertir juntas salida/pago y contratación/pago | Transacciones del servicio | Fallo provocado deja ambas partes sin confirmar. |
| R16 | Evitar inconsistencias | Validaciones y restricciones de base | V6, patentes únicas y suscripciones sin superposición. |
| R17 | Operaciones completas desde Tkinter y errores manejados | `AplicacionEstacionamiento` | V9 y recorrido por formularios, tablas y reportes. |
| R18 | Separar interfaz, negocio, persistencia y procesamiento | Módulos del paquete y `main.py` | Recorrido de una operación desde el botón hasta la base. |
| R19 | README, dependencias, datos de ejemplo e informe con UML | Raíz y `docs/` | `INICIAR.bat`, instalación documentada, `--demo`, UML y reporte de 48 pruebas conservado. |
| R20 | Repositorio e historial progresivo con autoría identificable | [GitHub](https://github.com/isidoraavs/proyecto-programacion2-estacionamiento) y README | Repositorio público y autoría identificada. Trabajo individual confirmado; validar con el docente la excepción a equipos de dos o tres. |

Los montos y límites temporales deben coincidir en el código, los casos de prueba y la interfaz. La existencia de una fila en esta matriz identifica qué evidencia se necesita; el estado de ejecución se indica en el registro de pruebas.

La usuaria confirmó manualmente la apertura de la ventana, la recaudación de ejemplo de $114.160 con tres pagos y el aviso ante una patente vacía sin que se cierre el programa, registrado en V9. El control automatizado de la aplicación no completó un recorrido visual y no se aporta una captura atribuida a ese recorrido.
