"""R16-02 (ronda 17): Relativo y Global son un solo modo de colocación.

El panel de coordenadas es el de Draft (Gui.draftToolBar), con dos casillas independientes:
isRelative e isGlobal. Con las dos marcadas, Draft muestra "Global ΔX", que no describe el modo
de la colocación. La colocación VDO empieza en Relativo y, mientras dura, marcar una casilla
desmarca la otra. Al terminar o cancelar se retira la vinculación.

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
    """Snapper falso: guarda el estado de las casillas al iniciar y el callback de la colocación."""

    def __init__(self, barra):
        self.barra = barra
        self.estado_al_iniciar = None
        self.callback = None

    def getPoint(self, last=None, callback=None, movecallback=None, title=None, **_kw):
        if callback is None:  # Snapper.getPoint() sin argumentos: cancela
            return
        self.estado_al_iniciar = (self.barra.isRelative.isChecked(),
                                  self.barra.isGlobal.isChecked())
        self.callback = callback


class _GuiFalsa:
    def __init__(self, snapper, barra):
        self.Snapper = snapper
        self.draftToolBar = barra
        self.ActiveDocument = types.SimpleNamespace(ActiveView=object())

    def getMainWindow(self):
        return None


def _barra(relativo, global_):
    return types.SimpleNamespace(isRelative=_Casilla(relativo), isGlobal=_Casilla(global_))


@requiere_freecad
class ModoRelativoUnicoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestModoRelativoUnico")
        App.setActiveDocument(self.doc.Name)
        self._gui_anterior = placement.Gui

    def tearDown(self):
        placement.Gui = self._gui_anterior
        App.closeDocument(self.doc.Name)

    def _iniciar(self, barra):
        """Inicia una colocación con la barra falsa. El Gui falso queda activo hasta tearDown,
        porque terminar o cancelar también lo usa."""
        obj = crear_modulo_interactivo("panel_estandar", {"nombre": "Panel_Modo"})
        snapper = _SnapperFalso(barra)
        placement.Gui = _GuiFalsa(snapper, barra)
        placement.iniciar_colocacion(obj, on_done=lambda: None, on_cancel=lambda: None)
        return snapper, obj

    def test_por_defecto_queda_solo_relativo_aunque_estuvieran_las_dos(self):
        snapper, _obj = self._iniciar(_barra(relativo=True, global_=True))
        self.assertEqual(snapper.estado_al_iniciar, (True, False))

    def test_sin_ninguna_marcada_queda_solo_relativo(self):
        snapper, _obj = self._iniciar(_barra(relativo=False, global_=False))
        self.assertEqual(snapper.estado_al_iniciar, (True, False))

    def test_marcar_global_desmarca_relativo_y_al_reves(self):
        barra = _barra(relativo=False, global_=False)
        snapper, _obj = self._iniciar(barra)
        self.assertEqual((barra.isRelative.isChecked(), barra.isGlobal.isChecked()), (True, False))

        barra.isGlobal.setChecked(True)
        self.assertEqual((barra.isRelative.isChecked(), barra.isGlobal.isChecked()), (False, True))

        barra.isRelative.setChecked(True)
        self.assertEqual((barra.isRelative.isChecked(), barra.isGlobal.isChecked()), (True, False))

    def test_al_terminar_se_retira_la_exclusion(self):
        barra = _barra(relativo=False, global_=False)
        snapper, obj = self._iniciar(barra)
        snapper.callback(App.Vector(0, 0, 0))  # colocación terminada: _finalizar
        self.assertEqual(barra.isRelative.toggled.manejadores, [])
        self.assertEqual(barra.isGlobal.toggled.manejadores, [])
        barra.isGlobal.setChecked(True)  # fuera de la colocación, las dos pueden estar marcadas
        self.assertEqual((barra.isRelative.isChecked(), barra.isGlobal.isChecked()), (True, True))

    def test_al_cancelar_se_retira_la_exclusion(self):
        barra = _barra(relativo=False, global_=False)
        snapper, _obj = self._iniciar(barra)
        snapper.callback(None)  # cancelada: _cancelar
        self.assertEqual(barra.isRelative.toggled.manejadores, [])
        self.assertEqual(barra.isGlobal.toggled.manejadores, [])


if __name__ == "__main__":
    unittest.main()
