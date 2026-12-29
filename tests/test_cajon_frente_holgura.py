"""R20-01 y R20-02 (ronda 21, D-20): el frente del cajón ocupa el ancho del módulo menos 2 mm por
costado, y el alto del frente sigue la misma regla con el hueco vertical.

Antes, el ancho del frente salía de la caja (LI − delta + solape − holgura): módulo − 55, con
55 = costado del COCO (2·18) + corredera (49) − solape Parche (2·16) + holgura (2). Ni el costado
ni la corredera son del frente. El frente no debe depender de la caja interior ni de la corredera.

Las expectativas salen del módulo y de la holgura, no de cifras de la referencia. Core puro, sin
FreeCAD.
"""

import unittest

from freecad.vdo.core.cajon_calculo import calcular_despiece
from freecad.vdo.core.layout_modelo import medidas_cajon_en_coco

HOLGURA_LATERAL = 2.0
HOLGURA_VERTICAL = 2.0
ESPESOR_COCO = 18.0


def _config(ancho_modulo, alto_hueco=225.0, **sobre):
    cfg = {
        "prof_libre": 560.0,
        "alto_frente": alto_hueco,
        "marca": "blum_tandem",
        "alto_caja": 120.0,
        "grosor_caja": 16.0,
        "grosor_fondo": 6.0,
        "grosor_fachada": 18.0,
        "longitud_guia": 0.0,
        "montaje_trasera": "entre_laterales",
        "holgura_lateral_fachada": HOLGURA_LATERAL,
        "holgura_superior_fachada": HOLGURA_VERTICAL,
        "holgura_inferior_fachada": HOLGURA_VERTICAL,
        "material_ref": "melamina_standar",
    }
    cfg.update(medidas_cajon_en_coco(alto_hueco, ancho_modulo, ESPESOR_COCO))
    cfg.update(sobre)
    return cfg


class FrenteAnchoTests(unittest.TestCase):
    def test_frente_ocupa_modulo_menos_dos_holguras(self):
        for modulo in (955.0, 975.0, 800.0):
            with self.subTest(modulo=modulo):
                frente = calcular_despiece(_config(modulo))["fachada"]["ancho"]
                self.assertAlmostEqual(frente, modulo - 2.0 * HOLGURA_LATERAL, places=6)

    def test_frente_no_depende_de_la_caja_interior(self):
        modulo = 955.0
        base = calcular_despiece(_config(modulo))["fachada"]["ancho"]
        caja_mas_estrecha = modulo - 2.0 * ESPESOR_COCO - 30.0
        otra = calcular_despiece(
            _config(modulo, ancho_libre=caja_mas_estrecha))["fachada"]["ancho"]
        self.assertAlmostEqual(otra, base, places=6)

    def test_alto_frente_ocupa_hueco_menos_dos_holguras(self):
        for alto in (225.0, 300.0):
            with self.subTest(alto=alto):
                fachada = calcular_despiece(_config(955.0, alto_hueco=alto))["fachada"]
                self.assertAlmostEqual(
                    fachada["alto"], alto - 2.0 * HOLGURA_VERTICAL, places=6)


if __name__ == "__main__":
    unittest.main()
