# =====================================================================
# parche_vecinos.py
# Capa 0 Pura - Recorte de la sobresalida de las fachadas Parche entre celdas contiguas.
# No importa FreeCAD ni Qt. Solo geometría de rectángulos en mm.
#
# Por qué: una fachada Parche sobresale SOBRESALIDA_PARCHE_LADO por cada lado del vano. Si la
# celda contigua de la misma fila también tiene una puerta Parche, las dos fachadas invaden la
# división y se solapan. Cada fachada llega como mucho a la mitad del hueco entre celdas, así se
# encuentran en el centro de la división y no se solapan. Sin vecino Parche no cambia nada.
# =====================================================================
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Iterable

from freecad.vdo.core.facade_contract import HOLGURA_PERIMETRAL_DEFAULT, SOLAPE_PARCHE_NOMINAL

# mm que sobresale la fachada Parche por cada lado del vano: (solape - holgura/2). Con solape 16
# y holgura 2 son 15 mm (facade_contract: fachada = vano + 2*solape - holgura).
SOBRESALIDA_PARCHE_LADO = SOLAPE_PARCHE_NOMINAL - HOLGURA_PERIMETRAL_DEFAULT / 2.0

_TOL_MM = 1e-6


@dataclass(frozen=True)
class CeldaHoja:
    """Celda hoja de la matriz: rectángulo de su vano (mm) y si su contenido es puerta Parche."""
    id: str
    x: float
    z: float
    w: float
    h: float
    parche: bool


def recorte_por_lado(hueco: float, sobresalida: float = SOBRESALIDA_PARCHE_LADO) -> float:
    """mm a recortar de la sobresalida de una fachada hacia un lado con vecino Parche.

    La fachada llega como mucho a la mitad del hueco: recorte = sobresalida - hueco / 2, sin
    bajar de 0. Con hueco 0 el recorte es la sobresalida entera y la fachada no sale hacia ese
    lado, así que las dos fachadas se tocan y no se solapan.
    """
    return max(0.0, float(sobresalida) - max(0.0, float(hueco)) / 2.0)


def recortes_parche_vecinos(celdas: Iterable[CeldaHoja],
                            sobresalida: float = SOBRESALIDA_PARCHE_LADO
                            ) -> dict[str, tuple[float, float]]:
    """Recorte (izquierda, derecha) en mm de cada celda Parche, por su vecino Parche de la fila.

    Solo se devuelve una entrada por celda Parche. Lados sin vecino Parche valen 0.
    """
    lista = list(celdas)
    resultado: dict[str, tuple[float, float]] = {}
    for celda in lista:
        if not celda.parche:
            continue
        resultado[celda.id] = (
            _recorte_del_lado(celda, lista, -1, sobresalida),
            _recorte_del_lado(celda, lista, +1, sobresalida),
        )
    return resultado


def _solapan_en_z(a: CeldaHoja, b: CeldaHoja) -> bool:
    """True si las dos celdas comparten altura (están en la misma fila)."""
    return min(a.z + a.h, b.z + b.h) - max(a.z, b.z) > _TOL_MM


def _hueco_en_lado(celda: CeldaHoja, otra: CeldaHoja, sentido: int) -> float | None:
    """Hueco entre celda y otra en la dirección sentido (+1 derecha, -1 izquierda).

    None si otra no está en ese lado.
    """
    if sentido > 0:
        hueco = otra.x - (celda.x + celda.w)
    else:
        hueco = celda.x - (otra.x + otra.w)
    return hueco if hueco >= -_TOL_MM else None


def _recorte_del_lado(celda: CeldaHoja, celdas: list[CeldaHoja], sentido: int,
                      sobresalida: float) -> float:
    """Recorte de un lado de la celda, si la celda contigua de ese lado tiene puerta Parche.

    La contigua es la más cercana en la misma fila. Si hay varias a la misma distancia, basta
    con que una sea Parche para recortar (criterio conservador: la fachada no invade).
    """
    candidatas: list[tuple[float, CeldaHoja]] = []
    for otra in celdas:
        if otra is celda or not _solapan_en_z(celda, otra):
            continue
        hueco = _hueco_en_lado(celda, otra, sentido)
        if hueco is not None:
            candidatas.append((hueco, otra))
    if not candidatas:
        return 0.0
    hueco_min = min(hueco for hueco, _otra in candidatas)
    contiguas = [otra for hueco, otra in candidatas if abs(hueco - hueco_min) <= _TOL_MM]
    if not any(otra.parche for otra in contiguas):
        return 0.0
    return recorte_por_lado(hueco_min, sobresalida)


__all__ = [
    "CeldaHoja",
    "SOBRESALIDA_PARCHE_LADO",
    "recorte_por_lado",
    "recortes_parche_vecinos",
]
