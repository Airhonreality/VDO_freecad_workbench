"""D-23 (ronda 31, formulario): de la entrada escrita por el usuario a la matriz del COCO.

El formulario entrega el texto de las posiciones ("300; 1200", en mm desde la cara inferior del
vano). Estas pruebas cubren el paso de texto a matriz sin Qt ni FreeCAD:
- parsear_posiciones: texto válido, vacío, con coma decimal y con basura;
- alto_nominal_celda: la altura que usa la subdivisión sale de la matriz resuelta (vanos
  de 1500 y 2250, celda de la matriz de dos filas);
- subdividir_por_posiciones: aplica el conjunto en un vano; un conjunto inválido no toca la
  matriz; eje X con posiciones se rechaza.
"""

from __future__ import annotations

import unittest

from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.core.layout_modelo import AXIS_X, AXIS_Y, LayoutError
from freecad.vdo.core.layout_posiciones import parsear_posiciones
from freecad.vdo.core.layout_resolucion import alto_nominal_celda, subdividir_por_posiciones

ESPESOR = 18.0
ANCHO_INT = 564.0


class ParsearPosicionesTests(unittest.TestCase):
    def test_lee_lista_separada_por_punto_y_coma(self):
        self.assertEqual(parsear_posiciones("300; 1200"), [300.0, 1200.0])
        self.assertEqual(parsear_posiciones("1642;590"), [1642.0, 590.0])

    def test_vacio_y_basura_se_rechazan(self):
        for texto in ("", "   ", ";", "300,5", "abc", "300; x"):
            with self.subTest(texto=texto):
                with self.assertRaises(LayoutError):
                    parsear_posiciones(texto)


class AltoNominalTests(unittest.TestCase):
    def test_altura_de_la_celda_de_abajo_y_de_arriba_en_dos_matrices(self):
        # Matriz de dos filas; la fila de abajo mide 600 y la de arriba, el resto.
        layout = Layout(rows=[{"id": "y1", "fixed": 600.0}, {"id": "y2", "fixed": None}])
        for alto in (1500.0, 2250.0):
            with self.subTest(alto=alto):
                nominal_abajo = alto_nominal_celda(layout, "(x1, y1)", ANCHO_INT, alto, ESPESOR)
                nominal_arriba = alto_nominal_celda(layout, "(x1, y2)", ANCHO_INT, alto, ESPESOR)
                self.assertAlmostEqual(nominal_abajo, 600.0, places=6)
                self.assertAlmostEqual(nominal_arriba, alto - 600.0 - ESPESOR, places=6)

    def test_etiqueta_inexistente_da_none(self):
        self.assertIsNone(alto_nominal_celda(Layout(), "(x9, y9)", ANCHO_INT, 1500.0, ESPESOR))


class SubdividirPorPosicionesTests(unittest.TestCase):
    def _layout(self):
        return Layout()

    def test_aplica_posiciones_en_un_vano_de_2250_desde_arriba(self):
        alto = 2250.0
        layout = self._layout()
        subdividir_por_posiciones(layout, "(x1, y1)", str(alto - 590.0 - ESPESOR), AXIS_Y,
                                  ANCHO_INT, alto, ESPESOR)
        celda = layout.find_label("(x1, y1)")
        self.assertEqual(celda.axis, AXIS_Y)
        self.assertEqual(celda.posiciones, [alto - 590.0 - ESPESOR])

    def test_aplica_posiciones_en_un_vano_de_1500_desde_abajo(self):
        layout = self._layout()
        subdividir_por_posiciones(layout, "(x1, y1)", "300; 1200", AXIS_Y,
                                  ANCHO_INT, 1500.0, ESPESOR)
        self.assertEqual(layout.find_label("(x1, y1)").posiciones, [300.0, 1200.0])

    def test_conjunto_invalido_no_toca_la_matriz(self):
        layout = self._layout()
        antes = layout.dumps()
        for texto in ("0", "1500", "300; 310"):
            with self.subTest(texto=texto):
                with self.assertRaises(LayoutError):
                    subdividir_por_posiciones(layout, "(x1, y1)", texto, AXIS_Y,
                                              ANCHO_INT, 1500.0, ESPESOR)
                self.assertEqual(layout.dumps(), antes)

    def test_eje_x_con_posiciones_se_rechaza(self):
        layout = self._layout()
        with self.assertRaises(LayoutError):
            subdividir_por_posiciones(layout, "(x1, y1)", "300", AXIS_X,
                                      ANCHO_INT, 1500.0, ESPESOR)


if __name__ == "__main__":
    unittest.main()
