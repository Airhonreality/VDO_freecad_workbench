"""Soporte de los tests de identidad de vano por id de celda (COCO con dos columnas).

El COCO tiene dos columnas: x1 de ancho fijo y x2 libre. Así las dos celdas miden distinto y
una puerta en la celda derecha delata si acaba en la izquierda tras reordenar.

``preparar_coco_legado`` deja el documento como lo dejaba la versión anterior: VDO_Divisiones sin
ids de celda, contenido y enlace de la puerta con clave posicional. La puerta se construye con el
mismo camino del panel (``_construir_puerta``), no con atributos a mano.
"""

import json
import os
import shutil
import tempfile
import types

import FreeCAD as App

from freecad.vdo.cad.coco import make_coco
from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.core.layout_modelo import Track, cavidad_interior
from freecad.vdo.core.layout_resolucion import resolve_layout

ANCHO_COCO = 600.0
ALTO_COCO = 720.0
FONDO_COCO = 580.0
ESPESOR_COCO = 18
ANCHO_FIJO_IZQ = 200.0


def layout_dos_columnas():
    return Layout(columns=[Track("x1", ANCHO_FIJO_IZQ), Track("x2")], rows=[Track("y1")])


def texto_sin_ids_de_celda(layout):
    """VDO_Divisiones tal como lo guardaba la versión anterior: celdas sin campo 'id'."""
    datos = json.loads(layout.dumps())
    pendientes = list(datos["cells"].values())
    while pendientes:
        celda = pendientes.pop()
        celda.pop("id", None)
        pendientes.extend(celda.get("children", []))
    return json.dumps(datos)


def resueltas_por_label(layout):
    cavidad = cavidad_interior(ALTO_COCO, ANCHO_COCO, ESPESOR_COCO)
    resuelto = resolve_layout(layout, cavidad["ancho"], cavidad["alto"], ESPESOR_COCO)
    return {rc.label: rc for rc in resuelto.walk_cells()}


def panel_falso(editor=None):
    """Clase sustituta del panel unificado: presta solo la construcción de insertos."""
    from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel as P

    class _PanelFalso:
        _construir_insertos = P._construir_insertos
        _leer_contenido_tuplas = P._leer_contenido_tuplas
        _insertar_hijos_vanos = P._insertar_hijos_vanos
        _eliminar_huerfanos = P._eliminar_huerfanos
        _construir_puerta = P._construir_puerta
        _construir_cajones = P._construir_cajones
        _asignar_propiedades_cajon = P._asignar_propiedades_cajon

    panel = _PanelFalso()
    if editor is not None:
        panel.editor_divisiones = editor
    return panel


def editor_para(layout):
    return types.SimpleNamespace(layout=layout, _resolved_map=resueltas_por_label(layout))


def crear_coco(doc, nombre):
    coco = make_coco(doc, {"nombre": nombre, "ancho": ANCHO_COCO, "alto": ALTO_COCO,
                           "fondo_modulo": FONDO_COCO, "espesor": ESPESOR_COCO})
    if not hasattr(coco, "VDO_Contenido_JSON"):
        coco.addProperty("App::PropertyString", "VDO_Contenido_JSON", "VDO")
    coco.VDO_Contenido_JSON = "{}"
    return coco


def cfg_puerta(vano_id, nombre="Puerta_Vano"):
    return {"nombre": nombre, "tipo_sistema": "Batiente Vertical", "tipo_montaje": "Parche",
            "sentido_apertura": "Izquierda", "sistema_apertura": APERTURA_TIRADOR,
            "hardware_sku": "", "vdo_vano_id": vano_id, "espesor": ESPESOR_COCO,
            "anclaje": "inferior_izquierda_frente"}


def preparar_coco_legado(doc, coco, vano_puerta, clave_contenido="1,0"):
    """COCO con documento legado y una puerta en la celda derecha (1,0). Devuelve la puerta."""
    layout = layout_dos_columnas()
    coco.VDO_Divisiones = texto_sin_ids_de_celda(layout)
    cfg = cfg_puerta(vano_puerta)
    coco.VDO_Contenido_JSON = json.dumps({clave_contenido: {"tipo": "puerta", "config": cfg}})

    editor = editor_para(layout)
    rc = editor._resolved_map[layout.get_cell(1, 0).label]
    panel = panel_falso(editor)
    panel._construir_puerta(doc, coco, cfg, rc.nominal_x, rc.nominal_z, rc.w, rc.h, [])
    doc.recompute()
    return puerta_de(coco)


def puerta_de(coco):
    from freecad.vdo.cad.cascada_borrado import insertos_propios
    puertas = [h for h in insertos_propios(coco) if h.Name.startswith("Puerta_Vano")]
    return puertas[0]


def geometria(puerta):
    base = puerta.Placement.Base
    return (float(puerta.Ancho), float(puerta.Alto),
            round(base.x, 6), round(base.y, 6), round(base.z, 6))


def guardar_y_reabrir(doc, carpeta):
    """Guarda el documento en disco, lo cierra y lo vuelve a abrir (ruta real de carga)."""
    nombre = doc.Name
    ruta = os.path.join(carpeta, f"{nombre}.FCStd")
    doc.saveAs(ruta)
    App.closeDocument(nombre)
    return App.openDocument(ruta)


def carpeta_temporal():
    return tempfile.mkdtemp(prefix="vano_ids_")


def borrar_carpeta(carpeta):
    shutil.rmtree(carpeta, ignore_errors=True)
