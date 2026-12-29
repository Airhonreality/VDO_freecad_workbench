"""Ronda 26 (D-22): fresado de surcos verticales en un panel.

Un panel puede tener N surcos verticales (a todo el alto, equiespaciados a lo ancho), de ancho w y
profundidad d. Son un corte del sólido del panel, no una pieza aparte. Por defecto N = 0: el panel
no cambia.

Las cifras de cada caso vienen de la prueba (dos configuraciones distintas), no del código. El
panel se crea con dimensiones explícitas (usar_params False), así que no depende de la hoja Params.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.cad.panel import crear_pieza
from freecad.vdo.core.errores import ParametroInvalido
from tests.soporte.requisitos import requiere_freecad


def _panel_vertical(doc, nombre, largo, ancho, espesor):
    """Panel vertical con medidas explícitas. Largo es el alto; Ancho, el ancho a lo largo del cual
    se reparten los surcos."""
    return crear_pieza(doc, {
        "nombre": nombre,
        "orientacion": "vertical",
        "largo": largo,
        "ancho": ancho,
        "espesor": espesor,
        "usar_params": False,
    })


def _fijar_fresado(panel, surcos, ancho_surco, profundidad):
    panel.VDO_Fresado_Surcos = surcos
    panel.VDO_Fresado_AnchoSurco = ancho_surco
    panel.VDO_Fresado_Profundidad = profundidad


@requiere_freecad
class FresadoSurcosVolumenTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestFresadoSurcos")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_columna_de_565_por_2250_con_4_surcos_de_6_por_8(self):
        largo, ancho, espesor = 2250.0, 565.0, 18.0
        panel = _panel_vertical(self.doc, "Columna_Fresada", largo, ancho, espesor)
        _fijar_fresado(panel, 4, 6.0, 8.0)
        self.doc.recompute()
        esperado = ancho * largo * espesor - 4 * 6.0 * 8.0 * largo
        self.assertAlmostEqual(panel.Shape.Volume, esperado, delta=1.0)

    def test_panel_central_de_1035_por_1590_con_3_surcos_de_10_por_5(self):
        largo, ancho, espesor = 1590.0, 1035.0, 18.0
        panel = _panel_vertical(self.doc, "Central_Fresado", largo, ancho, espesor)
        _fijar_fresado(panel, 3, 10.0, 5.0)
        self.doc.recompute()
        esperado = ancho * largo * espesor - 3 * 10.0 * 5.0 * largo
        self.assertAlmostEqual(panel.Shape.Volume, esperado, delta=1.0)

    def test_los_surcos_estan_equiespaciados_y_son_huecos(self):
        largo, ancho, espesor = 2250.0, 565.0, 18.0
        panel = _panel_vertical(self.doc, "Columna_Huecos", largo, ancho, espesor)
        _fijar_fresado(panel, 4, 6.0, 8.0)
        self.doc.recompute()
        # Vertical (D-32): los surcos se reparten en X (ancho), su profundidad va en Y (espesor) y
        # recorren Z (largo, la altura). Ronda 27 corrige estas coordenadas (eran las del marco
        # canónico, antes de girar el sólido).
        paso = ancho / 5.0
        y_en_surco = espesor - 8.0 / 2.0
        for k in range(1, 5):
            with self.subTest(surco=k):
                punto = App.Vector(paso * k, y_en_surco, largo / 2.0)
                self.assertFalse(panel.Shape.isInside(punto, 1e-6, True))
        entre_surcos = App.Vector(paso * 0.5, y_en_surco, largo / 2.0)
        self.assertTrue(panel.Shape.isInside(entre_surcos, 1e-6, True))

    def test_sin_surcos_el_volumen_es_el_del_tablero(self):
        largo, ancho, espesor = 2250.0, 565.0, 18.0
        panel = _panel_vertical(self.doc, "Columna_Sin_Fresado", largo, ancho, espesor)
        self.doc.recompute()
        self.assertEqual(panel.VDO_Fresado_Surcos, 0)
        self.assertAlmostEqual(panel.Shape.Volume, ancho * largo * espesor, delta=1.0)
        # Con N = 0, w y d no se usan: cambiarlos no cambia el volumen.
        _fijar_fresado(panel, 0, 6.0, 8.0)
        self.doc.recompute()
        self.assertAlmostEqual(panel.Shape.Volume, ancho * largo * espesor, delta=1.0)


class ReglasDeFresadoTests(unittest.TestCase):
    """Validación pura (sin FreeCAD): mismo criterio para el formulario y para la geometría."""

    def test_centros_repartidos_en_tramos_iguales(self):
        from freecad.vdo.core.panel_core import centros_surcos
        centros = centros_surcos(565.0, 4)
        self.assertEqual(len(centros), 4)
        for k, centro in enumerate(centros, start=1):
            self.assertAlmostEqual(centro, 565.0 * k / 5.0, places=9)

    def test_ancho_de_surco_igual_al_paso_se_rechaza(self):
        from freecad.vdo.core.panel_core import validar_fresado
        # Con 4 surcos en 565 mm el paso es 113 mm: un surco de 113 mm tocaría al vecino.
        with self.assertRaises(ParametroInvalido):
            validar_fresado(4, 113.0, 8.0, 565.0, 18.0)

    def test_profundidad_igual_al_espesor_se_rechaza(self):
        from freecad.vdo.core.panel_core import validar_fresado
        with self.assertRaises(ParametroInvalido):
            validar_fresado(4, 6.0, 18.0, 565.0, 18.0)

    def test_numero_de_surcos_negativo_se_rechaza(self):
        from freecad.vdo.core.panel_core import validar_fresado
        with self.assertRaises(ParametroInvalido):
            validar_fresado(-1, 6.0, 8.0, 565.0, 18.0)

    def test_sin_surcos_no_se_comprueban_w_ni_d_contra_el_panel(self):
        from freecad.vdo.core.panel_core import validar_fresado
        self.assertEqual(validar_fresado(0, 6.0, 8.0, 565.0, 18.0)[0], 0)


if __name__ == "__main__":
    unittest.main()
