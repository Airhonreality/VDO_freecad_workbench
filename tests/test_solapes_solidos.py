"""Umbral de solape entre sólidos de un COCO (núcleo puro, sin FreeCAD).

Un volumen de intersección por encima de UMBRAL_VOLUMEN_MM3 es un solape. Por debajo es ruido
de booleanos. Las caras que solo se tocan dan volumen 0 y no marcan.
"""

import unittest

from freecad.vdo.core.solapes_solidos import UMBRAL_VOLUMEN_MM3, solape_significativo


class SolapeSignificativoTests(unittest.TestCase):

    def test_umbral_es_un_mm3(self):
        self.assertEqual(UMBRAL_VOLUMEN_MM3, 1.0)

    def test_volumen_cero_no_es_solape(self):
        self.assertFalse(solape_significativo(0.0))

    def test_ruido_de_booleanos_no_es_solape(self):
        self.assertFalse(solape_significativo(0.5))

    def test_volumen_igual_al_umbral_no_es_solape(self):
        self.assertFalse(solape_significativo(1.0))

    def test_volumen_justo_por_encima_del_umbral_es_solape(self):
        self.assertTrue(solape_significativo(1.01))

    def test_volumen_negativo_no_es_solape(self):
        self.assertFalse(solape_significativo(-5.0))


if __name__ == "__main__":
    unittest.main()
