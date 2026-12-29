# =====================================================================
# puerta_marco.py
# Marco común y baldas interiores de la puerta (D-37, D-24, ronda 33).
#
# Función pura: sin FreeCAD ni Qt. Reglas de validación, volumen del marco y despiece.
#
# Convenciones (de la puerta, no de cada hoja):
#   - Referencia R (D-39, ronda 34): la cara interior inferior del vano, origen (0, 0) local
#     para cualquier montaje. Batiente y basculante: el vano (Ancho, Alto). Corrediza: la
#     envolvente de las hojas juntas. El sobresalido de la fachada Parche no es referencia.
#   - Marco: R menos el hueco interior de ancho M. Es un único sólido, aunque haya varias hojas.
#     Si el cuerpo sobresale de R, el marco lo cubre por fuera (sobresalido).
#   - Baldas: p = distancia desde el origen de R hasta la cara inferior de la balda. Con
#     marco M, la validación se hace en el hueco: q = p - M, alto_hueco = H - 2M.
#   - Despiece en la convención de la hoja: largo = X, ancho = Z, espesor = Y.
# =====================================================================
import math
from typing import Any

from freecad.vdo.core.layout_modelo import EPS, LayoutError
from freecad.vdo.core.layout_posiciones import (
    parsear_posiciones,
    tamanos_tramos,
    validar_posiciones,
)
from freecad.vdo.core.puerta_despiece import calcular_corrediza

RELLENO_PANEL = "Panel"
RELLENO_VIDRIO = "Vidrio"
RELLENOS = (RELLENO_PANEL, RELLENO_VIDRIO)

SISTEMA_CORREDIZA = "Corrediza"


def validar_marco(marco: Any, ancho_cuerpo: float, alto_cuerpo: float) -> float:
    """Devuelve el ancho de marco, o lanza LayoutError. 0 significa sin marco.

    Regla: M >= 0 y 2M < min(W, H) de la envolvente, para que quede hueco interior.
    """
    m = float(marco)
    if not math.isfinite(m) or m < 0:
        raise LayoutError("El ancho del marco debe ser un número mayor o igual que 0.")
    if m > 0 and 2.0 * m >= min(float(ancho_cuerpo), float(alto_cuerpo)) - EPS:
        raise LayoutError(
            f"El marco de {m:.1f} mm ocupa toda la puerta: no queda hueco interior.")
    return m


def validar_espesor_balda(espesor: Any) -> float:
    """Devuelve el espesor de balda, o lanza LayoutError. Debe ser mayor que 0."""
    e = float(espesor)
    if not math.isfinite(e) or e <= 0:
        raise LayoutError("El espesor de la balda debe ser positivo.")
    return e


def _mensaje_en_marco(valor: float, marco: float) -> str:
    """Aviso de una balda cuya cara inferior cae dentro del marco (intervalo 0 a M)."""
    if valor < 0:
        return f"Una balda ({valor:.1f} mm) queda por debajo del vano."
    return (f"Una balda ({valor:.1f} mm) cae en el marco (intervalo 0–{marco:.1f} mm). "
            "Las posiciones se miden desde la cara interior inferior del vano.")


def posiciones_baldas(texto: str, alto_referencia: float, marco: float,
                      espesor_balda: float) -> list[float]:
    """Posiciones de las baldas en mm desde la referencia (cara interior inferior del vano).

    Texto vacío = sin baldas. Con marco, una balda que cae en el marco (0 a M) se rechaza con
    su propio aviso. El resto se valida con la regla de D-23 (validar_posiciones) sobre el hueco.
    """
    if not str(texto or "").strip():
        return []
    e = validar_espesor_balda(espesor_balda)
    m = float(marco)
    valores = parsear_posiciones(texto)
    if m > 0:
        for valor in valores:
            if valor <= m + EPS:
                raise LayoutError(_mensaje_en_marco(valor, m))
    relativas = [p - m for p in valores]
    try:
        ordenadas = validar_posiciones(relativas, float(alto_referencia) - 2.0 * m, e)
    except LayoutError as exc:
        raise LayoutError(
            f"{exc} Las posiciones se miden desde la cara interior inferior del vano.") from exc
    return [p + m for p in ordenadas]


