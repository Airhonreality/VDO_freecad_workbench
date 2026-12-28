"""core/validacion_dimensiones.py — validación única de dimensiones (D-05).

Función pura: sin FreeCAD ni Qt, testeable directamente. Es el único punto
donde se decide si un valor de usuario puede escribirse en un COCO (alto,
ancho, fondo, espesor). Lo usan:

- cad/coco.py: al crear el objeto y en la guarda de cambio de propiedades.
- ui/inspector_acciones.py y ui/coco_unified_escritura.py: antes de escribir
  en el documento, para avisar al usuario sin tumbar FreeCAD.

Las reglas espejan los makeBox de cad/coco_carcasa.cajas_carcasa. Un valor que
las incumple dejaría el objeto en estado Invalid con
"length of box too small" (medido en la sonda headless de D-05).
"""

from __future__ import annotations

import math
from typing import Any

from freecad.vdo.core import defaults as VDO_D
from freecad.vdo.core.errores import ParametroInvalido

DIMENSIONES_COCO: tuple[str, ...] = ("alto", "ancho", "fondo", "espesor")
ETIQUETAS: dict[str, str] = {
    "alto": "Alto",
    "ancho": "Ancho",
    "fondo": "Fondo",
    "espesor": "Espesor",
}


def validar_numero_positivo(clave: str, valor: Any) -> float:
    """Devuelve ``valor`` como float si es un número finito mayor que 0.

    Rechaza texto, booleanos, None, NaN, infinitos, cero y negativos con un
    ParametroInvalido cuyo ``mensaje`` puede mostrarse tal cual al usuario.
    """
    etiqueta = ETIQUETAS.get(clave, clave)
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ParametroInvalido(
            f"{etiqueta}: hay que escribir un número, no {valor!r}.",
            {"campo": clave})
    numero = float(valor)
    if not math.isfinite(numero):
        raise ParametroInvalido(
            f"{etiqueta}: el valor no es un número válido.",
            {"campo": clave})
    if numero <= 0:
        raise ParametroInvalido(
            f"{etiqueta} debe ser mayor que 0 mm (has escrito {numero:g}).",
            {"campo": clave})
    return numero


def validar_dimensiones_coco(
    *,
    alto: Any,
    ancho: Any,
    fondo: Any,
    espesor: Any,
    tapa: str | None = None,
    base: str | None = None,
) -> dict[str, float | int]:
    """Valida las medidas de un COCO y devuelve las que hay que almacenar.

    ``espesor`` se devuelve como entero porque la propiedad Espesor de FreeCAD
    es PropertyInteger. ``tapa`` y ``base`` ("externo" o "interno") cambian
    las reglas; por defecto son las del proyecto (defaults.py).

    Lanza ParametroInvalido con un mensaje en español si algo no cabe.
    """
    tapa = VDO_D.TAPA_POSICION if tapa is None else tapa
    base = VDO_D.BASE_POSICION if base is None else base

    a = validar_numero_positivo("alto", alto)
    w = validar_numero_positivo("ancho", ancho)
    f = validar_numero_positivo("fondo", fondo)
    e_leido = validar_numero_positivo("espesor", espesor)
    e = round(e_leido)
    if e < 1:
        raise ParametroInvalido(
            f"Espesor debe ser de al menos 1 mm (has escrito {e_leido:g}).",
            {"campo": "espesor"})

    # Alto: el lateral mide alto menos el espesor de cada tapa que sea externa.
    alto_minimo = (e if tapa == "externo" else 0) + (e if base == "externo" else 0)
    if a <= alto_minimo:
        raise ParametroInvalido(
            f"Alto debe ser mayor que {alto_minimo} mm para el espesor de "
            f"{e} mm (has escrito {a:g}).",
            {"campo": "alto"})

    # Ancho: base y tapa interiores restan dos espesores; las externas no.
    ancho_minimo = 0 if (tapa == "externo" and base == "externo") else 2 * e
    if w <= ancho_minimo:
        raise ParametroInvalido(
            f"Ancho debe ser mayor que {ancho_minimo} mm para el espesor de "
            f"{e} mm (has escrito {w:g}).",
            {"campo": "ancho"})

    return {"alto": a, "ancho": w, "fondo": f, "espesor": e}


__all__ = [
    "DIMENSIONES_COCO",
    "ETIQUETAS",
    "validar_dimensiones_coco",
    "validar_numero_positivo",
]
