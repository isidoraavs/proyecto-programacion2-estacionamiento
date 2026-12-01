# Diagramas de clases

Los diagramas representan las clases y relaciones implementadas en `dominio.py`, `servicios.py` y `persistencia.py`. `-` indica un atributo privado y `+` un miembro público. Las propiedades aparecen como atributos públicos con lectura o escritura controladas. La clase abstracta define un método que implementan las tres modalidades concretas.

La [versión PDF independiente](UML.pdf) contiene ambos diagramas para consultar o imprimir. Los SVG conservan el trazado vectorial y los bloques Mermaid permiten editar la representación.

## Dominio y cálculo polimórfico

![Clases de dominio y modalidad de cobro](diagrama-dominio.svg)

```mermaid
classDiagram
    class Vehiculo {
        -__patente: str
        -__responsable: str
        -__telefono: str
        -__correo: str
        +patente: str
        +responsable: str
        +telefono: str
        +correo: str
    }
    class ModalidadCobro {
        <<abstract>>
        -__tarifa: int
        +tarifa: int
        +calcular_importe(ingreso, salida) int
    }
    class CobroPorMinuto {
        +calcular_importe(ingreso, salida) int
    }
    class CobroDiario {
        +calcular_importe(ingreso, salida) int
    }
    class CobroMensual {
        +importe_contratacion: int
        +calcular_importe(ingreso, salida) int
    }
    class ServicioEstacionamiento {
        -__tarifas: dict
        +registrar_salida(patente, fecha) dict
        +contratar_suscripcion(patente, inicio) dict
    }
    ModalidadCobro <|-- CobroPorMinuto
    ModalidadCobro <|-- CobroDiario
    ModalidadCobro <|-- CobroMensual
    ServicioEstacionamiento ..> ModalidadCobro : usa calcular_importe
```

`ErrorNegocio` hereda de `ValueError` y representa errores esperados. La normalización de patente y las funciones de fechas se mantienen como funciones, por lo que no se dibujan como clases. `ServicioEstacionamiento` selecciona la clase mediante `TIPOS_COBRO` y utiliza la tarifa conservada en la estadía.

## Persistencia y relaciones

![Modelos y relaciones SQLAlchemy](diagrama-persistencia.svg)

```mermaid
classDiagram
    class Base {
        <<DeclarativeBase>>
    }
    class VehiculoORM {
        +id: int PK
        +patente: str UNIQUE
        +responsable: str
        +telefono: str
        +correo: str
    }
    class EstadiaORM {
        +id: int PK
        +vehiculo_id: int FK
        +ingreso: datetime
        +salida: datetime opcional
        +modalidad: str
        +tarifa: int
        +importe: int opcional
        +suscripcion_id: int FK opcional
    }
    class SuscripcionORM {
        +id: int PK
        +vehiculo_id: int FK
        +inicio: datetime
        +fin: datetime
        +monto: int
    }
    class PagoORM {
        +id: int PK
        +fecha_pago: datetime
        +modalidad: str
        +monto: int
        +estadia_id: int FK opcional UNIQUE
        +suscripcion_id: int FK opcional UNIQUE
    }
    Base <|-- VehiculoORM
    Base <|-- EstadiaORM
    Base <|-- SuscripcionORM
    Base <|-- PagoORM
    VehiculoORM "1" -- "0..*" EstadiaORM
    VehiculoORM "1" -- "0..*" SuscripcionORM
    SuscripcionORM "0..1" -- "0..*" EstadiaORM
    EstadiaORM "0..1" -- "0..1" PagoORM
    SuscripcionORM "0..1" -- "0..1" PagoORM
```

Las cuatro clases ORM heredan de `Base`, que a su vez hereda de `DeclarativeBase`. Las relaciones de pago muestran su cardinalidad estructural opcional. La restricción `ck_un_origen_pago` obliga a que cada pago tenga exactamente un origen, estadía o suscripción, y el servicio registra un pago al contratar cada suscripción en la misma transacción. Las estadías cubiertas se cierran con importe cero y conservan su vínculo con la suscripción sin crear un segundo pago.

El índice único parcial `uq_estadia_activa_por_vehiculo` considera solo filas cuya salida es nula. Las claves foráneas están activadas mediante `PRAGMA foreign_keys=ON`. Los pagos admiten importes positivos y cada origen puede asociarse a un único pago.

Las imágenes SVG son versiones vectoriales de estos mismos modelos. El informe las incorpora para que sigan siendo legibles al ampliar el PDF.