def volumen_marco(ancho_cuerpo: float, alto_cuerpo: float, marco: float,
                  profundidad: float) -> float:
    """Volumen del marco: (2(W + H) - 4M) * M * D.

    Es el área exacta del anillo por la profundidad. El producto simple P * M * D, con
    P = 2(W + H), cuenta de más las cuatro esquinas (4 M^2 D).
    """
    m = float(marco)
    if m <= 0:
        return 0.0
    W, H, D = float(ancho_cuerpo), float(alto_cuerpo), float(profundidad)
    return (2.0 * (W + H) - 4.0 * m) * m * D


def dimensiones_referencia(sistema: str, ancho: float, alto: float, sentido: str,
                           sku: str) -> tuple[float, float]:
    """Ancho y alto de la referencia de la puerta: la cara interior inferior del vano (D-39).

    La referencia tiene origen (0, 0) en coordenadas locales. Batiente y basculante: el vano,
    con cualquier montaje; la fachada de Parche sobresale de él y no es referencia. Corrediza:
    la envolvente de las hojas juntas, que también empieza en (0, 0).
    """
    W, H = float(ancho), float(alto)
    if sistema != SISTEMA_CORREDIZA:
        return W, H
    n = 3 if sentido == "Doble" else 2
    res = calcular_corrediza(W, H, tipo_mueble="closet", n_hojas=n, prefer_sku=sku or None)
    w_hoja = float(res["ancho_hoja"])
    traslape = float(res["traslape_minimo"])
    return (n - 1) * (w_hoja - traslape) + w_hoja, float(res["alto_hoja"])


def _pieza(nombre: str, rol: str, largo: float, ancho: float, espesor: float,
           material: str, cantidad: int, tipo: str = "panel") -> dict[str, Any]:
    return {
        "nombre": nombre,
        "tipo": tipo,
        "rol": rol,
        "largo": float(largo),
        "ancho": float(ancho),
        "espesor": float(espesor),
        "orientacion": "vertical",
        "cantidad": cantidad,
        "material_ref": material,
        "cantos": {},
    }


def despiece_puerta(ancho_referencia: float, alto_referencia: float, marco: float,
                    profundidad: float, posiciones: list[float], espesor_balda: float,
                    relleno: str, material_marco: str, material_relleno: str,
                    sobresalido: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
                    ) -> list[dict[str, Any]]:
    """Piezas de la lista de corte que teselan la puerta: su suma es el volumen del cuerpo.

    La referencia es el vano (W x H). El cuerpo puede sobresalir de él: sobresalido = (izq,
    der, inf, sup) en mm, medido fuera de la referencia (cero en Embebida). Marco: cuatro
    listones que cubren el cuerpo entre el hueco (W - 2M) x (H - 2M) y su borde. Relleno: un
    tramo por hueco entre baldas. Baldas: (W - 2M) x e. Las posiciones deben venir validadas.
    """
    W, H, M, D = float(ancho_referencia), float(alto_referencia), float(marco), float(profundidad)
    e = float(espesor_balda)
    izq, der, inf, sup = (round(float(v), 6) for v in sobresalido)
    interior_w = W - 2.0 * M
    interior_h = H - 2.0 * M
    tipo = "vidrio" if relleno == RELLENO_VIDRIO else "panel"
    piezas: list[dict[str, Any]] = []
    if M > 0:
        ancho_total = W + izq + der
        piezas.append(_pieza("Marco_Inferior", "marco", ancho_total, M + inf, D, material_marco, 1))
        piezas.append(_pieza("Marco_Superior", "marco", ancho_total, M + sup, D, material_marco, 1))
        piezas.append(_pieza("Marco_Izquierdo", "marco", M + izq, interior_h, D, material_marco, 1))
        piezas.append(_pieza("Marco_Derecho", "marco", M + der, interior_h, D, material_marco, 1))
    if posiciones:
        alturas = tamanos_tramos([p - M for p in posiciones], interior_h, e)
    else:
        alturas = [interior_h]
    for i, altura in enumerate(alturas, 1):
        piezas.append(_pieza(f"Relleno_{i}", "relleno", interior_w, altura, D,
                             material_relleno, 1, tipo))
    for i, _posicion in enumerate(posiciones, 1):
        piezas.append(_pieza(f"Balda_{i}", "balda", interior_w, e, D, material_relleno, 1, tipo))
    return piezas


__all__ = [
    "RELLENO_PANEL",
    "RELLENO_VIDRIO",
    "RELLENOS",
    "SISTEMA_CORREDIZA",
    "despiece_puerta",
    "dimensiones_referencia",
    "posiciones_baldas",
    "validar_espesor_balda",
    "validar_marco",
    "volumen_marco",
]
