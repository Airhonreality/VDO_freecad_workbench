"""Pruebas unitarias de core/validacion_dimensiones (D-05). Función pura, sin FreeCAD.

Cubre negativos, cero, texto, NaN, infinitos, booleanos, None y los valores
límite de la regla geométrica (ancho > 2 espesores, alto > espesor).
"""

from __future__ import annotations

import math
import unittest

from freecad.vdo.core.errores import ParametroInvalido
from freecad.vdo.core.validacion_dimensiones import (
    validar_dimensiones_coco,
    validar_numero_positivo,
)

BUENAS = {"alto": 720.0, "ancho": 600.0, "fondo": 580.0, "espesor": 18}


def _con(**cambios):
    datos = dict(BUENAS)
    datos.update(cambios)
    return datos


class ValorPositivoTests(unittest.TestCase):
    def test_numero_positivo_se_devuelve_como_float(self):
        self.assertEqual(validar_numero_positivo("ancho", 600), 600.0)
        self.assertIsInstance(validar_numero_positivo("ancho", 600), float)

    def test_negativos_y_cero_se_rechazan(self):
        for valor in (-100, -0.001, 0, 0.0, -0.0):
            with self.subTest(valor=valor):
                with self.assertRaises(ParametroInvalido) as ctx:
                    validar_numero_positivo("ancho", valor)
                self.assertIn("Ancho debe ser mayor que 0", ctx.exception.mensaje)

    def test_texto_se_rechaza_sin_convertirlo(self):
        for valor in ("abc", "600", "", " 600 "):
            with self.subTest(valor=valor):
                with self.assertRaises(ParametroInvalido) as ctx:
                    validar_numero_positivo("alto", valor)
                self.assertIn("hay que escribir un número", ctx.exception.mensaje)

    def test_nan_e_infinitos_se_rechazan(self):
        for valor in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(valor=valor):
                with self.assertRaises(ParametroInvalido):
                    validar_numero_positivo("fondo", valor)

    def test_booleanos_y_none_se_rechazan(self):
        for valor in (True, False, None, [600]):
            with self.subTest(valor=valor):
                with self.assertRaises(ParametroInvalido):
                    validar_numero_positivo("ancho", valor)

    def test_mensaje_no_es_excepcion_cruda(self):
        with self.assertRaises(ParametroInvalido) as ctx:
            validar_numero_positivo("ancho", -100)
        self.assertNotIn("ValueError", str(ctx.exception))
        self.assertIn("-100", ctx.exception.mensaje)


class DimensionesCocoTests(unittest.TestCase):
    def test_valores_por_defecto_son_validos_y_espesor_es_entero(self):
        limpio = validar_dimensiones_coco(**BUENAS)
        self.assertEqual(limpio, {"alto": 720.0, "ancho": 600.0, "fondo": 580.0, "espesor": 18})
        self.assertIsInstance(limpio["espesor"], int)

    def test_ancho_negativo_cero_texto_nan_se_rechazan(self):
        for valor in (-100, 0, "abc", float("nan")):
            with self.subTest(valor=valor):
                with self.assertRaises(ParametroInvalido) as ctx:
                    validar_dimensiones_coco(**_con(ancho=valor))
                self.assertIn("Ancho", ctx.exception.mensaje)

    def test_alto_fondo_espesor_no_positivos_se_rechazan(self):
        casos = (("alto", 0), ("alto", -5), ("fondo", 0), ("fondo", -1),
                 ("espesor", 0), ("espesor", -18), ("espesor", "18"))
        for clave, valor in casos:
            with self.subTest(clave=clave, valor=valor):
                with self.assertRaises(ParametroInvalido):
                    validar_dimensiones_coco(**_con(**{clave: valor}))

    def test_ancho_igual_a_dos_espesores_se_rechaza(self):
        # Base interior: ancho - 2 espesores debe ser > 0 (medido: 36 falla, 36.5 vale).
        with self.assertRaises(ParametroInvalido) as ctx:
            validar_dimensiones_coco(**_con(ancho=36.0, espesor=18))
        self.assertIn("mayor que 36 mm", ctx.exception.mensaje)

    def test_ancho_justo_por_encima_de_dos_espesores_vale(self):
        limpio = validar_dimensiones_coco(**_con(ancho=36.5, espesor=18))
        self.assertEqual(limpio["ancho"], 36.5)

    def test_alto_igual_a_un_espesor_se_rechaza_con_tapa_externa(self):
        # Tapa externa (defecto): el lateral mide alto - espesor; 18 falla, 18.1 vale.
        with self.assertRaises(ParametroInvalido) as ctx:
            validar_dimensiones_coco(**_con(alto=18.0, espesor=18))
        self.assertIn("Alto debe ser mayor que 18 mm", ctx.exception.mensaje)
        self.assertEqual(validar_dimensiones_coco(**_con(alto=18.1, espesor=18))["alto"], 18.1)

    def test_tapa_y_base_externas_restan_dos_espesores_al_alto(self):
        with self.assertRaises(ParametroInvalido):
            validar_dimensiones_coco(**_con(alto=35.9, espesor=18, tapa="externo", base="externo"))
        limpio = validar_dimensiones_coco(**_con(alto=36.1, espesor=18, tapa="externo", base="externo"))
        self.assertEqual(limpio["alto"], 36.1)

    def test_ancho_con_base_y_tapa_externas_solo_exige_positivo(self):
        limpio = validar_dimensiones_coco(**_con(ancho=0.5, espesor=18, tapa="externo", base="externo"))
        self.assertEqual(limpio["ancho"], 0.5)

    def test_tapa_interna_tambien_exige_dos_espesores_de_ancho(self):
        with self.assertRaises(ParametroInvalido):
            validar_dimensiones_coco(**_con(ancho=36.0, espesor=18, tapa="interno", base="externo"))

    def test_espesor_que_redondea_a_cero_se_rechaza(self):
        with self.assertRaises(ParametroInvalido) as ctx:
            validar_dimensiones_coco(**_con(espesor=0.4))
        self.assertIn("al menos 1 mm", ctx.exception.mensaje)

    def test_espesor_fraccionario_se_redondea_al_entero_que_se_guarda(self):
        self.assertEqual(validar_dimensiones_coco(**_con(espesor=17.6))["espesor"], 18)

    def test_espesor_grande_que_deja_ancho_sin_hueco_se_rechaza(self):
        # Con ancho 600: espesor 299 vale (600 > 598), espesor 300 no (600 > 600 falla).
        self.assertEqual(validar_dimensiones_coco(**_con(espesor=299))["espesor"], 299)
        with self.assertRaises(ParametroInvalido):
            validar_dimensiones_coco(**_con(espesor=300))

    def test_fondo_muy_pequeno_pero_positivo_vale(self):
        self.assertEqual(validar_dimensiones_coco(**_con(fondo=0.01))["fondo"], 0.01)

    def test_nan_en_alto_o_espesor_no_pasa(self):
        for clave in ("alto", "espesor"):
            with self.subTest(clave=clave):
                with self.assertRaises(ParametroInvalido):
                    validar_dimensiones_coco(**_con(**{clave: float("nan")}))
        self.assertFalse(math.isnan(validar_dimensiones_coco(**BUENAS)["alto"]))


if __name__ == "__main__":
    unittest.main()
