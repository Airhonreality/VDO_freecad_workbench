"""R36-04 (ronda 39): un módulo nuevo no hereda el nombre de otro borrado en la sesión.

FreeCAD libera el Name de un objeto al borrarlo y lo reutiliza en el siguiente addObject. El
generador de nombres de creación (creacion._nombre_unico) solo miraba los objetos vivos, así que
un panel nuevo recibía el nombre de un duplicado borrado (Panel_Base_005 en la ronda 36).
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.creacion import crear_modulo_interactivo
from tests.soporte.requisitos import requiere_freecad


@requiere_freecad
class NombreNoReutilizadoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestNombreNoReutilizado")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _crear_panel(self, nombre="Panel_Base"):
        # Sin panel ni colocación interactiva: el módulo se confirma en el origen.
        return crear_modulo_interactivo("panel_estandar", {"nombre": nombre})

    def test_crear_borrar_y_crear_da_nombres_distintos(self):
        primero = self._crear_panel()
        self.assertEqual(primero.Name, "Panel_Base")
        nombre_borrado = primero.Name
        self.doc.removeObject(nombre_borrado)
        self.doc.recompute()

        segundo = self._crear_panel()

        self.assertNotEqual(segundo.Name, nombre_borrado)

    def test_hueco_intermedio_no_se_reutiliza(self):
        # Tres paneles; se borra el del medio. El nuevo no toma ni el nombre borrado ni los vivos.
        _a = self._crear_panel()
        b = self._crear_panel()
        _c = self._crear_panel()
        nombres_vivos_y_borrado = {o.Name for o in self.doc.Objects} | {b.Name}
        nombre_borrado = b.Name
        self.doc.removeObject(nombre_borrado)
        self.doc.recompute()

        nuevo = self._crear_panel()

        self.assertNotEqual(nuevo.Name, nombre_borrado)
        self.assertNotIn(nuevo.Name, nombres_vivos_y_borrado)


if __name__ == "__main__":
    unittest.main()
