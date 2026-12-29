"""D-23 (ronda 32): el formulario de subdivisión ofrece el modo "Posiciones" y su campo de alturas.

El formulario no valida. Entrega el modo y el texto tal cual, y la validación es la única de
core/layout_posiciones.py (ver tests/test_subdivision_posiciones_inspector.py). Aquí se prueba
la especificación y lo que entrega PaginaVano; el recorrido completo va en
tests/test_subdivision_posiciones_integracion.py.
"""

from __future__ import annotations

import importlib
import os
import sys
import types
import unittest
from unittest import mock

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_qt

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _stubs_addon_nesting() -> dict:
    """Stubs del addon nesting para importar inspector_pagina_vano fuera de FreeCAD GUI."""
    nombres = ["freecad.nestingworkbench", "freecad.nestingworkbench.Tools",
               "freecad.nestingworkbench.Tools.Nesting",
               "freecad.nestingworkbench.Tools.Nesting.nesting_logic",
               "freecad.nestingworkbench.Tools.Nesting.shape_preparer", "FreeCADGui"]
    stubs = {n: types.ModuleType(n) for n in nombres}
    stubs["freecad.nestingworkbench.Tools.Nesting.nesting_logic"].nest = None
    stubs["freecad.nestingworkbench.Tools.Nesting.shape_preparer"].ShapePreparer = None
    return stubs


class FormularioPosicionesEspecificacionTests(unittest.TestCase):
    def test_la_especificacion_tiene_modo_y_campo_de_posiciones(self):
        from freecad.vdo.datos.formularios import PANEL_SUBDIVISION

        claves = {espec["clave"]: espec for _etiqueta, espec in PANEL_SUBDIVISION}
        self.assertIn("posiciones", claves)
        self.assertEqual(claves["posiciones"]["tipo"], "texto")
        self.assertEqual(claves["posiciones"].get("valor_defecto", ""), "")
        textos_modo = [texto for texto, _dato in claves["modo"]["items"]]
        self.assertTrue(any("Posiciones" in texto for texto in textos_modo))
        self.assertTrue(any("Equitativo" in texto for texto in textos_modo))
        self.assertEqual(textos_modo[0], "Equitativo (1/N)")

    def test_la_etiqueta_del_campo_dice_el_separador(self):
        # B35-02 (ronda 38): el separador debe verse en la etiqueta, no solo en el tooltip.
        from freecad.vdo.datos.formularios import PANEL_SUBDIVISION

        etiquetas = {espec["clave"]: etiqueta for etiqueta, espec in PANEL_SUBDIVISION}
        self.assertIn(";", etiquetas["posiciones"])


@requiere_qt
class FormularioPosicionesPaginaTests(unittest.TestCase):
    def setUp(self):
        qapplication()
        parche_sys = mock.patch.dict(sys.modules, _stubs_addon_nesting())
        parche_sys.start()
        self.addCleanup(parche_sys.stop)
        self.pagina = importlib.import_module(
            "freecad.vdo.ui.inspector_pagina_vano").PaginaVano()
        self.addCleanup(self.pagina.deleteLater)

    def _elegir_modo_posiciones(self):
        indice = next(i for i in range(self.pagina.combo_dist.count())
                      if "Posiciones" in self.pagina.combo_dist.itemText(i))
        self.pagina.combo_dist.setCurrentIndex(indice)

    def test_el_formulario_entrega_modo_y_texto(self):
        self.pagina.btn_dock["subdividir"].setChecked(True)
        self._elegir_modo_posiciones()
        self.pagina.edit_posiciones.setText("300; 1200")
        cfg = self.pagina.get_habitante_config()
        self.assertEqual(cfg["modo"], "posiciones")
        self.assertEqual(cfg["posiciones_texto"], "300; 1200")

    def test_el_modo_equitativo_sigue_entregando_partes(self):
        self.pagina.btn_dock["subdividir"].setChecked(True)
        self.pagina.combo_dist.setCurrentIndex(0)
        self.pagina.spin_n_partes.setValue(3)
        cfg = self.pagina.get_habitante_config()
        self.assertEqual(cfg["modo"], "equitativo")
        self.assertEqual(cfg["n_partes"], 3)


if __name__ == "__main__":
    unittest.main()
