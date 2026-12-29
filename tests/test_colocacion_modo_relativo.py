"""R16-02 (ronda 17): Relativo y Global son un solo modo de colocación.
R17-02 (ronda 18): las casillas de Draft existen solo después de Snapper.getPoint.

El panel de coordenadas es el de Draft (Gui.draftToolBar), con dos casillas independientes:
isRelative e isGlobal. Con las dos marcadas, Draft muestra "Global ΔX", que no describe el modo
de la colocación. La colocación VDO empieza en Relativo y, mientras dura, marcar una casilla
desmarca la otra. Al terminar o cancelar se retira la vinculación.

Draft crea esas casillas al montar su panel dentro de Snapper.getPoint (pointUi -> taskUi ->
setupToolBar). El snapper falso hace lo mismo: `montar` son los valores de partida de las casillas,
o None si la barra no las ofrece (sin panel de Draft con casillas).

Las casillas son falsas (sin Qt) con la misma señal `toggled` que emite QCheckBox. La etiqueta
de Draft no se prueba aquí: es texto de FreeCAD y se valida en GUI.
"""

from __future__ import annotations

import types
import unittest

import FreeCAD as App

from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui import placement
from tests.soporte.requisitos import requiere_freecad


class _Senal:
    """Señal falsa con connect/disconnect, como la `toggled` de QCheckBox."""

    def __init__(self):
        self.manejadores = []

    def connect(self, manejador):
        self.manejadores.append(manejador)

    def disconnect(self, manejador):
        self.manejadores.remove(manejador)


class _Casilla:
    """Casilla falsa: emite `toggled` solo cuando el estado cambia, como Qt."""

    def __init__(self, marcada):
        self._marcada = bool(marcada)
        self.toggled = _Senal()

    def isChecked(self):
        return self._marcada

    def setChecked(self, valor):
        valor = bool(valor)
        if valor == self._marcada:
            return
        self._marcada = valor
        for manejador in list(self.toggled.manejadores):
            manejador(valor)


class _SnapperFalso:
    """Snapper falso: como Draft, monta sus casillas dentro de getPoint (si `montar` no es None)."""

    def __init__(self, barra, montar):
        self.barra = barra
        self.montar = montar  # (relativo, global) de partida, o None si no hay casillas
        self.callback = None

    def getPoint(self, last=None, callback=None, movecallback=None, title=None, **_kw):
        if callback is None:  # Snapper.getPoint() sin argumentos: cancela
            return
        if self.montar is not None:
            self.barra.isRelative = _Casilla(self.montar[0])
            self.barra.isGlobal = _Casilla(self.montar[1])
        self.callback = callback


class _GuiFalsa:
    def __init__(self, snapper, barra):
        self.Snapper = snapper
        self.draftToolBar = barra
        self.ActiveDocument = types.SimpleNamespace(ActiveView=object())

    def getMainWindow(self):
        return None


@requiere_freecad
class ModoRelativoUnicoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestModoRelativoUnico")
        App.setActiveDocument(self.doc.Name)
        self._gui_anterior = placement.Gui

    def tearDown(self):
        placement.Gui = self._gui_anterior
        App.closeDocument(self.doc.Name)

    def _iniciar(self, montar, on_cancel=None):
        """Inicia una colocación con la barra falsa. La barra empieza vacía, como Draft antes de
        montar su panel. El Gui falso queda activo hasta tearDown, porque terminar o cancelar
        también lo usa. Devuelve (snapper, obj, barra)."""
        obj = crear_modulo_interactivo("panel_estandar", {"nombre": "Panel_Modo"})
        barra = types.SimpleNamespace()
        snapper = _SnapperFalso(barra, montar)
        placement.Gui = _GuiFalsa(snapper, barra)
        placement.iniciar_colocacion(obj, on_done=lambda: None, on_cancel=on_cancel)
        return snapper, obj, barra

    def _estado(self, barra):
        return (barra.isRelative.isChecked(), barra.isGlobal.isChecked())

    def test_por_defecto_queda_solo_relativo_aunque_estuvieran_las_dos(self):
        _snapper, _obj, barra = self._iniciar(montar=(True, True))
        self.assertEqual(self._estado(barra), (True, False))

    def test_sin_ninguna_marcada_queda_solo_relativo(self):
        _snapper, _obj, barra = self._iniciar(montar=(False, False))
        self.assertEqual(self._estado(barra), (True, False))

    def test_marcar_global_desmarca_relativo_y_al_reves(self):
        _snapper, _obj, barra = self._iniciar(montar=(False, False))
        self.assertEqual(self._estado(barra), (True, False))

        barra.isGlobal.setChecked(True)
        self.assertEqual(self._estado(barra), (False, True))

        barra.isRelative.setChecked(True)
        self.assertEqual(self._estado(barra), (True, False))

    def test_al_terminar_se_retira_la_exclusion(self):
        snapper, _obj, barra = self._iniciar(montar=(False, False))
        snapper.callback(App.Vector(0, 0, 0))  # colocación terminada: _finalizar
        self.assertEqual(barra.isRelative.toggled.manejadores, [])
        self.assertEqual(barra.isGlobal.toggled.manejadores, [])
        barra.isGlobal.setChecked(True)  # fuera de la colocación, las dos pueden estar marcadas
        self.assertEqual(self._estado(barra), (True, True))

    def test_al_cancelar_se_retira_la_exclusion(self):
        snapper, _obj, barra = self._iniciar(montar=(False, False))
        snapper.callback(None)  # cancelada: _cancelar
        self.assertEqual(barra.isRelative.toggled.manejadores, [])
        self.assertEqual(barra.isGlobal.toggled.manejadores, [])

    def test_cancelar_desde_draft_llama_on_cancel(self):
        llamadas = []
        snapper, _obj, _barra = self._iniciar(
            montar=(False, False), on_cancel=lambda: llamadas.append("cancel"))
        snapper.callback(None)  # Draft cancela (Esc en su panel)
        self.assertEqual(llamadas, ["cancel"])

    def test_sin_casillas_draft_monta_su_panel_y_no_cae_al_fallback(self):
        # Draft sin isRelative/isGlobal en la barra: VDO no finge el modo, pero sí muestra su panel.
        obj = crear_modulo_interactivo("panel_estandar", {"nombre": "Panel_Sin_Casillas"})
        barra = types.SimpleNamespace()
        snapper = _SnapperFalso(barra, montar=None)
        placement.Gui = _GuiFalsa(snapper, barra)
        colocador = placement.ColocadorModulo(obj, on_done=lambda: None, on_cancel=lambda: None)
        self.assertTrue(colocador.iniciar())
        self.assertEqual(colocador._medio, "draft")
        self.assertIsNotNone(snapper.callback)
        self.assertFalse(hasattr(barra, "isRelative"))


if __name__ == "__main__":
    unittest.main()
