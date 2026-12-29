"""Ronda 27 (D-32): el formulario y la cabecera del inspector exponen la orientación del panel.

El desplegable muestra "Horizontal" y "Vertical" con sus valores (horizontal / vertical). Al
aceptar, el panel guarda el valor elegido y su sólido se recalcula. La cabecera muestra la
orientación; en vertical, la medida Largo se rotula "Alto" (es la altura). Los rótulos de los
paneles horizontales no cambian.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.cad.panel import crear_pieza
from freecad.vdo.qt_compat import QtWidgets  # noqa: F401  (carga Qt antes del formulario)
from freecad.vdo.ui.panel_task import PanelTaskPanel
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


def _panel(doc, nombre, orientacion, largo, ancho, espesor):
    return crear_pieza(doc, {
        "nombre": nombre,
        "orientacion": orientacion,
        "largo": largo,
        "ancho": ancho,
        "espesor": espesor,
        "usar_params": False,
    })


@requiere_freecad
@requiere_qt
class FormularioOrientacionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestOrientacionFormulario")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_el_desplegable_ofrece_horizontal_y_vertical_con_sus_valores(self):
        obj = _panel(self.doc, "Orient_Combo", "horizontal", 800.0, 580.0, 18.0)
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        combo = panel.combo_orientacion
        self.assertEqual(combo.count(), 2)
        self.assertEqual(combo.itemText(0), "Horizontal")
        self.assertEqual(combo.itemData(0), "horizontal")
        self.assertEqual(combo.itemText(1), "Vertical")
        self.assertEqual(combo.itemData(1), "vertical")

    def test_al_abrir_el_formulario_muestra_la_orientacion_del_panel(self):
        obj = _panel(self.doc, "Orient_Abrir", "vertical", 2250.0, 565.0, 18.0)
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        self.assertEqual(panel.combo_orientacion.currentData(), "vertical")

    def test_aceptar_con_vertical_guarda_la_orientacion_y_gira_el_panel(self):
        obj = _panel(self.doc, "Orient_Aceptar", "horizontal", 2250.0, 565.0, 18.0)
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        panel.combo_orientacion.setCurrentIndex(panel.combo_orientacion.findData("vertical"))

        self.assertTrue(panel.accept())
        self.doc.recompute()

        self.assertEqual(obj.VDO_Orientacion, "vertical")
        bb = obj.Shape.BoundBox
        self.assertAlmostEqual(bb.XLength, 565.0, places=6)
        self.assertAlmostEqual(bb.YLength, 18.0, places=6)
        self.assertAlmostEqual(bb.ZLength, 2250.0, places=6)


@requiere_freecad
@requiere_qt
class CabeceraOrientacionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestOrientacionCabecera")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_cabecera_vertical_rotula_alto_y_muestra_la_orientacion(self):
        from freecad.vdo.ui.inspector_pagina_pieza import PaginaPieza
        obj = _panel(self.doc, "Cab_Vertical", "vertical", 2250.0, 565.0, 18.0)
        pagina = PaginaPieza()
        pagina.cargar_panel(obj)
        self.assertEqual(pagina.clave_largo.text(), "Alto (mm):")
        self.assertEqual(pagina.lbl_largo.text(), "2250.0")
        self.assertEqual(pagina.lbl_ancho.text(), "565.0")
        self.assertEqual(pagina.lbl_espesor.text(), "18.0")
        self.assertEqual(pagina.lbl_orientacion.text(), "Vertical")

    def test_cabecera_horizontal_sigue_rotulando_largo(self):
        from freecad.vdo.ui.inspector_pagina_pieza import PaginaPieza
        obj = _panel(self.doc, "Cab_Horizontal", "horizontal", 800.0, 580.0, 18.0)
        pagina = PaginaPieza()
        pagina.cargar_panel(obj)
        self.assertEqual(pagina.clave_largo.text(), "Largo (mm):")
        self.assertEqual(pagina.lbl_orientacion.text(), "Horizontal")


if __name__ == "__main__":
    unittest.main()
