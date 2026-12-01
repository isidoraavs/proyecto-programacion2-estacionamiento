# Casos de verificación

La ejecución automatizada comprueba dominio, reglas y persistencia. La observación de Tkinter se identifica por separado como confirmación manual de la usuaria.

## Resultado de ejecución

- 48 de 48 pruebas aprobadas.
- Fallos: 0. Errores: 0. Omitidas: 0.
- Duración observada: 2.471 segundos.
- Entorno: Python 3.12.10, SQLAlchemy 2.1.9, SQLite local en directorios temporales.
- Fecha del registro: 2026-12-01T13:10:14.

```powershell
.venv\Scripts\python.exe -W error -m unittest discover -v
```

Evidencia conservada en [salida-pruebas.txt](salida-pruebas.txt) y [resultados-pruebas.json](resultados-pruebas.json).

## Nueve casos mínimos

| ID y caso | Esperado | Obtenido | Evidencia | Estado |
| --- | --- | --- | --- | --- |
| V1 - Ingreso y salida | Visita cerrada, cobro $240 por tres minutos, sin estadía activa. | La visita cerró y creó un único pago de $240; presentes quedó vacío. | test_ingreso_y_salida_por_minuto en tests/test_servicios.py | aprobado |
| V2 - Un minuto y diez segundos | 70 segundos se cobran como dos minutos: $160. | Duración 70 segundos, monto $160. | test_un_minuto_diez_segundos_son_dos_minutos en tests/test_servicios.py | aprobado |
| V3 - Bloques diarios | 24 h: $12.000. 24 h y 1 min: $24.000. | Ambos importes coinciden con los valores esperados. | test_exactamente_24_horas_un_dia; test_24_horas_un_minuto_dos_dias en tests/test_servicios.py | aprobado |
| V4 - Cobertura mensual | Un pago de $90.000 al contratar; salida cubierta por $0, incluso si vence durante la visita. | Se aplicó mensual automáticamente, salida $0 y un solo pago mensual; cobertura conservada tras vencer. | test_mensual_vigente_cubre_sin_segundo_pago; test_salida_despues_del_vencimiento_sigue_cubierta en tests/test_servicios.py | aprobado |
| V5 - Suscripción vencida | Al llegar exactamente al término, un ingreso nuevo utiliza la modalidad solicitada. | El ingreso del día 30 utilizó minuto, sin cobertura mensual. | test_exactamente_en_vencimiento_no_hay_cobertura en tests/test_servicios.py | aprobado |
| V6 - Ingresos duplicados | Un solo ingreso activo por patente, incluso con dos solicitudes concurrentes. | Se rechazó el duplicado; una solicitud concurrente fue aceptada y la otra rechazada. | test_no_admite_dos_ingresos_activos; test_dos_ingresos_concurrentes_solo_uno_es_aceptado en tests/test_servicios.py | aprobado |
| V7 - Conservación después de reiniciar | La reapertura de una conexión nueva conserva vehículos, estadías, suscripciones, pagos y totales. | Las seis consultas antes y después de reabrir SQLite fueron idénticas. | test_reabrir_programa_conserva_datos en tests/test_servicios.py | aprobado |
| V8 - Mensual contado una vez | Tres visitas mensuales cubiertas mantienen total $90.000 y un único pago. | Total $90.000, cantidad de pagos 1 y distribución mensual $90.000. | test_mensual_se_cuenta_una_vez_en_varias_estadias en tests/test_servicios.py | aprobado |
| V9 - Datos incorrectos | Rechazar datos inválidos, conservar el estado y permitir reintentar; mostrar el error sin cerrar la interfaz. | Las validaciones rechazaron fechas, tarifa y patente duplicada; el reintento válido funcionó. La usuaria confirmó que una patente vacía muestra el aviso Revisa los datos y que el programa continúa abierto. | test_salida_anterior_se_rechaza_y_puede_reintentar; test_fechas_y_tarifas_invalidas; test_patente_duplicada_normalizada en tests/test_servicios.py | aprobado |

## Comprobaciones adicionales aprobadas

| Caso | Evidencia automatizada |
| --- | --- |
| Cobertura hasta salir aunque venza la suscripción | `test_salida_despues_del_vencimiento_sigue_cubierta` |
| Períodos adyacentes permitidos y superposición rechazada | `test_rechaza_suscripciones_superpuestas_permite_adyacentes` |
| Salida y pago se revierten juntos | `test_salida_y_pago_se_revierten_juntos` |
| Suscripción y pago se revierten juntos | `test_suscripcion_y_pago_se_revierten_juntos` |
| Reporte usa la fecha del pago | `test_reporte_filtra_fecha_del_pago_no_inicio_suscripcion` |
| Inicio incluido y fin exclusivo al filtrar pagos | `test_filtra_por_fecha_pago_desde_incluido_hasta_excluido` |
| Patente y modalidad combinadas sin modificar entradas | `test_combina_patente_normalizada_y_modalidad`; `test_consultas_no_modifican_datos_recibidos` |
| Ejemplos idempotentes y una sola estadía activa concurrente | `test_ejemplos_idempotentes`; `test_dos_ingresos_concurrentes_solo_uno_es_aceptado` |

## Revisión de interfaz

Confirmaciones manuales de la usuaria: ventana, recaudación de ejemplo y error de formulario
- La aplicación fue iniciada en Windows con Python 3.12 y --demo.
- La usuaria confirmó que la ventana se abre y que Recaudación muestra $114.160 con 3 pagos.
- Distribución esperada: $160 por minuto, $24.000 diarios y $90.000 mensuales.
- El control automático de pythonw fue rechazado por la autorización de aplicaciones; esta confirmación visual procede de la usuaria.
- La primera revisión del aviso inferior no resultó visible para la usuaria. Se añadió messagebox.showerror y se reinició conservando la base. La usuaria confirmó que ahora aparece el aviso y la aplicación sigue abierta.

Las pruebas de servicio verifican los errores y el reintento en el negocio. La usuaria confirmó manualmente el mensaje visible y la continuidad de la ventana, como se indica en V9.
