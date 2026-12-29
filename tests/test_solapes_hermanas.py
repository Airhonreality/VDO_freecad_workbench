"""Comprobación de solapes entre piezas hermanas (núcleo puro, sin FreeCAD).

Regla: solo se comparan pares de piezas con el mismo contenedor. Un par contenedor-contenido
no es un solape. Un par solapa si las tres dimensiones de la intersección superan la tolerancia.
"""

import unittest

from freecad.vdo.core.solapes_hermanas import Caja, Pieza, detectar_solapes_hermanas

TOLERANCIA = 1.0


def _pieza(id_, contenedor, tipo, x, y, z):
    """x, y, z son tuplas (mínimo, máximo) en mm."""
    return Pieza(id=id_, contenedor=contenedor, tipo=tipo,
                 caja=Caja(x_min=x[0], x_max=x[1], y_min=y[0], y_max=y[1],
                           z_min=z[0], z_max=z[1]))


class SolapesHermanasTests(unittest.TestCase):

    def test_fachada_dentro_de_division_hermana_con_solape_5mm(self):
        # Solape de 5 mm en X, Y y Z: la fachada entra 5 mm en la división.
        fachada = _pieza("fachada", "cuerpo_1", "fachada",
                         x=(0, 100), y=(0, 20), z=(0, 50))
        division = _pieza("division", "cuerpo_1", "divisor",
                          x=(95, 200), y=(15, 40), z=(45, 100))

        hallados = detectar_solapes_hermanas([fachada, division], TOLERANCIA)

        self.assertEqual(len(hallados), 1)
        par = hallados[0]
        self.assertEqual({par.id_a, par.id_b}, {"fachada", "division"})
        self.assertAlmostEqual(par.dx, 5.0)
        self.assertAlmostEqual(par.dy, 5.0)
        self.assertAlmostEqual(par.dz, 5.0)

    def test_fachada_a_1mm_de_su_vecina_no_se_marca(self):
        # Separación de 1 mm (hueco, no solape) con tolerancia de 1 mm.
        izquierda = _pieza("fachada_a", "cuerpo_1", "fachada",
                           x=(0, 100), y=(0, 20), z=(0, 50))
        derecha = _pieza("fachada_b", "cuerpo_1", "fachada",
                         x=(101, 200), y=(0, 20), z=(0, 50))

        self.assertEqual(detectar_solapes_hermanas([izquierda, derecha], TOLERANCIA), [])

    def test_solape_de_exactamente_la_tolerancia_no_se_marca(self):
        # Solape de 1 mm en X, Y y Z: igual a la tolerancia, no es "mayor que" la tolerancia.
        a = _pieza("a", "cuerpo_1", "fachada", x=(0, 100), y=(0, 20), z=(0, 50))
        b = _pieza("b", "cuerpo_1", "fachada", x=(99, 200), y=(19, 40), z=(49, 90))

        self.assertEqual(detectar_solapes_hermanas([a, b], TOLERANCIA), [])

    def test_basta_una_dimension_bajo_tolerancia_para_no_marcar(self):
        # Solape de 5 mm en X e Y, pero solo 0,5 mm en Z.
        a = _pieza("a", "cuerpo_1", "fachada", x=(0, 100), y=(0, 20), z=(0, 50))
        b = _pieza("b", "cuerpo_1", "divisor", x=(95, 200), y=(15, 40), z=(49.5, 100))

        self.assertEqual(detectar_solapes_hermanas([a, b], TOLERANCIA), [])

    def test_contenedor_con_su_puerta_dentro_no_se_marca(self):
        # La puerta está dentro del cuerpo que la contiene: par contenedor-contenido.
        cuerpo = _pieza("cuerpo_1", None, "cuerpo",
                        x=(0, 600), y=(0, 580), z=(0, 800))
        puerta = _pieza("puerta", "cuerpo_1", "fachada",
                        x=(0, 600), y=(0, 18), z=(0, 800))

        self.assertEqual(detectar_solapes_hermanas([cuerpo, puerta], TOLERANCIA), [])

    def test_dos_piezas_separadas_no_se_marcan(self):
        a = _pieza("a", "cuerpo_1", "fachada", x=(0, 100), y=(0, 20), z=(0, 50))
        b = _pieza("b", "cuerpo_1", "divisor", x=(500, 600), y=(0, 20), z=(0, 50))

        self.assertEqual(detectar_solapes_hermanas([a, b], TOLERANCIA), [])

    def test_piezas_con_contenedores_distintos_no_se_comparan(self):
        # Solape grande, pero cada pieza pertenece a un contenedor distinto: no son hermanas.
        a = _pieza("a", "cuerpo_1", "fachada", x=(0, 100), y=(0, 20), z=(0, 50))
        b = _pieza("b", "cuerpo_2", "fachada", x=(0, 100), y=(0, 20), z=(0, 50))

        self.assertEqual(detectar_solapes_hermanas([a, b], TOLERANCIA), [])

    def test_la_tolerancia_es_un_parametro(self):
        # El mismo par de 5 mm se marca con tolerancia 4 y deja de marcarse con tolerancia 6.
        a = _pieza("a", "cuerpo_1", "fachada", x=(0, 100), y=(0, 20), z=(0, 50))
        b = _pieza("b", "cuerpo_1", "divisor", x=(95, 200), y=(15, 40), z=(45, 100))

        self.assertEqual(len(detectar_solapes_hermanas([a, b], 4.0)), 1)
        self.assertEqual(detectar_solapes_hermanas([a, b], 6.0), [])


if __name__ == "__main__":
    unittest.main()
