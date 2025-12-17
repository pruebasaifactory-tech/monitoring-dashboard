"""FastAPI Application Package
=================================

El paquete `backend.app` consolida la lógica de dominio del sistema de turnos.
Este archivo inicializa metadatos, documenta los módulos disponibles y expone
utilidades ligeras para las capas superiores (routers, servicios y scripts).

Principios guiados:
1. Separación entre modelos, base de datos y servicios.
2. Uso estricto de SQLAlchemy 2.0 con tipado y sesiones contextuales.
3. Configuración centralizada mediante variables de entorno.
4. Extensibilidad para nuevas capas (notificaciones, auditoría, seguridad).

La iniciativa sigue una arquitectura por fases, por lo que este módulo ofrece
solamente utilidades neutrales que no rompen la separación acordada.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List


@dataclass(frozen=True)
class ComponentDescriptor:
    """Describe los componentes clave expuestos por el paquete.

    Aporta trazabilidad durante las primeras iteraciones y sirve para
    generar documentación automática o diagnósticos rápidos en consola.
    """

    name: str
    summary: str
    module: str


_COMPONENT_MAP: Dict[str, ComponentDescriptor] = {
    "database": ComponentDescriptor(
        name="database",
        summary="Gestión de motores SQLAlchemy y sesiones compartidas.",
        module="backend.app.database",
    ),
    "models": ComponentDescriptor(
        name="models",
        summary="Declaraciones ORM para Ticket, Cliente, Notificación y catálogos.",
        module="backend.app.models",
    ),
}


def list_components() -> List[ComponentDescriptor]:
    """Retorna los componentes oficiales expuestos por la capa de aplicación."""

    return list(_COMPONENT_MAP.values())


def get_component(name: str) -> ComponentDescriptor:
    """Obtiene la definición de un componente registrado.

    Parameters
    ----------
    name: str
        Identificador lógico tal como aparece en la documentación.
    """

    try:
        return _COMPONENT_MAP[name]
    except KeyError as exc:
        available = ", ".join(sorted(_COMPONENT_MAP)) or "<none>"
        raise KeyError(f"Componente '{name}' no registrado. Opciones: {available}") from exc


def describe_components() -> str:
    """Construye una representación de texto amigable para CLI o logs."""

    lines: List[str] = ["Componentes del paquete backend.app:"]
    for descriptor in list_components():
        lines.append(f"- {descriptor.name}: {descriptor.summary} ({descriptor.module})")
    return "\n".join(lines)


def dump_overview() -> str:
    """Retorna un bloque descriptivo con propósito y dependencias actuales."""

    header = [
        "Resumen Arquitectónico",
        "-----------------------",
        "El paquete `backend.app` mantiene el contrato entre FastAPI y la capa de datos.",
        "Incluye los conectores a PostgreSQL, los modelos ORM y, en iteraciones futuras,",
        "routers y servicios especializados que implementan RN-01 a RN-05.",
        "",
        "Módulos disponibles:",
    ]
    for descriptor in list_components():
        header.append(f"* {descriptor.name} -> {descriptor.module}")
    header.extend(
        [
            "",
            "Buenas prácticas:",
            "- Evitar dependencias circulares; importar solo desde servicios o routers.",
            "- Centralizar configuraciones en un único lugar para facilitar despliegues.",
            "- Asegurar que cada modelo incorpore marcas de tiempo y claves foráneas explícitas.",
        ]
    )
    return "\n".join(header)


__all__: Iterable[str] = (
    "ComponentDescriptor",
    "list_components",
    "get_component",
    "describe_components",
    "dump_overview",
)
