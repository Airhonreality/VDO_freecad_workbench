# =====================================================================
# solapes_hermanas.py
# Comprobación de solapes entre piezas hermanas (fachadas, divisores, cuerpos, otros).
#
# Función pura: sin FreeCAD ni Qt.
#
# Reglas:
#   - Solo se comparan pares de piezas con el mismo contenedor (hermanas). Dos piezas sin
#     contenedor (None) son hermanas entre sí. Un par contenedor-contenido nunca es un solape.
#   - Un par solapa si las tres dimensiones de la intersección de sus cajas son mayores que
#     la tolerancia (estrictamente mayores).
#   - La tolerancia es un parámetro de la llamada; no hay valor fijo en el código.
# =====================================================================
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Optional

TIPOS_PIEZA = ("fachada", "divisor", "cuerpo", "otro")


@dataclass(frozen=True)
class Caja:
    """Caja delimitadora en mm: mínimo y máximo en X, Y, Z."""
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    z_min: float
    z_max: float


@dataclass(frozen=True)
class Pieza:
    """Pieza con identificador, contenedor (o None), tipo y caja delimitadora."""
    id: str
    contenedor: Optional[str]
    tipo: str
    caja: Caja


@dataclass(frozen=True)
class Solape:
    """Par de piezas hermanas que se solapan, con las dimensiones de la intersección en mm."""
    id_a: str
    id_b: str
    contenedor: Optional[str]
    dx: float
    dy: float
    dz: float


def _validar_pieza(pieza: Pieza) -> None:
    if pieza.tipo not in TIPOS_PIEZA:
        raise ValueError(
            f"Tipo de pieza no válido en '{pieza.id}': {pieza.tipo!r}. "
            f"Tipos admitidos: {', '.join(TIPOS_PIEZA)}.")
    c = pieza.caja
    valores = (c.x_min, c.x_max, c.y_min, c.y_max, c.z_min, c.z_max)
    if not all(math.isfinite(float(v)) for v in valores):
        raise ValueError(f"La caja de '{pieza.id}' tiene valores no finitos.")
    if c.x_min > c.x_max or c.y_min > c.y_max or c.z_min > c.z_max:
        raise ValueError(f"La caja de '{pieza.id}' tiene mínimo mayor que máximo.")


def _dimension(min_a: float, max_a: float, min_b: float, max_b: float) -> float:
    """Longitud de la intersección de dos intervalos; negativa si no se tocan."""
    return min(max_a, max_b) - max(min_a, min_b)


def detectar_solapes_hermanas(piezas: Iterable[Pieza], tolerancia_mm: float) -> list[Solape]:
    """Pares de piezas hermanas cuya intersección supera la tolerancia en X, Y y Z.

    Devuelve una lista en el orden de la entrada (par i < j). Lista vacía si no hay solapes.
    Lanza ValueError si hay identificadores repetidos, tipos desconocidos, cajas invertidas o
    una tolerancia negativa o no finita.
    """
    tol = float(tolerancia_mm)
    if not math.isfinite(tol) or tol < 0:
        raise ValueError("La tolerancia debe ser un número finito mayor o igual que 0.")
    lista = list(piezas)
    vistos: set[str] = set()
    for pieza in lista:
        _validar_pieza(pieza)
        if pieza.id in vistos:
            raise ValueError(f"Identificador de pieza repetido: '{pieza.id}'.")
        vistos.add(pieza.id)

    hallados: list[Solape] = []
    for i, a in enumerate(lista):
        for b in lista[i + 1:]:
            if a.contenedor != b.contenedor:
                continue
            ca, cb = a.caja, b.caja
            dx = _dimension(ca.x_min, ca.x_max, cb.x_min, cb.x_max)
            dy = _dimension(ca.y_min, ca.y_max, cb.y_min, cb.y_max)
            dz = _dimension(ca.z_min, ca.z_max, cb.z_min, cb.z_max)
            if dx > tol and dy > tol and dz > tol:
                hallados.append(Solape(id_a=a.id, id_b=b.id, contenedor=a.contenedor,
                                       dx=dx, dy=dy, dz=dz))
    return hallados


__all__ = [
    "Caja",
    "Pieza",
    "Solape",
    "TIPOS_PIEZA",
    "detectar_solapes_hermanas",
]
