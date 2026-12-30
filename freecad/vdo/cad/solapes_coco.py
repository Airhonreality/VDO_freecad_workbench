# =====================================================================
# solapes_coco.py
# Capa cad: solape a nivel de sólido entre los insertos de un COCO y los sólidos del propio COCO.
#
# Por qué no basta con cajas: una puerta embebida que cruza un lateral o la base del COCO tiene
# su caja dentro de la del COCO, pero el lateral y la base son sólidos internos. Solo la
# intersección de sólidos los ve.
#
# Marco: Shape de un objeto colocado ya está en mundo (su Shape sigue a su Placement), así que
# el inserto y el COCO se comparan directamente, sin transformar nada.
#
# Criterio: para cada par (inserto, sólido del COCO) se suman los volúmenes de intersección de
# los sólidos del inserto con ese sólido, y se devuelve el par solo si la suma supera
# UMBRAL_VOLUMEN_MM3 (core/solapes_solidos). Solo avisa: el llamador no bloquea nada.
#
# Errores: si la intersección de un par falla (geometría inválida), se registra un aviso con
# PrintWarning y el par se omite. No se traga el error en silencio.
# =====================================================================
from __future__ import annotations

from typing import Any, Optional

import FreeCAD as App

from freecad.vdo.cad.cascada_borrado import insertos_propios
from freecad.vdo.core.solapes_solidos import SolapeSolido, solape_significativo


def _cajas_se_intersecan(a: Any, b: Any) -> bool:
    """Prefiltro con BoundBox: si las cajas no se solapan, los sólidos no pueden intersecar."""
    return not (a.XMax <= b.XMin or b.XMax <= a.XMin
                or a.YMax <= b.YMin or b.YMax <= a.YMin
                or a.ZMax <= b.ZMin or b.ZMax <= a.ZMin)


def _volumen_interseccion(solido_a: Any, solido_b: Any) -> Optional[float]:
    """Volumen común de dos sólidos en mm³; None si la intersección no se puede calcular."""
    try:
        return float(solido_a.common(solido_b).Volume)
    except Exception as exc:  # geometría inválida: se avisa y se sigue con el resto
        App.Console.PrintWarning(f"[VDO] Solape de COCO: intersección no calculable: {exc}\n")
        return None


def detectar_solapes_coco(coco_obj: Any) -> list[SolapeSolido]:  # Any: objetos de FreeCAD
    """Insertos de ``coco_obj`` que solapan con volumen significativo algún sólido del COCO.

    Devuelve una lista vacía si el COCO no tiene geometría o si ningún inserto solapa.
    """
    if coco_obj.Shape.isNull():
        return []
    solidos_coco = list(coco_obj.Shape.Solids)
    hallados: list[SolapeSolido] = []
    for inserto in insertos_propios(coco_obj):
        if inserto.Shape.isNull():
            continue
        volumen_por_solido: dict[int, float] = {}
        for solido_inserto in inserto.Shape.Solids:
            caja_inserto = solido_inserto.BoundBox
            for indice, solido_coco in enumerate(solidos_coco):
                if not _cajas_se_intersecan(caja_inserto, solido_coco.BoundBox):
                    continue
                volumen = _volumen_interseccion(solido_inserto, solido_coco)
                if volumen is not None:
                    volumen_por_solido[indice] = volumen_por_solido.get(indice, 0.0) + volumen
        for indice in sorted(volumen_por_solido):
            volumen = volumen_por_solido[indice]
            if solape_significativo(volumen):
                hallados.append(SolapeSolido(inserto=inserto.Name, solido_coco=indice,
                                             volumen_mm3=volumen))
    return hallados


__all__ = ["detectar_solapes_coco"]
