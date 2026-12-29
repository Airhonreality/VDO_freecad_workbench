"""B35-01 (D-47b, ronda 38): Aplicar con posiciones no válidas no cambia el vano ni su fila.

Un texto inválido se avisa y no emite el cambio: la fila Subdivisión conserva su valor. La
validación es la única de core/layout_posiciones.py, con el alto y el espesor reales del vano.
Dos textos inválidos distintos (no numérico y fuera del vano) y un control válido.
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


def _celda_raiz(alto):
    """Celda raíz real (ResolvedCell) de un vano 1x1 de ancho y alto dados."""
    from freecad.vdo.core.layout_matriz import Layout
    from freecad.vdo.core.layout_resolucion import resolve_layout

    return next(resolve_layout(Layout(), ANCHO_VANO, alto, ESPESOR).walk_cells())


@requiere_freecad
@requiere_qt
class AplicarPosicionesInvalidasTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        parche_sys = mock.patch.dict(sys.modules, _stubs_addon_nesting())
        parche_sys.start()
        self.addCleanup(parche_sys.stop)
        modulo = importlib.import_module("freecad.vdo.ui.inspector_pagina_vano")
        self.pagina = modulo.PaginaVano()
        self.addCleanup(self.pagina.deleteLater)
        self.pagina.cargar_vano_cell(_celda_raiz(ALTO_VANO), fondo=550.0, espesor=ESPESOR)

        self.emitidos = []
        self.pagina.sigHabitanteCambiado.connect(
            lambda tipo, cfg: self.emitidos.append((tipo, cfg)))
        self.avisos = []
        aviso = mock.patch.object(
            modulo, "avisar_medida_invalida",
            side_effect=lambda padre, mensaje: self.avisos.append(mensaje))
        aviso.start()
        self.addCleanup(aviso.stop)
        self.etiqueta_inicial = self.pagina.lbl_subdiv.text()

    def _aplicar_posiciones(self, texto):
        self.pagina.btn_dock["subdividir"].setChecked(True)
        indice = next(i for i in range(self.pagina.combo_dist.count())
                      if "Posiciones" in self.pagina.combo_dist.itemText(i))
        self.pagina.combo_dist.setCurrentIndex(indice)
        self.pagina.edit_posiciones.setText(texto)
        self.pagina._aplicar_subdivision()

    def test_texto_no_numerico_no_aplica_nada(self):
        self._aplicar_posiciones("abc")
        self.assertEqual(self.emitidos, [], "un texto inválido no debe emitir el cambio")
        self.assertEqual(self.pagina.lbl_subdiv.text(), self.etiqueta_inicial)
        self.assertEqual(len(self.avisos), 1, "el error se muestra al usuario")

    def test_posicion_fuera_del_vano_no_aplica_nada(self):
        self._aplicar_posiciones("9999")
        self.assertEqual(self.emitidos, [], "una posición fuera del vano no debe emitir")
        self.assertEqual(self.pagina.lbl_subdiv.text(), self.etiqueta_inicial)
        self.assertEqual(len(self.avisos), 1)

    def test_posiciones_validas_si_aplican(self):
        # Control: con texto válido sí se emite, y la fila muestra eje y número de tramos.
        self._aplicar_posiciones("300; 1200")
        self.assertEqual(self.avisos, [])
        self.assertEqual(len(self.emitidos), 1)
        tipo, cfg = self.emitidos[0]
        self.assertEqual(tipo, "subdividir")
        self.assertEqual(cfg["modo"], "posiciones")
        # Dos posiciones dan tres tramos.
        self.assertTrue(self.pagina.lbl_subdiv.text().startswith("Y "))
        self.assertTrue(self.pagina.lbl_subdiv.text().endswith(" 3"))


if __name__ == "__main__":
    unittest.main()
