# =====================================================================
# layout_posiciones.py
# Posiciones explícitas de las baldas de una subdivisión en eje Y (D-23, ronda 31).
#
# Función pura: sin FreeCAD ni Qt. Es la única regla de validación de posiciones.
#
# Convención única de altura: cada posición es la distancia, en mm, desde la cara
# interior inferior del vano hasta la cara inferior de la balda. La balda ocupa
# [p, p + espesor]. Una medida tomada desde arriba se convierte antes:
#     p = alto_vano - distancia_desde_arriba - espesor
# =====================================================================
import math
from collections.abc import Sequence

from freecad.vdo.core.layout_modelo import EPS, LayoutError


def validar_posiciones(posiciones: Sequence[object], alto_vano: float,
                       espesor: float) -> list[float]:
    """Devuelve las posiciones ordenadas, o lanza LayoutError si no son válidas.

    Reglas: números finitos; al menos una; cada balda dentro del vano sin tocar sus
    bordes (p > 0 y p + espesor < alto); y consecutivas separadas más que el espesor
    (no se solapan ni se tocan, así que cada tramo tiene altura positiva).
    """
    try:
        valores = [float(p) for p in posiciones]
    except (TypeError, ValueError) as exc:
        raise LayoutError("Las posiciones de las baldas deben ser números.") from exc
    if not valores:
        raise LayoutError("Hay que indicar al menos una posición de balda.")
    if any(not math.isfinite(v) for v in valores):
        raise LayoutError("Las posiciones de las baldas deben ser números finitos.")
    alto = float(alto_vano)
    grueso = float(espesor)
    if grueso <= 0:
        raise LayoutError("El espesor de la balda debe ser positivo.")
    for valor in valores:
        if valor <= EPS:
            raise LayoutError(
                f"Una balda ({valor:.1f} mm) coincide con el borde inferior del vano.")
        if valor + grueso >= alto - EPS:
            raise LayoutError(
                f"Una balda ({valor:.1f} mm) queda fuera del vano o toca su borde superior.")
    ordenadas = sorted(valores)
    for inferior, superior in zip(ordenadas, ordenadas[1:]):
        if superior - inferior <= grueso + EPS:
            raise LayoutError(
                f"Dos baldas ({inferior:.1f} y {superior:.1f} mm) se solapan o están juntas.")
    return ordenadas


def parsear_posiciones(texto: str) -> list[float]:
    """Lee lo que escribe el usuario: números en mm separados por ';' (p. ej. "300; 1200").

    Solo convierte el texto. Los valores se validan después con validar_posiciones. La coma
    decimal no se acepta, para no confundirla con el separador.
    """
    trozos = [t.strip() for t in str(texto or "").split(";")]
    trozos = [t for t in trozos if t]
    if not trozos:
        raise LayoutError("Escribe al menos una posición de balda, en mm, separadas por ';'.")
    valores: list[float] = []
    for trozo in trozos:
        try:
            valores.append(float(trozo))
        except ValueError as exc:
            raise LayoutError(
                f"'{trozo}' no es una posición válida. Usa números en mm separados por ';'."
            ) from exc
    return valores


def validar_texto_posiciones(texto: str, alto_vano: float, espesor: float) -> list[float]:
    """Lee el texto del usuario y lo valida con la regla única de este módulo (D-47b).

    Es lo que usa el botón Aplicar antes de emitir: un texto inválido lanza LayoutError y no
    cambia nada. Devuelve las posiciones ordenadas.
    """
    return validar_posiciones(parsear_posiciones(texto), alto_vano, espesor)


def tamanos_tramos(posiciones: Sequence[float], alto_vano: float,
                   espesor: float) -> list[float]:
    """Altura de cada tramo entre baldas, de abajo arriba (n baldas dan n + 1 tramos).

    Entrada ya validada con validar_posiciones. La suma de tramos más n espesores
    es el alto del vano.
    """
    grueso = float(espesor)
    alto = float(alto_vano)
    tamanos = [float(posiciones[0])]
    for inferior, superior in zip(posiciones, posiciones[1:]):
        tamanos.append(float(superior) - float(inferior) - grueso)
    tamanos.append(alto - float(posiciones[-1]) - grueso)
    return tamanos
