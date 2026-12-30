"""Puertas Parche vecinas: la sobresalida de la fachada no invade la celda contigua.

Una fachada Parche sobresale 15 mm por lado del vano (solape 16, holgura 2). Si la celda contigua
de la misma fila tiene otra puerta Parche, la sobresalida de ese lado se recorta: cada fachada
llega como mucho a la mitad del hueco entre celdas (la mitad de la división), así las dos se
encuentran en el centro y no se solapan. Sin vecino Parche no cambia nada.

Caso 1: dos Parche contiguas, división de 18 mm: sin solape y cada fachada llega a 9 mm del vano.
Caso 2: una Parche sola: geometría igual a la anterior (fachada 430 para vano 400).
Caso 3: dos Parche sin división (hueco 0): no se solapan.
Caso 4: Parche junto a una Embebida: la Parche no recorta su lado.
"""

import json
import unittest
from types import SimpleNamespace

import FreeCAD as App

from freecad.vdo.cad.propiedades import anadir_propiedad_texto
from freecad.vdo.cad.puerta import make_puerta
from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.core.layout_modelo import cavidad_interior
from freecad.vdo.core.layout_resolucion import resolve_layout
from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui import coco_unified_task
from tests.soporte.requisitos import requiere_freecad

EPS = 0.01          # mm
TOL_VOL = 1.0       # mm³: por debajo de esto no hay solape
ESPESOR_COCO = 18.0  # Espesor del COCO (y de la división por defecto)
SOBRE_LADO = 15.0   # (solape 16 - holgura/2 de 2) mm por lado de una fachada Parche


def _cfg_puerta(nombre, montaje="Parche"):
    return {"tipo": "puerta", "config": {
        "nombre": nombre, "tipo_sistema": "Batiente Vertical", "tipo_montaje": montaje,
        "sentido_apertura": "Izquierda", "sistema_apertura": APERTURA_TIRADOR,
        "hardware_sku": "", "espesor": 18}}


def _coco_dos_celdas(doc):
    """COCO 1070 x 780 con dos columnas (celdas x1 y x2) en una sola fila."""
    coco = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_Vecinas", "ancho": 1070.0,
                                               "alto": 780.0, "fondo_modulo": 580.0})
    lay = Layout()
    lay.add_column()
    coco.VDO_Divisiones = lay.dumps()
    if not hasattr(coco, "VDO_Contenido_JSON"):
        anadir_propiedad_texto(coco, "VDO_Contenido_JSON", "Contenido", "Contenido de vanos")
    doc.recompute()
    return coco, lay


def _panel_sin_gui(coco, espesor_division):
    """Panel del COCO sin GUI: el mapa de celdas resueltas se calcula con la división dada."""
    layout = Layout.loads(coco.VDO_Divisiones)
    cav = cavidad_interior(coco.Alto, coco.Ancho, coco.Espesor)
    resuelto = resolve_layout(layout, cav["ancho"], cav["alto"], espesor_division)
    panel = coco_unified_task.CocoUnifiedTaskPanel.__new__(coco_unified_task.CocoUnifiedTaskPanel)
    panel.obj = coco
    panel.editor_divisiones = SimpleNamespace(
        _resolved_map={c.label: c for c in resuelto.walk_cells()}, layout=layout)
    return panel


def construir_puertas_en_coco(doc, montajes_por_columna, espesor_division=ESPESOR_COCO):
    """Crea las puertas del COCO según montajes_por_columna (None = celda vacía).

    Devuelve (coco, {columna: puerta}). Pasa por el mismo camino que el botón Aceptar.
    """
    coco, lay = _coco_dos_celdas(doc)
    contenido = {}
    for col, montaje in enumerate(montajes_por_columna):
        if montaje is None:
            continue
        cfg = _cfg_puerta(f"Puerta_c{col + 1}", montaje)
        contenido[lay.get_cell(col, 0).id] = cfg
    coco.VDO_Contenido_JSON = json.dumps(contenido)
    doc.recompute()
    panel = _panel_sin_gui(coco, espesor_division)
    panel._construir_insertos(coco)
    doc.recompute()
    puertas = {}
    for col, montaje in enumerate(montajes_por_columna):
        if montaje is not None:
            puertas[col] = doc.getObject(f"Puerta_c{col + 1}")
    return coco, puertas


