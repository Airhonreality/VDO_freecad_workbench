"""Ronda 27 (D-32): ejes del panel según su orientación. Funciones puras, sin FreeCAD.

La tabla de ejes sale de un único sitio (el manifiesto, vía core/defaults). Estas pruebas fijan
qué medida del panel (Largo, Ancho, Espesor) recibe cada eje del mundo (X, Y, Z) y que la
transformación es un giro propio (permutación con determinante +1, sin reflejo).
"""

import unittest

from freecad.vdo.core.panel_core import ejes_panel, matriz_orientacion, rotulo_largo


class EjesPanelTests(unittest.TestCase):
    def test_horizontal_largo_a_x_ancho_a_y_espesor_a_z(self):
        # Sin cambio respecto a hoy: makeBox(largo, ancho, espesor).
        self.assertEqual(ejes_panel("horizontal"),
                         {"X": "largo", "Y": "ancho", "Z": "espesor"})

    def test_vertical_ancho_a_x_espesor_a_y_largo_a_z(self):
        # Tablero en XZ: el largo es la altura (Z), el espesor es Y.
        self.assertEqual(ejes_panel("vertical"),
                         {"X": "ancho", "Y": "espesor", "Z": "largo"})

    def test_orientacion_desconocida_falla(self):
        with self.assertRaises(ValueError):
            ejes_panel("diagonal")


class MatrizOrientacionTests(unittest.TestCase):
    def test_horizontal_es_identidad(self):
        self.assertEqual(matriz_orientacion("horizontal"),
                         ((1, 0, 0), (0, 1, 0), (0, 0, 1)))

    def test_vertical_es_permutacion_cclica_con_determinante_mas_uno(self):
        # Filas: X, Y, Z del mundo. Columnas: largo, ancho, espesor del marco canónico.
        m = matriz_orientacion("vertical")
        self.assertEqual(m, ((0, 1, 0), (0, 0, 1), (1, 0, 0)))
        det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
               - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
               + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
        self.assertEqual(det, 1)


class RotuloLargoTests(unittest.TestCase):
    def test_horizontal_se_rotula_largo(self):
        self.assertEqual(rotulo_largo("horizontal"), "Largo")

    def test_vertical_se_rotula_alto(self):
        self.assertEqual(rotulo_largo("vertical"), "Alto")


if __name__ == "__main__":
    unittest.main()
