# =====================================================================
# puerta_marco.py
# Marco común y baldas interiores de la puerta (D-37, D-24, ronda 33).
#
# Función pura: sin FreeCAD ni Qt. Reglas de validación, volumen del marco y despiece.
#
# Convenciones (de la puerta, no de cada hoja):
#   - Envolvente E: caja del conjunto de hojas (batiente y basculante: el cuerpo; corrediza:
#     las hojas juntas). Profundidad D = espesor de E en Y.
#   - Marco: E menos el hueco interior. Es un único sólido, aunque haya varias hojas.
#   - Baldas: p = distancia desde la cara inferior del cuerpo hasta la cara inferior de la
#     balda. Con marco M, la validación se hace en el hueco: q = p - M, alto_hueco = H - 2M.
#   - Despiece en la convención de la hoja: largo = X, ancho = Z, espesor = Y.
# =====================================================================
import math
from typing import Any

from freecad.vdo.core.facade_contract import (
    HOLGURA_PERIMETRAL_DEFAULT,
    MONTAJE_PARCHE,
    SOLAPE_PARCHE_NOMINAL,
    calcular_fachada_base,
)
from freecad.vdo.core.layout_modelo import EPS, LayoutError
from freecad.vdo.core.layout_posiciones import (
    parsear_posiciones,
    tamanos_tramos,
    validar_posiciones,
)
from freecad.vdo.core.puerta_despiece import ajuste_altura_apertura, calcular_corrediza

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


def posiciones_baldas(texto: str, alto_cuerpo: float, marco: float,
                      espesor_balda: float) -> list[float]:
    """Posiciones de las baldas en mm desde la cara inferior del cuerpo, ordenadas.

    Texto vacío = sin baldas. La validación es la de D-23 (validar_posiciones) sobre el hueco
    interior. Un error se devuelve con la referencia de la medida.
    """
    if not str(texto or "").strip():
        return []
    e = validar_espesor_balda(espesor_balda)
    m = float(marco)
    valores = parsear_posiciones(texto)
    relativas = [p - m for p in valores]
    try:
        ordenadas = validar_posiciones(relativas, float(alto_cuerpo) - 2.0 * m, e)
    except LayoutError as exc:
        raise LayoutError(
            f"{exc} Las posiciones se miden desde la cara inferior de la puerta.") from exc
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


def dimensiones_cuerpo(sistema: str, ancho: float, alto: float, montaje: str, sentido: str,
                       apertura: str, sku: str) -> tuple[float, float]:
    """Ancho y alto de la envolvente de la puerta, con la misma regla que la geometría.

    Batiente y basculante: fachada de parche si el montaje es Parche, y altura ajustada por el
    sistema de apertura. Corrediza: hojas juntas, con traslape y n = 3 si el sentido es Doble.
    """
    W, H = float(ancho), float(alto)
    if sistema == SISTEMA_CORREDIZA:
        n = 3 if sentido == "Doble" else 2
        res = calcular_corrediza(W, H, tipo_mueble="closet", n_hojas=n,
                                 prefer_sku=sku or None)
        w_hoja = float(res["ancho_hoja"])
        traslape = float(res["traslape_minimo"])
        return (n - 1) * (w_hoja - traslape) + w_hoja, float(res["alto_hoja"])
    w_f, h_f = W, H
    if str(montaje).strip().lower() == MONTAJE_PARCHE:
        w_f, h_f = calcular_fachada_base(W, H, montaje,
                                         holgura=HOLGURA_PERIMETRAL_DEFAULT,
                                         solape=SOLAPE_PARCHE_NOMINAL)
    h_eff, _descuento = ajuste_altura_apertura(apertura, h_f)
    return float(w_f), float(h_eff)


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


def despiece_puerta(ancho_cuerpo: float, alto_cuerpo: float, marco: float,
                    profundidad: float, posiciones: list[float], espesor_balda: float,
                    relleno: str, material_marco: str,
                    material_relleno: str) -> list[dict[str, Any]]:
    """Piezas de la lista de corte que teselan la puerta: su suma es W * H * D.

    Marco: 2 listones horizontales W x M y 2 verticales M x (H - 2M). Relleno: un tramo por
    hueco entre baldas. Baldas: (W - 2M) x e. Las posiciones deben venir validadas.
    """
    W, H, M, D = float(ancho_cuerpo), float(alto_cuerpo), float(marco), float(profundidad)
    e = float(espesor_balda)
    interior_w = W - 2.0 * M
    interior_h = H - 2.0 * M
    tipo = "vidrio" if relleno == RELLENO_VIDRIO else "panel"
    piezas: list[dict[str, Any]] = []
    if M > 0:
        piezas.append(_pieza("Marco_Horizontal", "marco", W, M, D, material_marco, 2))
        piezas.append(_pieza("Marco_Vertical", "marco", M, interior_h, D, material_marco, 2))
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
    "dimensiones_cuerpo",
    "posiciones_baldas",
    "validar_espesor_balda",
    "validar_marco",
    "volumen_marco",
]
