"""Telescópica: grosor de piso y eje de ranura salen del manifiesto, no de números a mano (D2).

- datos/manifest.json: parametros_cajon_telescopica.grosor_piso = 5.5 mm y eje_ranura = 10 mm.
- core/defaults.py: CAJON_TELESCOPICA_GROSOR_PISO y CAJON_TELESCOPICA_EJE_RANURA leen esas claves.
  get_param devuelve el default cuando falta la clave, así que los tests de manifiesto llaman a
  get_param sin default: si la clave no existe, fallan en vez de pasar en silencio.
- cad/cajon.py CajonFeature._config usa esas constantes en telescópica y deja la oculta como estaba.
  No reutiliza penetracion_ranura_piso (también vale 10, pero es otra magnitud).
"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from freecad.vdo.cad.cajon import CORREDERA_OCULTA, CORREDERA_TELESCOPICA, CajonFeature
from freecad.vdo.core import defaults as VDO_D
from freecad.vdo.core.defaults import get_param


def _fp(tipo_corredera):
    return SimpleNamespace(
        AnchoLibre=560.0, ProfLibre=560.0, AnchoModulo=600.0, AltoFrente=200.0,
        MarcaCorredera="blum_tandem", AltoCaja=90.0, GrosorCaja=16.0, GrosorFondo=6.0,
        GrosorFachada=18.0, LongitudGuia=0.0, MontajeTrasera="entre_laterales",
        TipoCorredera=tipo_corredera, SistemaApertura="tirador", TipoMontaje="parche",
        VDO_Material_Ref="melamina_standar")


def _config(tipo_corredera):
    # _config no usa self: se llama sin instancia.
    return CajonFeature._config(None, _fp(tipo_corredera))


class ManifiestoTelescopicaTests(unittest.TestCase):

    def test_manifiesto_grosor_piso_es_5_5(self):
        self.assertEqual(get_param("parametros_cajon_telescopica.grosor_piso.valor"), 5.5)

    def test_manifiesto_eje_ranura_es_10(self):
        self.assertEqual(get_param("parametros_cajon_telescopica.eje_ranura.valor"), 10)

    def test_constantes_telescopica_leen_el_manifiesto(self):
        self.assertEqual(VDO_D.CAJON_TELESCOPICA_GROSOR_PISO, 5.5)
        self.assertEqual(VDO_D.CAJON_TELESCOPICA_EJE_RANURA, 10)


class ConfigCajonTelescopicaTests(unittest.TestCase):

    def test_telescopica_produce_grosor_fondo_5_5_y_eje_10(self):
        cfg = _config(CORREDERA_TELESCOPICA)
        self.assertEqual(cfg["grosor_fondo"], 5.5)
        self.assertEqual(cfg["eje_ranura"], 10.0)

    def test_telescopica_sigue_a_las_constantes(self):
        # Si la configuración volviera a escribir los números a mano, este test fallaría.
        with patch.object(VDO_D, "CAJON_TELESCOPICA_GROSOR_PISO", 7.0), \
                patch.object(VDO_D, "CAJON_TELESCOPICA_EJE_RANURA", 12.0):
            cfg = _config(CORREDERA_TELESCOPICA)
        self.assertEqual(cfg["grosor_fondo"], 7.0)
        self.assertEqual(cfg["eje_ranura"], 12.0)

    def test_oculta_no_cambia(self):
        cfg = _config(CORREDERA_OCULTA)
        self.assertEqual(cfg["grosor_fondo"], 6.0)  # GrosorFondo del objeto
        self.assertEqual(VDO_D.CAJON_EJE_RANURA, 11.5)
        self.assertEqual(cfg["eje_ranura"], 11.5)


if __name__ == "__main__":
    unittest.main()
