"""BUG-08 (U, ronda 5): al terminar la colocación, el módulo queda visible.

Flujo completo por módulo: crear_modulo_interactivo -> panel (falso: solo captura
on_accept) -> colocación real de ui/placement con una vista 3D falsa -> salida.
La geometría y el documento son reales; la presentación (ViewObject) es falsa porque
sin GUI no hay vista. Cada módulo usa una salida distinta.
"""

from __future__ import annotations

import types
import unittest
from unittest import mock

import FreeCAD as App

from freecad.vdo import creacion
from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui import placement
from tests.soporte.requisitos import requiere_freecad


class _Coin:
    """Constantes de pivy que usa placement en la vía de respaldo (Coin)."""

    class SoLocation2Event:
        @staticmethod
        def getClassTypeId():
            return "loc"

    class SoMouseButtonEvent:
        BUTTON1 = 1
        DOWN = 2

        @staticmethod
        def getClassTypeId():
            return "boton"

    class SoKeyboardEvent:
        ESCAPE = 3

        @staticmethod
        def getClassTypeId():
            return "tecla"


class _Evento:
    def __init__(self, boton, estado):
        self._boton, self._estado = boton, estado

    def getButton(self):
        return self._boton

    def getState(self):
        return self._estado

    def getPosition(self):
        return (10, 20)


class _EventoCb:
    def __init__(self, evento):
        self._evento = evento

    def getEvent(self):
        return self._evento


class _Vista3D:
    """Vista falsa: guarda los callbacks de Coin y devuelve un punto fijo bajo el cursor."""

    def __init__(self, punto):
        self._punto = punto
        self.callbacks = {}

    def addEventCallbackPivy(self, tipo, fn):
        self.callbacks[tipo] = fn
        return fn

    def removeEventCallbackPivy(self, tipo, _cb):
        self.callbacks.pop(tipo, None)

    def getObjectInfo(self, _pos):
        return {"x": self._punto[0], "y": self._punto[1], "z": self._punto[2]}


class _SnapperFalso:
    """Snapper de Draft con el contrato de getPoint: el callback recibe el punto o None."""

    def __init__(self):
        self.callback = None

    def getPoint(self, last=None, callback=None, movecallback=None, title=None, **_kw):
        self.callback = callback

    def introducir_punto(self, punto):
        self.callback(punto)

    def cancelar(self):
        self.callback(None)


class _Vista:
    def __init__(self):
        self.Visibility = None


class _Vistas:
    """ViewObject falso por nombre de objeto (presentación, no geometría)."""

    def __init__(self):
        self.por_nombre = {}

    def de(self, nombre):
        return self.por_nombre.setdefault(nombre, _Vista())


class _ConVista:
    """Envoltorio de un objeto real que añade el ViewObject falso del mismo nombre."""

    def __init__(self, obj, vistas):
        object.__setattr__(self, "_obj", obj)
        object.__setattr__(self, "_vistas", vistas)

    def __getattr__(self, nombre):
        if nombre == "ViewObject":
            return self._vistas.de(self._obj.Name)
        return getattr(self._obj, nombre)

    def __setattr__(self, nombre, valor):
        setattr(self._obj, nombre, valor)


@requiere_freecad
class VisibilidadTrasColocarTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestVisibilidadColocacion")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.vistas = _Vistas()

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _ejecutar_flujo(self, module_key, nombre, gui, salida):
        """Aceptar el panel, colocar con `gui` y salir con `salida(gui)`; devuelve el objeto."""
        capturado = {}

        def abrir_panel(_spec, _obj, on_accept, _on_cancel):
            capturado["aceptar"] = on_accept

        def colocar(obj, on_done, on_cancel):
            placement.iniciar_colocacion(
                _ConVista(obj, self.vistas), on_done=on_done, on_cancel=on_cancel)

        def ocultar(obj):
            self.vistas.de(obj.Name).Visibility = False

        def mostrar(obj):
            self.vistas.de(obj.Name).Visibility = True

        with mock.patch.object(placement, "Gui", gui), \
                mock.patch.object(placement, "coin", _Coin), \
                mock.patch.object(creacion, "_cad_ocultar_vista", ocultar), \
                mock.patch.object(creacion, "_cad_mostrar_vista", mostrar):
            obj = crear_modulo_interactivo(
                module_key, {"nombre": nombre},
                abrir_panel=abrir_panel, colocar=colocar)
            capturado["aceptar"]()  # Aceptar del panel: arranca la colocación
            salida(gui)
        return obj

    def _gui_coin(self):
        """Sin Snapper de Draft: la colocación usa la vía de respaldo (Coin)."""
        vista = _Vista3D(punto=(150.0, 75.0, 0.0))
        gui = types.SimpleNamespace(
            ActiveDocument=types.SimpleNamespace(ActiveView=vista),
            getMainWindow=lambda: None)
        return gui, vista

    def _gui_draft(self):
        """Con Snapper de Draft (contrato de getPoint/callback)."""
        snapper = _SnapperFalso()
        gui = types.SimpleNamespace(
            ActiveDocument=types.SimpleNamespace(ActiveView=object()),
            getMainWindow=lambda: None,
            Snapper=snapper)
        return gui, snapper

    def test_clic_de_respaldo_sin_movimiento_deja_el_modulo_visible(self):
        # Salida: clic en la vista sin ningún movimiento previo (solo vía Coin).
        gui, vista = self._gui_coin()

        def clic(_gui):
            vista.callbacks[_Coin.SoMouseButtonEvent.getClassTypeId()](
                _EventoCb(_Evento(_Coin.SoMouseButtonEvent.BUTTON1,
                                  _Coin.SoMouseButtonEvent.DOWN)))

        obj = self._ejecutar_flujo("panel_estandar", "Panel_Clic_Directo", gui, clic)
        self.assertIsNotNone(self.doc.getObject(obj.Name), "el módulo aceptado debe existir")
        self.assertIs(self.vistas.de(obj.Name).Visibility, True,
                      "tras un clic sin movimiento el módulo colocado debe quedar visible")

    def test_introducir_punto_en_draft_deja_el_modulo_visible(self):
        gui, snapper = self._gui_draft()
        obj = self._ejecutar_flujo(
            "coco_4c", "COCO_Prueba_Punto", gui,
            lambda _g: snapper.introducir_punto(App.Vector(300.0, 0.0, 0.0)))
        self.assertIs(self.vistas.de(obj.Name).Visibility, True)
        self.assertAlmostEqual(obj.Placement.Base.x, 300.0, places=6)

    def test_cerrar_en_draft_sin_punto_deja_el_modulo_visible(self):
        gui, snapper = self._gui_draft()
        obj = self._ejecutar_flujo(
            "panel_division", "Division_Prueba_Cerrar", gui,
            lambda _g: snapper.cancelar())
        self.assertIsNotNone(self.doc.getObject(obj.Name))
        self.assertIs(self.vistas.de(obj.Name).Visibility, True)


if __name__ == "__main__":
    unittest.main()
