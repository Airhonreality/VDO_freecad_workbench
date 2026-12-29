"""B35-03 (ronda 38): el panel Subdiv muestra el estado del vano seleccionado, no el del último panel.

La fuente del estado es la celda de la matriz (eje, partes, posiciones). Un vano vacío muestra el
modo por defecto del formulario y la fila Subdivisión "—"; volver a un vano subdividido restaura
su estado. Se prueba con matrices reales (Layout y resolve_layout), como en
tests/test_layout_posiciones_subdivision.py.
"""

from __future__ import annotations

import importlib
import os
import sys
import types
import unittest
from unittest import mock

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ANCHO_VANO = 472.0
ALTO_VANO = 2214.0
ESPESOR = 18.0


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


def _celda_raiz(layout):
    """Celda raíz resuelta (ResolvedCell) de una matriz 1x1."""
    from freecad.vdo.core.layout_resolucion import resolve_layout

    return resolve_layout(layout, ANCHO_VANO, ALTO_VANO, ESPESOR).cells[0]


def _vano_con_posiciones(posiciones):
    from freecad.vdo.core.layout_matriz import Layout

    layout = Layout()
    layout.set_split_posiciones(layout.get_cell(0, 0), posiciones, ALTO_VANO, ESPESOR)
    return _celda_raiz(layout)


def _vano_vacio():
    from freecad.vdo.core.layout_matriz import Layout

    return _celda_raiz(Layout())


def _vano_equitativo(partes):
    from freecad.vdo.core.layout_matriz import Layout
    from freecad.vdo.core.layout_modelo import AXIS_Y

    layout = Layout()
    layout.set_split(layout.get_cell(0, 0), AXIS_Y, partes)
    return _celda_raiz(layout)


@requiere_freecad
@requiere_qt
class EstadoSubdivisionPorVanoTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        parche_sys = mock.patch.dict(sys.modules, _stubs_addon_nesting())
        parche_sys.start()
        self.addCleanup(parche_sys.stop)
        modulo = importlib.import_module("freecad.vdo.ui.inspector_pagina_vano")
        self.pagina = modulo.PaginaVano()
        self.addCleanup(self.pagina.deleteLater)

    def _cargar(self, celda):
        self.pagina.cargar_vano_cell(celda, fondo=550.0, espesor=ESPESOR)

    def _modo(self):
        return "posiciones" if "Posiciones" in self.pagina.combo_dist.currentText() else "equitativo"

    def test_vano_vacio_tras_vano_con_posiciones_muestra_el_defecto(self):
        self._cargar(_vano_con_posiciones([300.0, 1200.0]))
        self.assertEqual(self._modo(), "posiciones", "precondición: el vano A tiene posiciones")

        self._cargar(_vano_vacio())
        self.assertEqual(self._modo(), "equitativo")
        self.assertEqual(self.pagina.edit_posiciones.text(), "")
        self.assertEqual(self.pagina.spin_n_partes.value(), 2)
        self.assertEqual(self.pagina.lbl_subdiv.text(), "—")

    def test_volver_al_vano_con_posiciones_restaura_su_estado(self):
        self._cargar(_vano_con_posiciones([300.0, 1200.0]))
        self._cargar(_vano_vacio())
        self._cargar(_vano_con_posiciones([300.0, 1200.0]))
        self.assertEqual(self._modo(), "posiciones")
        self.assertEqual(self.pagina.edit_posiciones.text(), "300; 1200")
        self.assertTrue(self.pagina.lbl_subdiv.text().endswith(" 3"))

    def test_vano_equitativo_muestra_su_numero_de_partes(self):
        self._cargar(_vano_equitativo(3))
        self.assertEqual(self._modo(), "equitativo")
        self.assertEqual(self.pagina.spin_n_partes.value(), 3)
        self.assertEqual(self.pagina.edit_posiciones.text(), "")
        self.assertTrue(self.pagina.lbl_subdiv.text().endswith(" 3"))


if __name__ == "__main__":
    unittest.main()
