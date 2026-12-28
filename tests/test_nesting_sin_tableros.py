"""QA-D24: nesting sin ningun tablero no debe dividir por cero ni dibujar capas vacias.

Si ninguna pieza cabe en el tablero, nest() devuelve sheets vacio. El flujo debe avisar
al usuario y terminar antes de dibujar layouts (antes: ZeroDivisionError capturado en
el except generico, con las capas ya creadas).
"""

import importlib
import os
import sys
import types
import unittest
from unittest import mock

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from freecad.vdo import qt_compat  # noqa: E402


def _stubs_addon_nesting() -> dict:
    nombres = ["freecad.nestingworkbench", "freecad.nestingworkbench.Tools",
               "freecad.nestingworkbench.Tools.Nesting",
               "freecad.nestingworkbench.Tools.Nesting.nesting_logic",
               "freecad.nestingworkbench.Tools.Nesting.shape_preparer", "FreeCADGui"]
    stubs = {n: types.ModuleType(n) for n in nombres}
    stubs["freecad.nestingworkbench.Tools.Nesting.nesting_logic"].nest = None
    stubs["freecad.nestingworkbench.Tools.Nesting.shape_preparer"].ShapePreparer = None
    return stubs


@requiere_freecad
@requiere_qt
class NestingSinTablerosTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        parche_sys = mock.patch.dict(sys.modules, _stubs_addon_nesting())
        parche_sys.start()
        self.addCleanup(parche_sys.stop)
        self.wf = importlib.import_module("freecad.vdo.ui.nesting_workflow")

    def _dialogo_falso(self):
        """Sustituto de NestingDialog con nest() que no coloca ninguna pieza."""
        dlg = mock.MagicMock()
        dlg.mode = "todo"
        dlg.selected_parts = ["pieza"]
        dlg._preparar_formas.return_value = ["forma"]
        dlg._leer_parametros.return_value = (2440, 1220, 2, "Physics", 1)
        dlg._ejecutar_nesting.return_value = ([], ["pieza"], [], 0.0)
        return dlg

    def test_sin_tableros_avisa_y_no_dibuja_layouts(self):
        dlg = self._dialogo_falso()
        QtWidgets = qt_compat.QtWidgets
        with mock.patch.object(QtWidgets.QMessageBox, "warning") as aviso, \
             mock.patch.object(QtWidgets.QMessageBox, "information") as ok:
            self.wf.NestingDialog.execute_nesting_async(dlg)
        aviso.assert_called_once()
        ok.assert_not_called()
        dlg._dibujar_layouts.assert_not_called()


if __name__ == "__main__":
    unittest.main()
