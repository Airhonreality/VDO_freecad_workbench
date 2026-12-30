"""Regla única de posición de los insertos del COCO (modo puro, sin FreeCAD).

Coordenadas locales del COCO: origen en su esquina frontal-inferior-izquierda, Y+ hacia el
fondo, Z+ hacia arriba. Cavidad interior = espesor en cada cara (cavidad_interior).

Aritmética a mano, COCO 1070 x 580 x 780 (ancho x fondo x alto) con espesor 18:
- Cavidad: x0 = 18, z0 = 18, ancho = 1070 - 36 = 1034, alto = 780 - 36 = 744.
- Celda en origen: nominal_x = nominal_z = 0.
"""

import os
import unittest

# freecad.vdo puede resolver a otro checkout (el principal) si no se fija la ruta: se fija la
# de este repo antes de importar el motor.
from tests.soporte.freecad_repo import fijar_paquete_freecad

fijar_paquete_freecad(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from freecad.vdo.core.cajon_correderas import CORREDERA_OCULTA  # noqa: E402
from freecad.vdo.core.posicion_insertos import (  # noqa: E402
    CALLE_ENTRE_FRENTES,
    alto_frente_torre,
    delta_cajon,
    medidas_cajon,
    posicion_cajon,
    posicion_fachada_panel,
    posicion_puerta,
    posiciones_cajones,
)
from freecad.vdo.datos.valores import BLUM_TANDEM  # noqa: E402

ALTO, ANCHO, ESPESOR = 780.0, 1070.0, 18.0
ALTO_HUECO = 744.0  # cavidad de un COCO de 780 con espesor 18
FONDO_MODULO = 580.0


class PosicionInsertosTests(unittest.TestCase):

    def test_constantes(self):
        self.assertAlmostEqual(CALLE_ENTRE_FRENTES, 2.5)

    def test_a_puerta_embebida_ocupa_el_hueco_desde_la_cavidad(self):
        # Hueco 534 x 700 en la celda de origen: X 18-552 y Z 18-718 en local.
        # Con el COCO colocado en Z = 100 del mundo, el mismo hueco es Z 118-818.
        x, y, z = posicion_puerta(ALTO, ANCHO, ESPESOR, 0.0, 0.0)
        self.assertAlmostEqual(x, 18.0)
        self.assertAlmostEqual(x + 534.0, 552.0)
        self.assertAlmostEqual(z, 18.0)
        self.assertAlmostEqual(z + 700.0, 718.0)
        self.assertAlmostEqual(y, 0.0)

    def test_b_cajon_oculto_blum_tandem_centrado_con_delta_49(self):
        delta = delta_cajon(BLUM_TANDEM, CORREDERA_OCULTA)
        self.assertAlmostEqual(delta, 49.0)
        x, y, z = posicion_cajon(ALTO, ANCHO, ESPESOR, 0.0, 0.0, delta)
        # Origen X = 18 + nominal + delta/2 = 18 + 0 + 24.5.
        self.assertAlmostEqual(x, 18.0 + 24.5)
        self.assertAlmostEqual(z, 18.0)
        # Y = 0, no 18: la GUI mide el origen del cajón en Y 0 (frente en Y -18 a 0, caja
        # desde Y 0). Con Y = 18 la caja empezaría 18 mm más atrás de la cara frontal.
        self.assertAlmostEqual(y, 0.0)

    def test_c_fachada_de_panel_queda_delante_del_coco(self):
        # La medida del panel (1035 x 1590 en el encargo) no entra en la coordenada Y.
        x, y, z = posicion_fachada_panel(ALTO, ANCHO, ESPESOR, 0.0, 0.0)
        self.assertAlmostEqual(y, -18.0)
        self.assertAlmostEqual(y + ESPESOR, 0.0)  # caja de Y -18 a 0
        self.assertAlmostEqual(x, 18.0)
        self.assertAlmostEqual(z, 18.0)

    def test_d_torre_de_dos_cajones_apilados_con_calle(self):
        delta = delta_cajon(BLUM_TANDEM, CORREDERA_OCULTA)
        alto_frente = alto_frente_torre(ALTO_HUECO, 2)
        self.assertAlmostEqual(alto_frente, (744.0 - 2.5) / 2.0)  # 370.75
        posiciones = posiciones_cajones(ALTO, ANCHO, ESPESOR, 0.0, 0.0, delta, alto_frente, 2)
        self.assertEqual(len(posiciones), 2)
        z1 = posiciones[0][2]
        z2 = posiciones[1][2]
        self.assertAlmostEqual(z1, 18.0)
        self.assertAlmostEqual(z2 - z1, alto_frente + 2.5)  # h_frente + CALLE
        self.assertAlmostEqual(z2, 18.0 + 370.75 + 2.5)

    def test_e_profundidad_y_alturas_explicitas_se_respetan(self):
        # Explícitos en la configuración: se usan tal cual.
        cfg = {"prof_libre": 560.0, "alto_frente": 225.0, "alto_caja": 120.0}
        medidas = medidas_cajon(ALTO_HUECO, 1, ESPESOR, FONDO_MODULO, cfg)
        self.assertAlmostEqual(medidas["prof_libre"], 560.0)
        self.assertAlmostEqual(medidas["alto_frente"], 225.0)
        self.assertAlmostEqual(medidas["alto_caja"], 120.0)

        # Sin configuración: la regla por defecto de la GUI (FondoModulo, torre, ALTO_CAJA_COCO).
        por_defecto = medidas_cajon(ALTO_HUECO, 2, ESPESOR, FONDO_MODULO, {})
        self.assertAlmostEqual(por_defecto["prof_libre"], 580.0)
        self.assertAlmostEqual(por_defecto["alto_frente"], alto_frente_torre(ALTO_HUECO, 2))
        self.assertAlmostEqual(por_defecto["alto_caja"], 90.0)

        # Un AltoFrente explícito es el que manda en el apilado de la torre.
        delta = delta_cajon(BLUM_TANDEM, CORREDERA_OCULTA)
        posiciones = posiciones_cajones(ALTO, ANCHO, ESPESOR, 0.0, 0.0, delta, 225.0, 2)
        self.assertAlmostEqual(posiciones[1][2] - posiciones[0][2], 225.0 + 2.5)

    def test_f_espesor_16_desplaza_la_cavidad(self):
        # Con espesor 16: cavidad x0 = z0 = 16, ancho 1038, alto 748.
        x, _y, z = posicion_puerta(ALTO, ANCHO, 16.0, 0.0, 0.0)
        self.assertAlmostEqual(x, 16.0)
        self.assertAlmostEqual(z, 16.0)

        delta = delta_cajon(BLUM_TANDEM, CORREDERA_OCULTA)
        xc, _yc, zc = posicion_cajon(ALTO, ANCHO, 16.0, 0.0, 0.0, delta)
        self.assertAlmostEqual(xc, 16.0 + 24.5)
        self.assertAlmostEqual(zc, 16.0)

        alto_frente = alto_frente_torre(780.0 - 32.0, 2)
        self.assertAlmostEqual(alto_frente, (748.0 - 2.5) / 2.0)
        posiciones = posiciones_cajones(ALTO, ANCHO, 16.0, 0.0, 0.0, delta, alto_frente, 2)
        self.assertAlmostEqual(posiciones[1][2] - posiciones[0][2], alto_frente + 2.5)

        medidas = medidas_cajon(780.0 - 32.0, 2, 16.0, FONDO_MODULO, {})
        self.assertAlmostEqual(medidas["alto_caja"], 90.0)  # ALTO_CAJA_COCO, sin depender del espesor


if __name__ == "__main__":
    unittest.main()
