"""cad/colocacion_insertos.py — colocación de cajones y puertas dentro del vano del COCO (QA-D11).

Fachada de compatibilidad: la regla vive en core/posicion_insertos.py (sin FreeCAD ni Qt) y
estas funciones solo delegan en ella. Se conservan las firmas porque los tests las importan.

Funciones:
  posicion_insertos_en_coco(alto, ancho, espesor, nominal_x, nominal_z)
  posicion_cajon_en_coco(alto, ancho, espesor, nominal_x, nominal_z, delta)
"""

from __future__ import annotations

from freecad.vdo.core.posicion_insertos import posicion_cajon, posicion_puerta


def posicion_insertos_en_coco(alto: float, ancho: float, espesor: float,
                              nominal_x: float, nominal_z: float) -> tuple[float, float]:
    """Origen (x, z) de una puerta Embebida en coordenadas del COCO (core/posicion_insertos)."""
    x, _y, z = posicion_puerta(alto, ancho, espesor, nominal_x, nominal_z)
    return x, z


def posicion_cajon_en_coco(alto: float, ancho: float, espesor: float,
                           nominal_x: float, nominal_z: float,
                           delta: float) -> tuple[float, float]:
    """Origen (x, z) del primer cajón de una celda, centrado con delta/2 (core/posicion_insertos)."""
    x, _y, z = posicion_cajon(alto, ancho, espesor, nominal_x, nominal_z, delta)
    return x, z
