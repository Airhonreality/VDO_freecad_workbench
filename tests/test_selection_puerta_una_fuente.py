"""Ronda 8 (residuo de la ronda 7): el puente de selección usa el predicado de puerta del motor.

Antes, ui/selection_bridge repetía la firma de puerta (TipoSistema, SentidoApertura,
HardwareSKU) en vez de usar core/view_base._es_puerta. Dos sitios con la misma regla pueden
divergir. La prueba fija que la clasificación de puerta sale del predicado del motor.
"""

from __future__ import annotations

import unittest
from unittest import mock

from tests.soporte.requisitos import requiere_freecad

FIRMA_PUERTA = {"TipoSistema": "Batiente Vertical", "SentidoApertura": "Derecha",
                "HardwareSKU": "SKU-X"}


class _ObjetoFalso:
    """Objeto sin Proxy: obliga a la clasificación por propiedades de firma."""

    def __init__(self, nombre, propiedades):
        self.Name = nombre
        for clave, valor in propiedades.items():
            setattr(self, clave, valor)


@requiere_freecad
class SeleccionPuertaUnaFuenteTests(unittest.TestCase):
    def _clasificar(self, obj):
        from freecad.vdo.ui.selection_bridge import VDOSelectionBridge
        return VDOSelectionBridge().classify_object(obj)

    def test_firma_de_puerta_se_clasifica_como_puerta(self):
        from freecad.vdo.ui.selection_bridge import VDOSelectionBridge
        obj = _ObjetoFalso("Puerta_Sel", FIRMA_PUERTA)
        self.assertEqual(self._clasificar(obj), VDOSelectionBridge.TARGET_PUERTA)

    def test_el_predicado_del_motor_decide_si_es_puerta(self):
        # Con la firma completa pero el predicado del motor en falso, no es puerta.
        from freecad.vdo.ui.selection_bridge import VDOSelectionBridge
        obj = _ObjetoFalso("Puerta_Rechazada", FIRMA_PUERTA)
        with mock.patch("freecad.vdo.ui.selection_bridge._es_puerta", return_value=False):
            self.assertNotEqual(self._clasificar(obj), VDOSelectionBridge.TARGET_PUERTA)

    def test_el_predicado_del_motor_puede_aceptar_otra_firma(self):
        # Otra firma, otro caso: un objeto sin la firma completa es puerta si el motor lo dice.
        from freecad.vdo.ui.selection_bridge import VDOSelectionBridge
        obj = _ObjetoFalso("Otro_Aceptado", {"TipoSistema": "Corredera"})
        with mock.patch("freecad.vdo.ui.selection_bridge._es_puerta", return_value=True):
            self.assertEqual(self._clasificar(obj), VDOSelectionBridge.TARGET_PUERTA)


if __name__ == "__main__":
    unittest.main()
