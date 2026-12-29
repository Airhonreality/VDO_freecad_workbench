"""Ronda 33 (D-37, D-24): reglas puras del marco y las baldas de la puerta (sin FreeCAD).

Cifras de dos configuraciones, calculadas a mano en la cabecera de cada caso. Ninguna
cifra de la referencia está en el código de producción.

Configuración A: W 450, H 590, marco M 40, espesor de hoja t 18, balda e 18, balda en 300.
Configuración B: W 600, H 800, marco M 40, t 18, e 18, baldas en 300 y 600.
"""

import unittest

from freecad.vdo.core.layout_modelo import LayoutError


class ValidarMarcoTests(unittest.TestCase):
    def test_sin_marco_es_valido(self):
        from freecad.vdo.core.puerta_marco import validar_marco
        self.assertEqual(validar_marco(0.0, 450.0, 590.0), 0.0)

    def test_marco_de_la_configuracion_a_y_b(self):
        from freecad.vdo.core.puerta_marco import validar_marco
        self.assertEqual(validar_marco(40.0, 450.0, 590.0), 40.0)
        self.assertEqual(validar_marco(40.0, 600.0, 800.0), 40.0)

    def test_marco_negativo_no_vale(self):
        from freecad.vdo.core.puerta_marco import validar_marco
        with self.assertRaises(LayoutError):
            validar_marco(-1.0, 450.0, 590.0)

    def test_marco_que_ocupa_toda_la_puerta_no_vale(self):
        # 2 * M debe ser menor que la dimensión menor: 2*225 = 450 no deja hueco.
        from freecad.vdo.core.puerta_marco import validar_marco
        with self.assertRaises(LayoutError):
            validar_marco(225.0, 450.0, 590.0)
        with self.assertRaises(LayoutError):
            validar_marco(300.0, 450.0, 590.0)


class VolumenMarcoTests(unittest.TestCase):
    """V = (2(W+H) - 4M) * M * D. Con D = t = 18 en batiente y basculante."""

    def test_configuracion_a(self):
        # (2*(450+590) - 4*40) * 40 * 18 = 1920 * 720 = 1382400
        from freecad.vdo.core.puerta_marco import volumen_marco
        self.assertAlmostEqual(volumen_marco(450.0, 590.0, 40.0, 18.0), 1382400.0, places=6)

    def test_configuracion_b(self):
        # (2*(600+800) - 4*40) * 40 * 18 = 2640 * 720 = 1900800
        from freecad.vdo.core.puerta_marco import volumen_marco
        self.assertAlmostEqual(volumen_marco(600.0, 800.0, 40.0, 18.0), 1900800.0, places=6)

    def test_sin_marco_el_volumen_es_cero(self):
        from freecad.vdo.core.puerta_marco import volumen_marco
        self.assertEqual(volumen_marco(450.0, 590.0, 0.0, 18.0), 0.0)


class PosicionesBaldasTests(unittest.TestCase):
    def test_sin_texto_no_hay_baldas(self):
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        self.assertEqual(posiciones_baldas("", 590.0, 40.0, 18.0), [])
        self.assertEqual(posiciones_baldas("   ", 590.0, 40.0, 18.0), [])

    def test_una_balda_en_300_medida_desde_el_vano(self):
        # Configuración A: el vano es la referencia (D-39). El hueco va de 40 a 550 y la
        # balda ocupa [300, 318] desde la cara interior inferior del vano.
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        self.assertEqual(posiciones_baldas("300", 590.0, 40.0, 18.0), [300.0])

    def test_dos_baldas_en_300_y_600_ordenadas(self):
        # Configuración B: el hueco va de 40 a 760; baldas [300, 318] y [600, 618].
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        self.assertEqual(posiciones_baldas("600; 300", 800.0, 40.0, 18.0), [300.0, 600.0])

    def test_balda_sobre_el_borde_inferior_del_marco_no_vale(self):
        # p = 40 queda en el intervalo del marco (0 a M = 40): no es un hueco válido.
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        with self.assertRaises(LayoutError):
            posiciones_baldas("40", 590.0, 40.0, 18.0)

    def test_balda_que_toca_el_borde_superior_no_vale(self):
        # Configuración A: 560 + 18 = 578 queda fuera del hueco que acaba en 550.
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        with self.assertRaises(LayoutError):
            posiciones_baldas("560", 590.0, 40.0, 18.0)

    def test_baldas_solapadas_no_valen(self):
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        with self.assertRaises(LayoutError):
            posiciones_baldas("300; 310", 590.0, 40.0, 18.0)

    def test_texto_no_numerico_no_vale(self):
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        with self.assertRaises(LayoutError):
            posiciones_baldas("alta", 590.0, 40.0, 18.0)

    def test_aviso_de_balda_en_el_marco_nombra_el_marco(self):
        # Ronda 34 (R33-02 de la validación): marco 40 y balda 40 caen en el marco (0 a 40).
        # El aviso no debe decir que coincide con el borde del vano.
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        with self.assertRaises(LayoutError) as ctx:
            posiciones_baldas("40", 590.0, 40.0, 18.0)
        mensaje = str(ctx.exception)
        self.assertIn("cae en el marco", mensaje)
        self.assertIn("0–40.0 mm", mensaje)
        self.assertNotIn("coincide con el borde", mensaje)

    def test_aviso_de_balda_en_el_marco_configuracion_b(self):
        # Configuración B: marco 40 y balda 20 caen en el marco, también con otra medida.
        from freecad.vdo.core.puerta_marco import posiciones_baldas
        with self.assertRaises(LayoutError) as ctx:
            posiciones_baldas("20", 800.0, 40.0, 18.0)
        self.assertIn("cae en el marco", str(ctx.exception))
        self.assertIn("0–40.0 mm", str(ctx.exception))

    def test_espesor_de_balda_no_positivo_no_vale(self):
        from freecad.vdo.core.puerta_marco import validar_espesor_balda
        self.assertEqual(validar_espesor_balda(18.0), 18.0)
        with self.assertRaises(LayoutError):
            validar_espesor_balda(0.0)


