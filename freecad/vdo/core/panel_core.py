# =====================================================================
# panel_core.py
# Cálculo puro de paneles: validación de la orientación, mapeo de
# expresiones de Params y reglas del fresado de surcos (D-22). Sin FreeCAD.
# La escritura vive en cad/panel.py.
# =====================================================================

import math
from typing import Any

from freecad.vdo.core import defaults as VDO_D
from freecad.vdo.core.errores import ParametroInvalido

# Número de surcos del fresado: entero >= 0. Es el rango de la propiedad y del campo del formulario
# (el límite es el de QSpinBox). Única fuente de ese rango.
RANGO_NUMERO_SURCOS: tuple[int, int] = (0, 2**31 - 1)


def _validar_orientacion(configuracion: dict[str, Any]) -> str:
    """Valida de forma estricta la clave 'orientacion'."""
    if "orientacion" not in configuracion:
        raise ValueError(
            "Configuración inválida: falta la clave obligatoria 'orientacion'. "
            "Ningún panel puede crearse sin definir su orientación "
            f"({', '.join(VDO_D.ORIENTACIONES_VALIDAS)}).")

    orientacion: str = configuracion["orientacion"]
    if orientacion not in VDO_D.ORIENTACIONES_VALIDAS:
        raise ValueError(
            f"Orientación inválida: '{orientacion}'. "
            f"Debe ser una de: {', '.join(VDO_D.ORIENTACIONES_VALIDAS)}.")
    return orientacion


def expresiones_orientacion(orientacion: str) -> tuple[str, str, str]:
    """Devuelve (largo, ancho, espesor) como nombres de Params según la orientación.

    `Largo`/`Ancho` son siempre las caras del tablero y `Espesor` su grosor
    (semántica de despiece), NO los ejes locales de la caja.
      - horizontal: Largo=ancho, Ancho=fondo, Espesor=espesor
      - vertical:   Largo=alto,  Ancho=fondo, Espesor=espesor
    """
    VDO_D.obtener_mapeo_orientacion(orientacion)  # valida el vocabulario
    if orientacion == "vertical":
        return "alto", "fondo", "espesor"
    return "ancho", "fondo", "espesor"


def _numero_de_surcos(valor: Any) -> int:
    """Entero >= 0. Acepta un float con valor entero (lo que devuelve un spin o una propiedad)."""
    es_numero = isinstance(valor, (int, float)) and not isinstance(valor, bool)
    if not es_numero or not math.isfinite(valor) or valor < 0 or int(valor) != valor:
        raise ParametroInvalido(
            f"Número de surcos: hay que escribir un entero mayor o igual que 0 (no {valor!r}).",
            {"campo": "surcos"})
    return int(valor)


def _medida_de_surco(valor: Any, etiqueta: str, campo: str) -> float:
    """Número finito mayor que 0, en mm."""
    es_numero = isinstance(valor, (int, float)) and not isinstance(valor, bool)
    if not es_numero or not math.isfinite(valor):
        raise ParametroInvalido(f"{etiqueta}: hay que escribir un número, no {valor!r}.",
                                {"campo": campo})
    if valor <= 0:
        raise ParametroInvalido(f"{etiqueta} debe ser mayor que 0 mm (has escrito {valor:g}).",
                                {"campo": campo})
    return float(valor)


def validar_fresado(surcos: Any, ancho_surco: Any, profundidad: Any,
                    ancho: float, espesor: float) -> tuple[int, float, float]:
    """Valida el fresado de surcos de un panel y devuelve (N, w, d).

    Reglas: N entero >= 0; w > 0 y d > 0. Si N > 0, además d < espesor (no atraviesa el tablero) y
    w < ancho / (N + 1): con los surcos repartidos en N + 1 tramos iguales, ninguno toca a otro ni
    al borde. ``ancho`` y ``espesor`` son las medidas que resuelve el motor, no el texto del campo.
    """
    n = _numero_de_surcos(surcos)
    w = _medida_de_surco(ancho_surco, "Ancho del surco", "surco_ancho")
    d = _medida_de_surco(profundidad, "Profundidad del surco", "surco_profundidad")
    if n > 0:
        if d >= espesor:
            raise ParametroInvalido(
                f"La profundidad del surco ({d:g} mm) debe ser menor que el espesor del panel "
                f"({espesor:g} mm).", {"campo": "surco_profundidad"})
        paso = ancho / (n + 1)
        if w >= paso:
            raise ParametroInvalido(
                f"Con {n} surcos en {ancho:g} mm, el ancho del surco debe ser menor que "
                f"{paso:g} mm.", {"campo": "surco_ancho"})
    return n, w, d


def centros_surcos(ancho: float, surcos: int) -> list[float]:
    """Posición a lo ancho del panel del centro de cada surco: N + 1 tramos iguales."""
    paso = ancho / (surcos + 1)
    return [paso * k for k in range(1, surcos + 1)]
