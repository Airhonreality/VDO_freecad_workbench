"""Prueba GUI: colocar por clic sin movimiento previo deja el módulo visible.

Defecto QA GUI: en el fallback Coin3D, _event_click colocaba el módulo sin llamar a
_mostrar(); con un clic sin movimiento previo quedaba con Visibility=False.
Requiere FreeCAD con GUI.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui.interfaz import adjuntar_vista
from freecad.vdo.ui.placement import ColocadorModulo
from tests.soporte.requisitos import requiere_gui


@requiere_gui(motivo="necesita ViewProvider y vista 3D")
class ColocacionFallbackVisibleTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestColocacionFallback")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_colocacion_por_fallback_sin_movimiento_muestra_el_modulo(self):
        obj = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_CLIC"}, adjuntar_vista=adjuntar_vista)
        obj.ViewObject.Visibility = False
        colocado = []
        colocador = ColocadorModulo(obj, on_done=lambda: colocado.append(True))
        colocador._finalizar()
        self.assertEqual(colocado, [True])
        self.assertTrue(obj.ViewObject.Visibility,
                        "tras colocar, el módulo debe quedar visible")
