"""Ronda 27 (D-32): el fresado de un panel vertical va a lo largo de Z (la altura).

Cada surco tiene X = ancho del surco, Y = profundidad (desde la cara +Y, que es el espesor) y Z a
todo el alto del panel. Los surcos se reparten a lo ancho del panel, en X.

Dos configuraciones con alturas distintas (2250 y 1590): las cifras vienen de la prueba, no del
código. Las comprobaciones de posición fallan si los surcos van a lo largo de X, como ocurría antes
de D-32; el volumen solo mide la cantidad de material quitada.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.cad.panel import crear_pieza
from tests.soporte.requisitos import requiere_freecad


def _panel_vertical(doc, nombre, largo, ancho, espesor, surcos, ancho_surco, profundidad):
    panel = crear_pieza(doc, {
        "nombre": nombre,
        "orientacion": "vertical",
        "largo": largo,
        "ancho": ancho,
        "espesor": espesor,
        "usar_params": False,
    })
    panel.VDO_Fresado_Surcos = surcos
    panel.VDO_Fresado_AnchoSurco = ancho_surco
    panel.VDO_Fresado_Profundidad = profundidad
    doc.recompute()
    return panel


def _centros(ancho, surcos):
    """Centros a lo ancho del panel: N + 1 tramos iguales, ningún surco en el borde."""
    return [ancho * k / (surcos + 1) for k in range(1, surcos + 1)]


@requiere_freecad
class FresadoVerticalTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestFresadoVertical")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _comprobar_surcos(self, panel, largo, ancho, espesor, surcos, w, d):
        # Volumen: bruto menos N surcos de w × d × alto.
        self.assertAlmostEqual(panel.Shape.Volume,
                               ancho * largo * espesor - surcos * w * d * largo, delta=1.0)
        y_fondo_surco = espesor - d / 2.0  # dentro del surco, medio cajón desde la cara +Y
        for k, x_c in enumerate(_centros(ancho, surcos), start=1):
            for z in (1.0, largo / 2.0, largo - 1.0):
                with self.subTest(surco=k, z=z):
                    # Dentro del surco, a cualquier altura: vacío.
                    self.assertFalse(panel.Shape.isInside(
                        App.Vector(x_c, y_fondo_surco, z), 1e-6, True))
            # Ancho del surco: a w/2 - 1 del centro, vacío; a w/2 + 1, macizo.
            with self.subTest(surco=k, lado="ancho"):
                self.assertFalse(panel.Shape.isInside(
                    App.Vector(x_c + w / 2.0 - 1.0, y_fondo_surco, largo / 2.0), 1e-6, True))
                self.assertTrue(panel.Shape.isInside(
                    App.Vector(x_c + w / 2.0 + 1.0, y_fondo_surco, largo / 2.0), 1e-6, True))
            # Profundidad: dentro del surco, vacío; por debajo del fondo del surco, macizo.
            with self.subTest(surco=k, lado="profundidad"):
                self.assertFalse(panel.Shape.isInside(
                    App.Vector(x_c, espesor - d / 2.0, largo / 2.0), 1e-6, True))
                self.assertTrue(panel.Shape.isInside(
                    App.Vector(x_c, espesor - d - 1.0, largo / 2.0), 1e-6, True))

    def test_565_por_2250_por_18_con_4_surcos_de_6_por_8(self):
        largo, ancho, espesor, surcos, w, d = 2250.0, 565.0, 18.0, 4, 6.0, 8.0
        panel = _panel_vertical(self.doc, "Col_2250", largo, ancho, espesor, surcos, w, d)
        bb = panel.Shape.BoundBox
        self.assertAlmostEqual(bb.ZLength, largo, places=6)
        self._comprobar_surcos(panel, largo, ancho, espesor, surcos, w, d)

    def test_1035_por_1590_por_18_con_3_surcos_de_10_por_5(self):
        largo, ancho, espesor, surcos, w, d = 1590.0, 1035.0, 18.0, 3, 10.0, 5.0
        panel = _panel_vertical(self.doc, "Pan_1590", largo, ancho, espesor, surcos, w, d)
        bb = panel.Shape.BoundBox
        self.assertAlmostEqual(bb.ZLength, largo, places=6)
        self._comprobar_surcos(panel, largo, ancho, espesor, surcos, w, d)


if __name__ == "__main__":
    unittest.main()
