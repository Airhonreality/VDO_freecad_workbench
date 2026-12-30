# =====================================================================
# solapes_solidos.py
# Criterio de solape entre sólidos de un COCO y sus insertos (puertas, cajones).
#
# Función pura: sin FreeCAD ni Qt. La medida del volumen de intersección la hace la capa cad
# (cad/solapes_coco.py); aquí solo se decide si ese volumen cuenta como solape.
#
# Por qué un umbral: la intersección booleana de dos sólidos que solo se tocan da volumen 0,
# y las intersecciones de unas décimas de mm³ son ruido numérico del núcleo de FreeCAD.
# Solo se marca un volumen por encima de UMBRAL_VOLUMEN_MM3.
# =====================================================================
from __future__ import annotations

from dataclasses import dataclass

UMBRAL_VOLUMEN_MM3 = 1.0


@dataclass(frozen=True)
class SolapeSolido:
    """Un inserto que solapa un sólido del COCO, con el volumen de la intersección en mm³."""
    inserto: str
    solido_coco: int
    volumen_mm3: float


def solape_significativo(volumen_mm3: float) -> bool:
    """True si la intersección supera el umbral. Volúmenes 0, de ruido o negativos no cuentan."""
    return volumen_mm3 > UMBRAL_VOLUMEN_MM3


__all__ = [
    "SolapeSolido",
    "UMBRAL_VOLUMEN_MM3",
    "solape_significativo",
]
