"""QA-D11: cajón y puerta centrados en el vano del COCO (sin GUI).

Decisión 9 del plan: la colocación vive en cad/ como función pura; la UI solo la llama.

Aritmética a mano, COCO 600 x 720 x 18 (ancho x alto x espesor):
- Cavidad interior: x0 = 18; ancho = 600 - 2*18 = 564; alto = 720 - 2*18 = 684.
- Layout() sin divisiones: una celda con nominal_x = 0 y w = 564 (lo confirma resolve_layout).
- Origen de la celda en coordenadas del COCO: x = 18 + 0 = 18.

Cajón, corredera oculta (blum_tandem, delta_ancho = 49 mm en hardware_catalog.json):
- Ancho exterior de la caja = 564 - 49 = 515.
- Centrado: delta/2 = 24.5 a cada lado. Caja de x = 18 + 24.5 = 42.5 a 42.5 + 515 = 557.5.
- Holgura izquierda = 42.5 - 18 = 24.5.
- Holgura derecha = (18 + 564) - 557.5 = 582 - 557.5 = 24.5.

Cajón, telescópica (delta = 25.4 mm):
- Desplazamiento = 12.7. Caja de 30.7 a 30.7 + 538.6 = 569.3. Holguras 12.7 y 12.7.

Puerta batiente, montaje parche (holgura perimetral 2, solape 16):
- Hoja = 564 + 2*16 - 2 = 594 de ancho; sobra (594 - 564) / 2 = 15 mm por lado.
- Hoja de x = 18 - 15 = 3 a 582 + 15 = 597. Centro = (3 + 597) / 2 = 300 = 600 / 2.

Segunda columna (dos columnas de 273 con divisor de 18; nominal_x = 291):
- Origen en COCO: 18 + 291 = 309. Vano de 309 a 582 (273 de ancho).
- Hoja de 309 - 15 = 294 a 582 + 15 = 597. Centro = (294 + 597) / 2 = 445.5 = (309 + 582) / 2.
"""

import unittest

from freecad.vdo.core.cajon_calculo_bloques import delta_efectivo
from freecad.vdo.core.cajon_correderas import CORREDERA_OCULTA, CORREDERA_TELESCOPICA
from freecad.vdo.core.facade_contract import (
    HOLGURA_PERIMETRAL_DEFAULT,
    MONTAJE_PARCHE,
    SOLAPE_PARCHE_NOMINAL,
    calcular_fachada_base,
)
from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.core.layout_resolucion import resolve_layout
from freecad.vdo.cad.colocacion_insertos import (
    posicion_cajon_en_coco,
    posicion_insertos_en_coco,
)
from freecad.vdo.datos.valores import BLUM_TANDEM

ALTO, ANCHO, ESPESOR = 720.0, 600.0, 18.0
AREA_INTERIOR_ANCHO = 564.0  # 600 - 2*18