def _volumen_solape(a, b):
    return float(a.Shape.common(b.Shape).Volume)


@requiere_freecad
class PuertasParcheVecinasTests(unittest.TestCase):

    def setUp(self):
        self.doc = App.newDocument("DocPuertasVecinas")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_caso1_dos_parche_contiguas_no_se_solapan_y_llegan_al_centro(self):
        _coco, p = construir_puertas_en_coco(self.doc, ["Parche", "Parche"], ESPESOR_COCO)
        izq, der = p[0], p[1]
        hueco = der.LocalPlacement.Base.x - (izq.LocalPlacement.Base.x + float(izq.Ancho))
        self.assertAlmostEqual(hueco, ESPESOR_COCO, delta=EPS)
        self.assertLess(_volumen_solape(izq, der), TOL_VOL)
        # Cada fachada llega a la mitad de la división (9 mm), no más allá.
        vano_izq_der = izq.LocalPlacement.Base.x + float(izq.Ancho)
        self.assertAlmostEqual(izq.Shape.BoundBox.XMax, vano_izq_der + hueco / 2.0, delta=EPS)
        self.assertAlmostEqual(der.Shape.BoundBox.XMin, der.LocalPlacement.Base.x - hueco / 2.0,
                               delta=EPS)

    def test_caso2_parche_sola_no_cambia_su_geometria(self):
        # Vano 400 x 700: fachada 430 x 730, sobresale 15 mm por lado (sin vecino, sin recorte).
        puerta = make_puerta(self.doc, {"nombre": "Parche_Sola", "tipo_sistema": "Batiente Vertical",
                                        "tipo_montaje": "Parche", "sentido_apertura": "Izquierda",
                                        "sistema_apertura": APERTURA_TIRADOR, "hardware_sku": "",
                                        "ancho": 400.0, "alto": 700.0, "espesor": 18})
        self.doc.recompute()
        self.assertAlmostEqual(puerta.Shape.BoundBox.XLength, 400.0 + 2 * SOBRE_LADO, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.ZLength, 700.0 + 2 * SOBRE_LADO, delta=EPS)
        self.assertAlmostEqual(float(puerta.RecorteIzq), 0.0, delta=EPS)
        self.assertAlmostEqual(float(puerta.RecorteDer), 0.0, delta=EPS)

    def test_caso2b_parche_sola_en_coco_con_celda_vacia_no_recorta(self):
        _coco, p = construir_puertas_en_coco(self.doc, ["Parche", None], ESPESOR_COCO)
        puerta = p[0]
        self.assertAlmostEqual(float(puerta.RecorteIzq), 0.0, delta=EPS)
        self.assertAlmostEqual(float(puerta.RecorteDer), 0.0, delta=EPS)
        self.assertAlmostEqual(puerta.Shape.BoundBox.XLength, float(puerta.Ancho) + 2 * SOBRE_LADO,
                               delta=EPS)

    def test_caso3_dos_parche_sin_division_no_se_solapan(self):
        _coco, p = construir_puertas_en_coco(self.doc, ["Parche", "Parche"], 0.0)
        izq, der = p[0], p[1]
        hueco = der.LocalPlacement.Base.x - (izq.LocalPlacement.Base.x + float(izq.Ancho))
        self.assertAlmostEqual(hueco, 0.0, delta=EPS)
        self.assertLess(_volumen_solape(izq, der), TOL_VOL)
        # Hueco 0: las fachadas se tocan en la línea común de los dos vanos.
        self.assertAlmostEqual(izq.Shape.BoundBox.XMax, der.Shape.BoundBox.XMin, delta=EPS)

    def test_caso4_parche_junto_a_embebida_no_recorta_su_lado(self):
        _coco, p = construir_puertas_en_coco(self.doc, ["Parche", "Embebida"], ESPESOR_COCO)
        self.assertAlmostEqual(float(p[0].RecorteDer), 0.0, delta=EPS)
        self.assertAlmostEqual(float(p[0].RecorteIzq), 0.0, delta=EPS)


if __name__ == "__main__":
    unittest.main()
