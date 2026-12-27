"""Regresión: un módulo recién creado debe recibir su ViewProvider VDO (defecto P1 QA GUI).

Causa: desde F5 (3bd6c61) nadie llamaba a adjuntar_vista al crear. Un Part::FeaturePython
sin proxy VDO no tiene modo de visualización (SoSwitch whichChild=-1) y no se dibuja.
Estos tests fijan el orden del flujo: crear -> adjuntar VP -> panel -> colocar/cancelar.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.core.view_base import _es_puerta
from freecad.vdo.creacion import crear_modulo_interactivo
from tests.soporte.requisitos import requiere_freecad


class _Simple:
    def __init__(self, **atributos):
        self.__dict__.update(atributos)


class EsPuertaTests(unittest.TestCase):
    def test_reconoce_puerta_por_sus_propiedades(self):
        self.assertTrue(_es_puerta(_Simple(TipoSistema="x", HardwareSKU="")))

    def test_no_confunde_otros_modulos(self):
        self.assertFalse(_es_puerta(_Simple(AnchoLibre=1, MarcaCorredera="x")))
        self.assertFalse(_es_puerta(_Simple(VDO_Divisiones="")))


@requiere_freecad
class AdjuntarViewProviderEnCreacionTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestAdjuntarVP")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _interfaz(self, orden):
        def adjuntar(obj):
            orden.append(("adjuntar", obj.Name))
            return None

        def abrir_panel(spec, obj, on_accept, on_cancel):
            orden.append(("panel", obj.Name))
            self.on_accept = on_accept
            self.on_cancel = on_cancel

        def colocar(obj, on_done, on_cancel):
            orden.append(("colocar", obj.Name))
            on_done()

        return {"abrir_panel": abrir_panel, "colocar": colocar, "adjuntar_vista": adjuntar}

    def test_adjunta_vp_antes_del_panel_y_una_vez(self):
        orden = []
        obj = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_VP"}, **self._interfaz(orden))
        self.on_accept()
        self.assertEqual(orden[0], ("adjuntar", obj.Name))
        self.assertEqual(orden[1], ("panel", obj.Name))
        self.assertEqual([e for e in orden if e[0] == "adjuntar"], [("adjuntar", obj.Name)])

    def test_adjunta_vp_tambien_cuando_se_cancela(self):
        orden = []
        obj = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_VPC"}, **self._interfaz(orden))
        nombre = obj.Name
        self.on_cancel()
        self.assertEqual(orden[0], ("adjuntar", nombre))
        self.assertIsNone(self.doc.getObject(nombre))

    def test_sin_adjuntar_vista_el_flujo_no_cambia(self):
        obj = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_SIN"})
        self.assertIsNotNone(obj)
        self.assertIsNotNone(self.doc.getObject(obj.Name))
