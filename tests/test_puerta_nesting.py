"""QA-D14 (efecto colateral documentado): la hoja de puerta entra en el nesting, modo "todo".

NestingDialog toma todos los objetos con VDO_Tipo del documento. La hoja (PuertaFeature) lo
tiene, así que el nesting la recibe. Esta prueba fija:

- El nesting recibe la hoja (ShapePreparer la prepara) y con su material melamina_standar.
- El flujo termina por la vía de éxito: no hay error ni aviso crítico.

El addon Nesting Workbench no está instalado en el entorno de pruebas: se sustituye por stubs
solo durante el import (mismo patrón que tests/test_nesting_workflow_init.py). El núcleo de
nesting (nest) se sustituye por un doble que registra las piezas recibidas y devuelve un tablero.
"""

import importlib
import json
import sys
import types
import unittest
from unittest import mock

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from freecad.vdo.datos.valores import MELAMINA_ESTANDAR
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

_DOC = "DocNestingD14"


class _Grupo:
    """ParamGet en memoria (no toca las preferencias del usuario)."""

    def __init__(self):
        self.valores = {}

    def GetString(self, clave, defecto=""):
        return self.valores.get(clave, defecto)

    def SetString(self, clave, valor):
        self.valores[clave] = valor

    def RemString(self, clave):
        self.valores.pop(clave, None)


class _Registro:
    """Lo que recibe el doble del addon: piezas preparadas y piezas que entran en nest()."""

    def __init__(self):
        self.preparadas = []
        self.nest_partes = []


def _stubs_addon(registro):
    nombres = ["freecad.nestingworkbench", "freecad.nestingworkbench.Tools",
               "freecad.nestingworkbench.Tools.Nesting",
               "freecad.nestingworkbench.Tools.Nesting.nesting_logic",
               "freecad.nestingworkbench.Tools.Nesting.shape_preparer", "FreeCADGui"]
    stubs = {n: types.ModuleType(n) for n in nombres}

    class _ShapePreparer:
        def __init__(self, doc, opciones):
            self.doc = doc

        def prepare_shape(self, obj, quantity=1, rotation_steps=4, up_direction="Z+"):
            registro.preparadas.append(obj)
            return obj.Shape.copy()

    def _nest(parts, **kwargs):
        registro.nest_partes = list(parts)
        # Un tablero con la pieza colocada: el flujo llega a la vía de éxito del workflow.
        tablero = types.SimpleNamespace(
            used_area=1.0, width=2440.0, height=1830.0, parts=list(parts),
            draw=lambda *args, **kw: None)
        return [tablero], [], [], 0.0

    stubs["freecad.nestingworkbench.Tools.Nesting.shape_preparer"].ShapePreparer = _ShapePreparer
    stubs["freecad.nestingworkbench.Tools.Nesting.nesting_logic"].nest = _nest
    return stubs


@requiere_freecad
@requiere_qt
class NestingRecibeLaHojaTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        self.doc = App.newDocument(_DOC)
        from freecad.vdo.cad.puerta import make_puerta
        self.puerta = make_puerta(self.doc, {
            "nombre": "Puerta_D14", "tipo_sistema": "Batiente Vertical",
            "tipo_montaje": "Parche", "sentido_apertura": "Izquierda",
            "sistema_apertura": APERTURA_TIRADOR, "hardware_sku": "",
            "ancho": 400.0, "alto": 700.0, "espesor": 18,
            "pos_x": 100.0, "pos_y": 0.0, "pos_z": 50.0})
        self.doc.recompute()
        App.setActiveDocument(_DOC)

        self.registro = _Registro()
        parche_sys = mock.patch.dict(sys.modules, _stubs_addon(self.registro))
        parche_sys.start()
        self.addCleanup(parche_sys.stop)
        # Fuerza reimportar el workflow con los stubs (otras pruebas pueden haberlo cargado).
        sys.modules.pop("freecad.vdo.ui.nesting_workflow", None)
        self.wf = importlib.import_module("freecad.vdo.ui.nesting_workflow")

        from freecad.vdo.core import nesting_presets as NP
        parche_prefs = mock.patch.object(NP.NestingPresetManager, "get_prefs",
                                         return_value=_Grupo())
        parche_prefs.start()
        self.addCleanup(parche_prefs.stop)

    def tearDown(self):
        App.closeDocument(_DOC)

    def test_nesting_todo_recibe_la_hoja_con_su_material(self):
        from freecad.vdo.qt_compat import QtWidgets
        dlg = self.wf.NestingDialog()
        self.addCleanup(dlg.deleteLater)
        self.assertTrue(dlg.radio_todo.isChecked())

        with mock.patch.object(QtWidgets.QMessageBox, "information") as info, \
                mock.patch.object(QtWidgets.QMessageBox, "critical") as critico, \
                mock.patch.object(QtWidgets.QMessageBox, "warning") as aviso:
            dlg.execute_nesting()

        self.assertEqual(critico.call_count, 0, "el nesting lanzó un error crítico")
        self.assertEqual(aviso.call_count, 0, "el nesting avisó de piezas vacías")
        self.assertEqual(info.call_count, 1, "el flujo no llegó a la vía de éxito")
        self.assertEqual(len(self.registro.nest_partes), 1)
        self.assertIs(self.registro.preparadas[0], self.puerta)
        self.assertEqual(str(self.puerta.VDO_Material_Ref), MELAMINA_ESTANDAR)
        pieza = json.loads(self.puerta.VDO_Paneles_JSON)[0]
        self.assertEqual(pieza["material_ref"], MELAMINA_ESTANDAR)
        self.assertEqual(pieza["cantos"], {"norte": "FX", "sur": "FX",
                                           "este": "FX", "oeste": "FX"})


if __name__ == "__main__":
    unittest.main()
