"""Modelos ORM y conexión. No contiene ventanas ni fórmulas de cobro."""

from pathlib import Path

from sqlalchemy import (
    CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, String,
    create_engine, event,
)
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker


class Base(DeclarativeBase):
    pass


class VehiculoORM(Base):
    __tablename__ = "vehiculos"
    id = Column(Integer, primary_key=True)
    patente = Column(String(12), nullable=False, unique=True)
    responsable = Column(String(100), nullable=False)
    telefono = Column(String(30), nullable=False)
    correo = Column(String(150), nullable=False, default="")
    estadias = relationship("EstadiaORM", back_populates="vehiculo")
    suscripciones = relationship("SuscripcionORM", back_populates="vehiculo")


class SuscripcionORM(Base):
    __tablename__ = "suscripciones"
    id = Column(Integer, primary_key=True)
    vehiculo_id = Column(Integer, ForeignKey("vehiculos.id"), nullable=False)
    inicio = Column(DateTime, nullable=False)
    fin = Column(DateTime, nullable=False)
    monto = Column(Integer, nullable=False)
    vehiculo = relationship("VehiculoORM", back_populates="suscripciones")
    estadias = relationship("EstadiaORM", back_populates="suscripcion")
    pago = relationship("PagoORM", back_populates="suscripcion", uselist=False)
    __table_args__ = (
        CheckConstraint("fin > inicio", name="ck_periodo_suscripcion"),
        CheckConstraint("monto > 0", name="ck_precio_suscripcion"),
    )


class EstadiaORM(Base):
    __tablename__ = "estadias"
    id = Column(Integer, primary_key=True)
    vehiculo_id = Column(Integer, ForeignKey("vehiculos.id"), nullable=False)
    ingreso = Column(DateTime, nullable=False)
    salida = Column(DateTime, nullable=True)
    modalidad = Column(String(10), nullable=False)
    tarifa = Column(Integer, nullable=False)
    importe = Column(Integer, nullable=True)
    suscripcion_id = Column(Integer, ForeignKey("suscripciones.id"), nullable=True)
    vehiculo = relationship("VehiculoORM", back_populates="estadias")
    suscripcion = relationship("SuscripcionORM", back_populates="estadias")
    pago = relationship("PagoORM", back_populates="estadia", uselist=False)
    __table_args__ = (
        CheckConstraint("modalidad IN ('minuto', 'diaria', 'mensual')", name="ck_modalidad_estadia"),
        CheckConstraint("tarifa > 0", name="ck_tarifa_estadia"),
        CheckConstraint("salida IS NULL OR salida >= ingreso", name="ck_orden_estadia"),
        CheckConstraint("importe IS NULL OR importe >= 0", name="ck_importe_estadia"),
        CheckConstraint(
            "(salida IS NULL AND importe IS NULL) OR (salida IS NOT NULL AND importe IS NOT NULL)",
            name="ck_cierre_estadia",
        ),
        CheckConstraint(
            "(modalidad = 'mensual' AND suscripcion_id IS NOT NULL) OR "
            "(modalidad != 'mensual' AND suscripcion_id IS NULL)",
            name="ck_cobertura_estadia",
        ),
    )


# El índice solo considera las filas cuya salida es NULL (estadías abiertas).
# Refuerza en SQLite la validación que también realiza el servicio.
Index("uq_estadia_activa_por_vehiculo", EstadiaORM.vehiculo_id,
      unique=True, sqlite_where=EstadiaORM.salida.is_(None))


class PagoORM(Base):
    __tablename__ = "pagos"
    id = Column(Integer, primary_key=True)
    fecha_pago = Column(DateTime, nullable=False)
    modalidad = Column(String(10), nullable=False)
    monto = Column(Integer, nullable=False)
    estadia_id = Column(Integer, ForeignKey("estadias.id"), nullable=True, unique=True)
    suscripcion_id = Column(Integer, ForeignKey("suscripciones.id"), nullable=True, unique=True)
    estadia = relationship("EstadiaORM", back_populates="pago")
    suscripcion = relationship("SuscripcionORM", back_populates="pago")
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_monto_pago"),
        CheckConstraint("modalidad IN ('minuto', 'diaria', 'mensual')", name="ck_modalidad_pago"),
        CheckConstraint(
            "(estadia_id IS NOT NULL AND suscripcion_id IS NULL AND modalidad != 'mensual') OR "
            "(estadia_id IS NULL AND suscripcion_id IS NOT NULL AND modalidad = 'mensual')",
            name="ck_un_origen_pago",
        ),
    )


def crear_base(ruta=None):
    """Devuelve motor y fábrica de sesiones; crea las tablas si faltan."""
    if ruta is None:
        ruta = Path(__file__).resolve().parent.parent / "data" / "estacionamiento.db"
    ruta = Path(ruta).expanduser().resolve()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    motor = create_engine("sqlite:///" + ruta.as_posix(), connect_args={"timeout": 10})

    @event.listens_for(motor, "connect")
    def configurar_sqlite(conexion, _registro):
        cursor = conexion.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.close()

    Base.metadata.create_all(motor)
    return motor, sessionmaker(bind=motor, expire_on_commit=False), ruta
