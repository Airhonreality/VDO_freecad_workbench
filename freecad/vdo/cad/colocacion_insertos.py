"""cad/colocacion_insertos.py — colocación de cajones y puertas dentro del vano del COCO (QA-D11).

Funciones puras: no importan FreeCAD. La UI del COCO (ui/coco_unified_task.py) solo las llama
para situar cada hijo; la regla vive aquí (decisión 9 del plan de corrección).

Las celdas del layout están en coordenadas de la cavidad interior. El origen de la cavidad
es el espesor (cavidad_interior en core/layout_modelo), igual que en la geometría del COCO.

Funciones:
  posicion_insertos_en_coco(alto, ancho, espesor, nominal_x, nominal_z)
  posicion_cajon_en_coco(alto, ancho, espesor, nominal_x, nominal_z, delta)
"""

from __future__ import annotations

from freecad.vdo.core.layout_modelo import cavidad_interior


def posicion_insertos_en_coco(alto: float, ancho: float, espesor: float,
                              nominal_x: float, nominal_z: float) -> tuple[float, float]:
    """Origen (x, z) de un inserto en coordenadas del COCO.

    Suma el origen de la cavidad interior a la posición nominal de la celda. Sin esa suma
    el inserto invade el lateral y la base del mueble. Se usa para la puerta: su hoja se
    centra sobre el hueco en la propia geometría (cad/puerta.py, _fachada_parche).
    """
    cavidad = cavidad_interior(alto, ancho, espesor)
    return cavidad["x0"] + float(nominal_x), cavidad["z0"] + float(nominal_z)


def posicion_cajon_en_coco(alto: float, ancho: float, espesor: float,
                           nominal_x: float, nominal_z: float,
                           delta: float) -> tuple[float, float]:
    """Origen (x, z) de la caja de un cajón en coordenadas del COCO.

    La caja mide ancho_libre - delta. Se desplaza delta/2 para dejar la misma holgura a
    cada lado del vano, de modo que queda centrada.
    """
    x, z = posicion_insertos_en_coco(alto, ancho, espesor, nominal_x, nominal_z)
    return x + float(delta) / 2.0, z
