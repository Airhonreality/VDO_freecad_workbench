"""Cableado del aviso de solapes en la tarea del COCO: avisa, nunca bloquea.

Se prueba el método _confirmar del panel sin GUI: la tarea se instancia sin __init__ y se
sustituyen solo la transacción y el callback de aceptación. El recálculo y la geometría son reales.
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
from freecad.vdo.cad.puerta import make_puerta
from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui import coco_unified_task
from tests.soporte.requisitos import requiere_freecad


def _panel_sin_gui(coco):
    panel = coco_unified_task.CocoUnifiedTaskPanel.__new__(coco_unified_task.CocoUnifiedTaskPanel)
    panel.obj = coco
    panel._vdo_cerrar = mock.Mock()
    panel._vdo_call_accept = mock.Mock()
    return panel


def _coco_con_puerta_que_cruza_el_lateral(doc):
    coco = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_Aviso", "ancho": 1070.0,
                                               "alto": 780.0, "fondo_modulo": 580.0})
    lay = Layout()
    lay.add_column()
    coco.VDO_Divisiones = lay.dumps()
    doc.recompute()
    p = make_puerta(doc, {"nombre": "Batiente_Aviso", "tipo_sistema": "Batiente Vertical",
                          "ancho": 535.0, "alto": 744.0, "espesor": 18,
                          "sentido_apertura": "Izquierda", "tipo_montaje": "Embebida"})
    doc.recompute()
    aplicar_colocacion(p, App.Vector(0.0, 0.0, 0.0), preparar_colocacion(p))
    doc.recompute()
    bb = p.Shape.BoundBox
    aplicar_colocacion(p, App.Vector(-bb.XMin, -bb.YMin, 18.0 - bb.ZMin), preparar_colocacion(p))
    doc.recompute()
    return coco


@requiere_freecad
class AvisoSolapesCocoTests(unittest.TestCase):

    def setUp(self):
        self.doc = App.newDocument("TestAvisoSolapesCoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_confirmar_avisa_del_solape_y_acepta(self):
        coco = _coco_con_puerta_que_cruza_el_lateral(self.doc)
        panel = _panel_sin_gui(coco)
        with mock.patch.object(App.Console, "PrintWarning") as aviso:
            self.assertTrue(panel._confirmar())
        textos = [str(c.args[0]) for c in aviso.call_args_list]
        self.assertTrue(any("Batiente_Aviso" in t and "COCO_Aviso" in t and "mm³" in t
                            for t in textos), textos)
        panel._vdo_call_accept.assert_called_once()

    def test_fallo_del_chequeo_no_bloquea_la_edicion(self):
        coco = _coco_con_puerta_que_cruza_el_lateral(self.doc)
        panel = _panel_sin_gui(coco)
        with mock.patch.object(coco_unified_task, "detectar_solapes_coco",
                               side_effect=RuntimeError("geometria rota")), \
                mock.patch.object(App.Console, "PrintWarning") as aviso:
            self.assertTrue(panel._confirmar())
        textos = [str(c.args[0]) for c in aviso.call_args_list]
        self.assertTrue(any("geometria rota" in t for t in textos), textos)
        panel._vdo_call_accept.assert_called_once()


if __name__ == "__main__":
    unittest.main()
