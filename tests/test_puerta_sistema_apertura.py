"""Regresión: la puerta acepta la etiqueta de UI del sistema de apertura (defecto QA GUI).

La especificación de módulos y el comando de la barra pasan "Tirador Tradicional"
(etiqueta) en vez de la clave del contrato ("tirador"). Antes, make_puerta asignaba el
valor tal cual a una enumeración y lanzaba ValueError: la puerta no se podía crear.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.cad.puerta import make_puerta
from tests.soporte.requisitos import requiere_freecad


@requiere_freecad
class SistemaAperturaPuertaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestPuertaApertura")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _cfg(self, sistema):
        return {"nombre": "Puerta_T", "tipo_sistema": "Batiente Vertical",
                "tipo_montaje": "Parche", "sentido_apertura": "Izquierda",
                "sistema_apertura": sistema, "hardware_sku": "", "vdo_vano_id": "",
                "ancho": 400.0, "alto": 700.0, "espesor": 18,
                "pos_x": 0.0, "pos_y": 0.0, "pos_z": 0.0,
                "anclaje": "inferior_izquierda_frente"}

    def test_etiqueta_de_ui_se_normaliza_a_clave(self):
        obj = make_puerta(self.doc, self._cfg("Tirador Tradicional"))
        self.assertEqual(obj.SistemaApertura, "tirador")

    def test_clave_del_contrato_se_mantiene(self):
        obj = make_puerta(self.doc, self._cfg("gola_aluminio"))
        self.assertEqual(obj.SistemaApertura, "gola_aluminio")
