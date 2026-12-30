"""core/posicion_insertos.py — regla única de posición de los insertos del COCO (puro).

No importa FreeCAD ni Qt. Es la única fuente de la posición de puertas, cajones y fachadas de
panel dentro del COCO. La UI (ui/coco_unified_task.py) usa esta regla; cad/colocacion_insertos.py
solo delega aquí. tools/construir_er01.py todavía no la usa: lo hará un paso posterior.

Marco local del COCO: origen en la esquina frontal-inferior-izquierda exterior. X+ derecha,
Y+ fondo, Z+ altura. Frente funcional = Y-. Las celdas del layout están en coordenadas de la
cavidad interior, cuyo origen es el espesor en cada cara (layout_modelo.cavidad_interior).

Reglas:
  puerta Embebida     origen = (x0 + nominal_x, pos_y, z0 + nominal_z). El montaje Parche
                      desplaza la hoja en Y -t dentro de la geometría (cad/puerta.py), no el origen.
  cajón               origen X = x0 + nominal_x + delta/2 (caja centrada en el vano),
                      Y = 0, Z = z0 + nominal_z + i * (h_frente + CALLE) en la torre.
  fachada de panel    origen = (x0 + nominal_x, -espesor, z0 + nominal_z). El frente queda
                      delante del COCO, de Y -espesor a 0 (decisión del encargo; la GUI no tenía
                      regla para panel).

Entradas opcionales del cajón (configuración): prof_libre, alto_frente y alto_caja. Si vienen
con valor positivo se usan; si no, la regla por defecto de la GUI: prof_libre = FondoModulo,
alto_frente = altura de frente de la torre, alto_caja = ALTO_CAJA_COCO (90 mm, independiente
del espesor del COCO: decisión del commit 7aceab9).
"""

from __future__ import annotations

from typing import Any

from freecad.vdo.core.cajon_calculo_bloques import delta_efectivo
from freecad.vdo.core.facade_contract import CALLE_ENTRE_FRENTES_DEFAULT
from freecad.vdo.core.layout_modelo import cavidad_interior
from freecad.vdo.datos.valores import ALTO_CAJA_COCO, DELTA_TELESCOPICA

CALLE_ENTRE_FRENTES = CALLE_ENTRE_FRENTES_DEFAULT  # mm entre frentes adyacentes de una torre
DELTA_TELESCOPICA_MM = DELTA_TELESCOPICA           # reducción de ancho de la telescópica (mm)
FONDO_MODULO_DEFAULT = 580.0                       # ProfLibre por defecto si el COCO no lo tiene


def origen_cavidad(alto: float, ancho: float, espesor: float) -> tuple[float, float]:
    """Origen (x0, z0) de la cavidad interior del COCO: el espesor en cada cara."""
    cavidad = cavidad_interior(alto, ancho, espesor)
    return cavidad["x0"], cavidad["z0"]


def delta_cajon(marca_id: Any, tipo_corredera: str) -> float:
    """Reducción de ancho entre el ancho libre y la caja, según marca y tipo de corredera."""
    return delta_efectivo(marca_id, tipo_corredera)


def posicion_puerta(alto: float, ancho: float, espesor: float,
                    nominal_x: float, nominal_z: float,
                    pos_y: float = 0.0) -> tuple[float, float, float]:
    """Origen (x, y, z) de una puerta Embebida en coordenadas del COCO."""
    x0, z0 = origen_cavidad(alto, ancho, espesor)
    return x0 + float(nominal_x), float(pos_y), z0 + float(nominal_z)


def posicion_fachada_panel(alto: float, ancho: float, espesor: float,
                           nominal_x: float, nominal_z: float) -> tuple[float, float, float]:
    """Origen (x, y, z) de una fachada de panel: la caja va de Y -espesor a 0, delante del COCO."""
    x0, z0 = origen_cavidad(alto, ancho, espesor)
    return x0 + float(nominal_x), -float(espesor), z0 + float(nominal_z)


def alto_frente_torre(alto_hueco: float, cantidad: int) -> float:
    """Altura de cada frente de una torre de `cantidad` cajones en un hueco de `alto_hueco`."""
    n = max(int(cantidad), 1)
    alto = (float(alto_hueco) - (n - 1) * CALLE_ENTRE_FRENTES) / n
    if alto <= 0:
        alto = max(10.0, float(alto_hueco) / n)
    return alto


def medidas_cajon(alto_hueco: float, cantidad: int, espesor: float, fondo_modulo: float,
                  cfg: dict[str, Any] | None = None) -> dict[str, float]:
    """ProfLibre, AltoFrente y AltoCaja del cajón: los de la configuración si son positivos,
    si no, la regla por defecto de la GUI."""
    cfg = cfg or {}

    def _explicito(clave: str, defecto: float) -> float:
        valor = cfg.get(clave)
        try:
            numero = float(valor) if valor is not None else 0.0
        except (TypeError, ValueError):
            numero = 0.0
        return numero if numero > 0 else float(defecto)

    return {
        "prof_libre": _explicito("prof_libre", fondo_modulo),
        "alto_frente": _explicito("alto_frente", alto_frente_torre(alto_hueco, cantidad)),
        "alto_caja": _explicito("alto_caja", ALTO_CAJA_COCO),
    }


def posicion_cajon(alto: float, ancho: float, espesor: float,
                   nominal_x: float, nominal_z: float,
                   delta: float) -> tuple[float, float, float]:
    """Origen (x, y, z) del primer cajón (o único) de una celda, centrado en el vano."""
    x0, z0 = origen_cavidad(alto, ancho, espesor)
    return x0 + float(nominal_x) + float(delta) / 2.0, 0.0, z0 + float(nominal_z)


def posiciones_cajones(alto: float, ancho: float, espesor: float,
                       nominal_x: float, nominal_z: float, delta: float,
                       alto_frente: float, cantidad: int) -> list[tuple[float, float, float]]:
    """Origen (x, y, z) de cada cajón de la torre; el i-ésimo queda i * (frente + CALLE) encima."""
    x, y, z = posicion_cajon(alto, ancho, espesor, nominal_x, nominal_z, delta)
    paso = float(alto_frente) + CALLE_ENTRE_FRENTES
    return [(x, y, z + i * paso) for i in range(max(int(cantidad), 1))]
