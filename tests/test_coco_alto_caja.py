"""AltoCaja del cajón de COCO: 90 mm, independiente del espesor del COCO (D1).

Antes, AltoCaja salía de Espesor * 5, así que con espesor 16 el cajón nacía con 80 mm.
La intención documentada es 90 mm (ALTO_CAJA_COCO). El default del manifiesto para el cajón de
comando (120 mm) es otro valor y no entra en este test.

Core de asignación sin documento: la asignación vive en cad/insertos_celda (el adaptador único del
cajón) y no usa documento, así que se llama con objetos simples. Las medidas salen de la regla
única (core/posicion_insertos.medidas_cajon), sin configuración explícita.
"""

import unittest
from types import SimpleNamespace

from tests.soporte.requisitos import requiere_freecad


def _alto_caja_con_espesor(espesor_coco):
    from freecad.vdo.cad.insertos_celda import _asignar_propiedades_cajon
    from freecad.vdo.core.aperturas import APERTURA_TIRADOR
    from freecad.vdo.core.cajon_correderas import CORREDERA_OCULTA
    from freecad.vdo.core.posicion_insertos import medidas_cajon
    from freecad.vdo.datos.valores import BLUM_TANDEM

    coco = SimpleNamespace(Ancho=600.0, FondoModulo=580.0, Espesor=espesor_coco)
    existente = SimpleNamespace()
    medidas = medidas_cajon(200.0, 1, espesor_coco, 580.0, {})
    _asignar_propiedades_cajon(
        existente, 560.0, coco, medidas, CORREDERA_OCULTA, APERTURA_TIRADOR, BLUM_TANDEM)
    return existente.AltoCaja


@requiere_freecad
class AltoCajaCocoTests(unittest.TestCase):

    def test_alto_caja_90_con_espesor_18(self):
        self.assertEqual(_alto_caja_con_espesor(18.0), 90.0)

    def test_alto_caja_90_con_espesor_16(self):
        self.assertEqual(_alto_caja_con_espesor(16.0), 90.0)


if __name__ == "__main__":
    unittest.main()