class DespieceTests(unittest.TestCase):
    """La lista de corte tesela la puerta: su suma de volúmenes es W * H * t."""

    def _suma(self, piezas):
        return sum(p["largo"] * p["ancho"] * p["espesor"] * p["cantidad"] for p in piezas)

    def _piezas(self, W, H, M, posiciones):
        from freecad.vdo.core.puerta_marco import despiece_puerta
        return despiece_puerta(W, H, M, 18.0, posiciones, 18.0, "Vidrio",
                               "melamina_standar", "melamina_standar")

    def test_configuracion_a_tesela_la_puerta(self):
        piezas = self._piezas(450.0, 590.0, 40.0, [300.0])
        self.assertAlmostEqual(self._suma(piezas), 450.0 * 590.0 * 18.0, places=6)

    def test_configuracion_b_tesela_la_puerta(self):
        piezas = self._piezas(600.0, 800.0, 40.0, [300.0, 600.0])
        self.assertAlmostEqual(self._suma(piezas), 600.0 * 800.0 * 18.0, places=6)

    def test_el_marco_suma_el_volumen_de_la_formula(self):
        piezas = self._piezas(450.0, 590.0, 40.0, [300.0])
        marco = [p for p in piezas if p["rol"] == "marco"]
        self.assertAlmostEqual(self._suma(marco), 1382400.0, places=6)

    def test_el_relleno_y_la_balda_son_vidrio_segun_relleno(self):
        piezas = self._piezas(450.0, 590.0, 40.0, [300.0])
        relleno = [p for p in piezas if p["rol"] == "relleno"]
        baldas = [p for p in piezas if p["rol"] == "balda"]
        self.assertTrue(relleno and all(p["tipo"] == "vidrio" for p in relleno))
        self.assertEqual(len(baldas), 1)

    def test_sin_marco_ni_baldas_la_puerta_es_una_sola_pieza(self):
        from freecad.vdo.core.puerta_marco import despiece_puerta
        piezas = despiece_puerta(450.0, 590.0, 0.0, 18.0, [], 18.0, "Panel",
                                 "melamina_standar", "melamina_standar")
        self.assertEqual(len(piezas), 1)
        self.assertEqual((piezas[0]["largo"], piezas[0]["ancho"], piezas[0]["espesor"]),
                         (450.0, 590.0, 18.0))


class DimensionesReferenciaTests(unittest.TestCase):
    """Ronda 34 (D-39): la referencia es el vano; el sobresalido de Parche no cuenta."""

    def test_basculante_embebida_es_el_vano(self):
        from freecad.vdo.core.puerta_marco import dimensiones_referencia
        self.assertEqual(
            dimensiones_referencia("Basculante Horizontal", 450.0, 590.0, "Izquierda", ""),
            (450.0, 590.0))

    def test_batiente_parche_sigue_siendo_el_vano(self):
        # Premisa anterior (ronda 33): la fachada 480 x 620 era la referencia. Ya no lo es.
        from freecad.vdo.core.puerta_marco import dimensiones_referencia
        w, h = dimensiones_referencia("Batiente Vertical", 450.0, 590.0, "Izquierda", "")
        self.assertAlmostEqual(w, 450.0, places=6)
        self.assertAlmostEqual(h, 590.0, places=6)


class DespieceSobresalidoTests(unittest.TestCase):
    """Ronda 34 (D-39): con Parche el cuerpo rebasa el vano 15 mm por lado y la lista tesela el
    cuerpo entero, con el sobresalido en los listones exteriores del marco."""

    SOBRESALIDO = (15.0, 15.0, 15.0, 15.0)

    def _suma(self, piezas):
        return sum(p["largo"] * p["ancho"] * p["espesor"] * p["cantidad"] for p in piezas)

    def test_configuracion_a_parche_tesela_el_cuerpo(self):
        # Vano 450 x 590, cuerpo 480 x 620 x 18, marco 40, balda en 300.
        from freecad.vdo.core.puerta_marco import despiece_puerta
        piezas = despiece_puerta(450.0, 590.0, 40.0, 18.0, [300.0], 18.0, "Vidrio",
                                 "melamina_standar", "melamina_standar",
                                 sobresalido=self.SOBRESALIDO)
        self.assertAlmostEqual(self._suma(piezas), 480.0 * 620.0 * 18.0, places=6)
        marco = [p for p in piezas if p["rol"] == "marco"]
        # Cuerpo menos hueco: 480*620 - 370*510 = 108900 mm^2, por 18.
        self.assertAlmostEqual(self._suma(marco), 108900.0 * 18.0, places=6)

    def test_configuracion_b_parche_tesela_el_cuerpo(self):
        # Vano 600 x 800, cuerpo 630 x 830 x 18, marco 40, baldas en 300 y 600.
        from freecad.vdo.core.puerta_marco import despiece_puerta
        piezas = despiece_puerta(600.0, 800.0, 40.0, 18.0, [300.0, 600.0], 18.0, "Vidrio",
                                 "melamina_standar", "melamina_standar",
                                 sobresalido=self.SOBRESALIDO)
        self.assertAlmostEqual(self._suma(piezas), 630.0 * 830.0 * 18.0, places=6)


if __name__ == "__main__":
    unittest.main()
