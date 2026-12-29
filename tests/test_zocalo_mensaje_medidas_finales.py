"""R19-04 (ronda 19): el mensaje del zócalo informa de las medidas finales, no de la factoría.

Causa: make_zocalo imprimía "creado (ancho × fondo × alto)" al terminar la factoría, es decir antes
de que el panel se aceptara. Con el ancho de 6000 escrito en el panel, el mensaje seguía diciendo
600 × 580 × 100 (valores por defecto de la configuración).

Corrección: la factoría no imprime resumen; el texto se genera con las medidas que el objeto tiene
al aceptar el panel (mensaje_zocalo, en core/zocalo_core.py). Se comprueba con dos medidas.
"""

from __future__ import annotations

import types
import unittest
from unittest import mock

import FreeCAD as App

from freecad.vdo.cad import zocalo as zocalo_cad
from tests.soporte.requisitos import requiere_freecad


class _ConsolaEspia:
    def __init__(self):
        self.mensajes = []

    def PrintMessage(self, texto):  # noqa: N802 - nombre de la API de FreeCAD
        self.mensajes.append(texto)

    def __getattr__(self, nombre):
        return getattr(App.Console, nombre)


@requiere_freecad
class MensajeZocaloTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestZocaloMensaje")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_la_factoria_no_informa_con_los_valores_de_configuracion(self):
        consola = _ConsolaEspia()
        app_espia = types.SimpleNamespace(
            Console=consola, GuiUp=False, Vector=App.Vector, Placement=App.Placement,
            Rotation=App.Rotation)
        with mock.patch.object(zocalo_cad, "_get_app", return_value=app_espia):
            zocalo_cad.make_zocalo(self.doc, {"nombre": "Zoc_factoria", "ancho": 6000.0,
                                              "fondo": 580.0, "alto_zocalo": 100.0})
        self.assertEqual([m for m in consola.mensajes if "creado" in m], [])

    def test_el_mensaje_usa_las_medidas_finales_con_dos_medidas(self):
        from freecad.vdo.core.zocalo_core import mensaje_zocalo
        self.assertIn("6000 × 580 × 100", mensaje_zocalo("Zocalo", 6000.0, 580.0, 100.0))
        self.assertIn("4200 × 450 × 120", mensaje_zocalo("Zocalo", 4200.0, 450.0, 120.0))

    def test_el_mensaje_no_repite_los_valores_por_defecto(self):
        from freecad.vdo.core.zocalo_core import mensaje_zocalo
        texto = mensaje_zocalo("Zocalo", 6000.0, 580.0, 100.0)
        self.assertNotIn("600 ", texto)


if __name__ == "__main__":
    unittest.main()
