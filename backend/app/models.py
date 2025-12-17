"""ORM models for the ticketing platform."""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class TicketEstado(str, Enum):
    pendiente = "pendiente"
    activo = "activo"
    atendido = "atendido"
    cancelado = "cancelado"


class NotificacionEstado(str, Enum):
    pendiente = "pendiente"
    enviada = "enviada"
    entregada = "entregada"
    fallida = "fallida"


class NotificacionTipo(str, Enum):
    confirmacion = "confirmacion"
    proximidad = "proximidad"
    turno_actual = "turno_actual"


class Sucursal(Base):
    __tablename__ = "sucursales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    direccion: Mapped[str] = mapped_column(String(255), nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    tickets: Mapped[list["Ticket"]] = relationship(
        "Ticket",
        back_populates="sucursal",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Sucursal id={self.id} nombre={self.nombre!r}>"


class Servicio(Base):
    __tablename__ = "servicios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    descripcion: Mapped[str] = mapped_column(String(255), nullable=False)
    tiempo_promedio_minutos: Mapped[int] = mapped_column(Integer, nullable=False, default=15)

    tickets: Mapped[list["Ticket"]] = relationship(
        "Ticket",
        back_populates="servicio",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Servicio id={self.id} nombre={self.nombre!r}>"


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    telefono: Mapped[str | None] = mapped_column(String(20), unique=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(50), unique=True)
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    tickets: Mapped[list["Ticket"]] = relationship("Ticket", back_populates="cliente")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Cliente id={self.id} nombre={self.nombre!r}>"


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (UniqueConstraint("numero_ticket", name="uq_ticket_numero"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero_ticket: Mapped[str] = mapped_column(String(20), nullable=False)
    estado: Mapped[TicketEstado] = mapped_column(SAEnum(TicketEstado), nullable=False, default=TicketEstado.pendiente)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    sucursal_id: Mapped[int] = mapped_column(ForeignKey("sucursales.id", ondelete="RESTRICT"), nullable=False)
    servicio_id: Mapped[int] = mapped_column(ForeignKey("servicios.id", ondelete="RESTRICT"), nullable=False)
    cliente_id: Mapped[int | None] = mapped_column(ForeignKey("clientes.id", ondelete="SET NULL"))

    sucursal: Mapped[Sucursal] = relationship("Sucursal", back_populates="tickets")
    servicio: Mapped[Servicio] = relationship("Servicio", back_populates="tickets")
    cliente: Mapped[Cliente | None] = relationship("Cliente", back_populates="tickets")
    notificaciones: Mapped[list["Notificacion"]] = relationship(
        "Notificacion",
        back_populates="ticket",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Ticket id={self.id} numero={self.numero_ticket!r} estado={self.estado}>"


class Notificacion(Base):
    __tablename__ = "notificaciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False)
    tipo: Mapped[NotificacionTipo] = mapped_column(SAEnum(NotificacionTipo), nullable=False)
    estado: Mapped[NotificacionEstado] = mapped_column(
        SAEnum(NotificacionEstado), nullable=False, default=NotificacionEstado.pendiente
    )
    fecha_envio: Mapped[datetime | None] = mapped_column(DateTime)
    intentos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mensaje: Mapped[str] = mapped_column(Text, nullable=False)

    ticket: Mapped[Ticket] = relationship("Ticket", back_populates="notificaciones")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Notificacion id={self.id} ticket={self.ticket_id} tipo={self.tipo}>"


class AuditoriaLog(Base):
    __tablename__ = "auditoria_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entidad: Mapped[str] = mapped_column(String(120), nullable=False)
    entidad_id: Mapped[int] = mapped_column(Integer, nullable=False)
    accion: Mapped[str] = mapped_column(String(50), nullable=False)
    datos_anteriores: Mapped[dict | None] = mapped_column(JSONB)
    datos_nuevos: Mapped[dict | None] = mapped_column(JSONB)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    usuario: Mapped[str | None] = mapped_column(String(120))

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AuditoriaLog entidad={self.entidad} accion={self.accion}>"


__all__ = [
    "Base",
    "Sucursal",
    "Servicio",
    "Cliente",
    "Ticket",
    "Notificacion",
    "AuditoriaLog",
    "TicketEstado",
    "NotificacionEstado",
    "NotificacionTipo",
]
