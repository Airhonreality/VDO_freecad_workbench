"""BUG-09 (ronda 7, vista): la puerta recibe su ViewProvider de VDO al nacer.

Antes, reparar_viewprovider no clasificaba la puerta y devolvía None: el objeto quedaba sin
Proxy, con DisplayMode None e isVisible False (sonda Xvfb, ronda 6). La clasificación sale de
core/view_base._es_puerta, con los atributos que solo tiene la puerta. Se comprueba con dos
módulos distintos (puerta y cajón) para que el cambio no altere al cajón.
"""

from __future__ import annotations

import unittest
from unittest import mock

from tests.soporte.requisitos import requiere_freecad

FIRMA_PUERTA = {"TipoSistema": "Batiente Vertical", "SentidoApertura": "Izquierda",
                "HardwareSKU": ""}
FIRMA_CAJON = {"AnchoLibre": 500.0, "ProfLibre": 400.0, "MarcaCorredera": "blum_tandem",
               "TipoMontaje": "Parche", "SistemaApertura": "tirador"}


class _VistaFalsa:
    """Sustituto mínimo del ViewObject: solo guarda Proxy y Object."""

    def __init__(self, obj):
        self.Object = obj
        self.Proxy = None


class _ObjetoFalso:
    def __init__(self, nombre, propiedades):
        self.Name = nombre
        self.ViewObject = _VistaFalsa(self)
        for clave, valor in propiedades.items():
            setattr(self, clave, valor)


@requiere_freecad
class PuertaVistaAlNacerTests(unittest.TestCase):
    def _reparar(self, obj):
        from freecad.vdo.ui import view_providers
        with mock.patch.object(view_providers, "_gui", return_value=object()):
            return view_providers.reparar_viewprovider(obj)

    def test_puerta_recibe_el_viewprovider_de_puerta(self):
        from freecad.vdo.ui.view_provider_base import ViewProviderPuerta

        obj = _ObjetoFalso("Puerta_Vista", FIRMA_PUERTA)

        proxy = self._reparar(obj)

        self.assertIsInstance(proxy, ViewProviderPuerta)
        self.assertIs(obj.ViewObject.Proxy, proxy)

    def test_cajon_sigue_recibiendo_el_viewprovider_de_cajon(self):
        from freecad.vdo.ui.view_provider_base import ViewProviderCajon, ViewProviderPuerta

        obj = _ObjetoFalso("Cajon_Vista", FIRMA_CAJON)

        proxy = self._reparar(obj)

        self.assertIsInstance(proxy, ViewProviderCajon)
        self.assertNotIsInstance(proxy, ViewProviderPuerta)

    def test_predicado_puerta_distingue_puerta_de_cajon(self):
        from freecad.vdo.core.view_base import _es_puerta

        self.assertTrue(_es_puerta(_ObjetoFalso("P", FIRMA_PUERTA)))
        self.assertFalse(_es_puerta(_ObjetoFalso("C", FIRMA_CAJON)))


if __name__ == "__main__":
    unittest.main()
