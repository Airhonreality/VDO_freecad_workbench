"""Ronda 27 (D-32): la orientación del panel decide qué eje del mundo recibe cada medida.

Horizontal (por defecto, sin cambio): tablero en XY; X = Largo, Y = Ancho, Z = Espesor.
Vertical: tablero en XZ; X = Ancho, Y = Espesor, Z = Largo (la altura).

Las medidas de cada caso están escritas en la prueba. Se usan dos alturas distintas (2250 y 1590)
para que ningún valor quede fijado en el código. La pose (LocalPlacement) no cambia con la
orientación.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.cad.panel import crear_pieza
from tests.soporte.requisitos import requiere_freecad


def _panel(doc, nombre, orientacion, largo, ancho, espesor):
    return crear_pieza(doc, {
        "nombre": nombre,
        "orientacion": orientacion,
        "largo": largo,
        "ancho": ancho,
        "espesor": espesor,
        "usar_params": False,
    })


def _caja(panel):
    bb = panel.Shape.BoundBox
    return (bb.XLength, bb.YLength, bb.ZLength)


@requiere_freecad
class OrientacionCajaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestPanelOrientacion")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_horizontal_800_por_580_por_18_no_cambia(self):
        panel = _panel(self.doc, "H_800", "horizontal", 800.0, 580.0, 18.0)
        xl, yl, zl = _caja(panel)
        self.assertAlmostEqual(xl, 800.0, places=6)
        self.assertAlmostEqual(yl, 580.0, places=6)
        self.assertAlmostEqual(zl, 18.0, places=6)
        self.assertAlmostEqual(panel.Shape.Volume, 800.0 * 580.0 * 18.0, delta=1e-3)

    def test_vertical_565_ancho_2250_alto_18_espesor_queda_de_frente(self):
        # Largo 2250 (altura), Ancho 565, Espesor 18. En XZ: X 565, Y 18, Z 2250.
        panel = _panel(self.doc, "V_2250", "vertical", 2250.0, 565.0, 18.0)
        xl, yl, zl = _caja(panel)
        self.assertAlmostEqual(xl, 565.0, places=6)
        self.assertAlmostEqual(yl, 18.0, places=6)
        self.assertAlmostEqual(zl, 2250.0, places=6)
        self.assertAlmostEqual(panel.Shape.Volume, 565.0 * 2250.0 * 18.0, delta=1e-3)

    def test_vertical_1035_ancho_1590_alto_18_espesor_queda_de_frente(self):
        # Otra altura (1590) y otro ancho: la regla no depende de la referencia.
        panel = _panel(self.doc, "V_1590", "vertical", 1590.0, 1035.0, 18.0)
        xl, yl, zl = _caja(panel)
        self.assertAlmostEqual(xl, 1035.0, places=6)
        self.assertAlmostEqual(yl, 18.0, places=6)
        self.assertAlmostEqual(zl, 1590.0, places=6)

    def test_la_orientacion_no_mueve_la_pose(self):
        panel = _panel(self.doc, "V_pose", "vertical", 2250.0, 565.0, 18.0)
        self.assertAlmostEqual(panel.LocalPlacement.Base.x, 0.0, places=6)
        self.assertAlmostEqual(panel.LocalPlacement.Base.y, 0.0, places=6)
        self.assertAlmostEqual(panel.LocalPlacement.Base.z, 0.0, places=6)

    def test_cambiar_la_orientacion_de_un_panel_existente_recalcula_el_solido(self):
        panel = _panel(self.doc, "Cambio", "horizontal", 2250.0, 565.0, 18.0)
        self.assertAlmostEqual(_caja(panel)[0], 2250.0, places=6)
        panel.VDO_Orientacion = "vertical"
        self.doc.recompute()
        xl, yl, zl = _caja(panel)
        self.assertAlmostEqual(xl, 565.0, places=6)
        self.assertAlmostEqual(yl, 18.0, places=6)
        self.assertAlmostEqual(zl, 2250.0, places=6)


if __name__ == "__main__":
    unittest.main()