class ColocacionInsertosTests(unittest.TestCase):

    def test_cavidad_y_celda_unica_del_layout(self):
        # Verificación de las entradas: cavidad 564 x 684 y una celda que la ocupa entera.
        res = resolve_layout(Layout(), AREA_INTERIOR_ANCHO, 684.0, ESPESOR)
        celdas = list(res.walk_cells())
        self.assertEqual(len(celdas), 1)
        self.assertAlmostEqual(celdas[0].nominal_x, 0.0)
        self.assertAlmostEqual(celdas[0].w, 564.0)

    def test_origen_del_inserto_suma_la_cavidad(self):
        # x = 18 + 0 = 18 (origen de la cavidad más nominal_x de la celda).
        x, z = posicion_insertos_en_coco(ALTO, ANCHO, ESPESOR, 0.0, 0.0)
        self.assertAlmostEqual(x, 18.0)
        self.assertAlmostEqual(z, 18.0)

    def test_cajon_oculta_centrado_en_coco_600(self):
        # delta = 49 (blum_tandem) -> desplazamiento 24.5 -> caja de 42.5 a 557.5.
        delta = delta_efectivo(BLUM_TANDEM, CORREDERA_OCULTA)
        self.assertAlmostEqual(delta, 49.0)
        x, _z = posicion_cajon_en_coco(ALTO, ANCHO, ESPESOR, 0.0, 0.0, delta)
        ancho_exterior = AREA_INTERIOR_ANCHO - delta  # 515
        self.assertAlmostEqual(x, 42.5)
        self.assertAlmostEqual(x + ancho_exterior, 557.5)
        holgura_izquierda = x - ESPESOR  # 42.5 - 18
        holgura_derecha = (ESPESOR + AREA_INTERIOR_ANCHO) - (x + ancho_exterior)  # 582 - 557.5
        self.assertAlmostEqual(holgura_izquierda, 24.5)
        self.assertAlmostEqual(holgura_derecha, 24.5)

    def test_cajon_telescopica_centrado_en_coco_600(self):
        # delta = 25.4 -> desplazamiento 12.7 -> caja de 30.7 a 569.3.
        delta = delta_efectivo(BLUM_TANDEM, CORREDERA_TELESCOPICA)
        self.assertAlmostEqual(delta, 25.4)
        x, _z = posicion_cajon_en_coco(ALTO, ANCHO, ESPESOR, 0.0, 0.0, delta)
        ancho_exterior = AREA_INTERIOR_ANCHO - delta  # 538.6
        self.assertAlmostEqual(x, 30.7)
        self.assertAlmostEqual(x + ancho_exterior, 569.3)
        self.assertAlmostEqual(x - ESPESOR, 12.7)
        self.assertAlmostEqual((ESPESOR + AREA_INTERIOR_ANCHO) - (x + ancho_exterior), 12.7)

    def test_puerta_parche_centrada_en_coco_600(self):
        # Origen de la hoja = 18. Hoja 594 de ancho: sobra 15 por lado -> 3 a 597.
        x, _z = posicion_insertos_en_coco(ALTO, ANCHO, ESPESOR, 0.0, 0.0)
        ancho_hoja, _alto_hoja = calcular_fachada_base(
            AREA_INTERIOR_ANCHO, 684.0, MONTAJE_PARCHE,
            holgura=HOLGURA_PERIMETRAL_DEFAULT, solape=SOLAPE_PARCHE_NOMINAL)
        self.assertAlmostEqual(ancho_hoja, 594.0)
        sobra = (ancho_hoja - AREA_INTERIOR_ANCHO) / 2.0
        self.assertAlmostEqual(sobra, 15.0)
        self.assertAlmostEqual(x, 18.0)
        self.assertAlmostEqual(x - sobra, 3.0)  # holgura izquierda: borde de la hoja
        self.assertAlmostEqual(x - sobra + ancho_hoja, 597.0)
        self.assertAlmostEqual((x - sobra + (x - sobra + ancho_hoja)) / 2.0, 300.0)

    def test_puerta_segunda_columna_desplazada_por_la_cavidad(self):
        # Columna 2 de 273 con divisor de 18: nominal_x = 291 -> origen 309, hoja 294 a 597.
        layout = Layout()
        layout.add_column()
        res = resolve_layout(layout, AREA_INTERIOR_ANCHO, 684.0, ESPESOR)
        celda = next(c for c in res.walk_cells() if abs(c.nominal_x - 291.0) < 1e-6)
        self.assertAlmostEqual(celda.w, 273.0)
        x, _z = posicion_insertos_en_coco(ALTO, ANCHO, ESPESOR, celda.nominal_x, celda.nominal_z)
        self.assertAlmostEqual(x, 309.0)
        ancho_hoja, _ = calcular_fachada_base(
            celda.w, 684.0, MONTAJE_PARCHE,
            holgura=HOLGURA_PERIMETRAL_DEFAULT, solape=SOLAPE_PARCHE_NOMINAL)
        self.assertAlmostEqual(x - 15.0, 294.0)
        self.assertAlmostEqual(ancho_hoja, 303.0)
        self.assertAlmostEqual(x - 15.0 + ancho_hoja, 597.0)


if __name__ == "__main__":
    unittest.main()
