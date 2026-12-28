"""BUG-07 (U, ronda 4): la colocación relativa mide desde el módulo anterior, no desde el origen.

Contrato de Draft (draftguitools/gui_snapper.py, getPoint y getcoords): en modo relativo el
punto tecleado se suma a `last`; si `last` es None, se suma al origen (0, 0, 0). La
herramienta de colocación debe pasar como `last` el último punto colocado en el documento.

El Snapper falso reproduce ese contrato. La prueba en GUI real queda para U.
"""

from __future__ import annotations

import types
import unittest

import FreeCAD as App

from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui import placement
from tests.soporte.requisitos import requiere_freecad


class _SnapperRelativo:
    """Snapper falso con el contrato relativo de Draft: ref = last, o el origen si no hay last."""

    def __init__(self, delta):
        self.delta = App.Vector(delta, 0.0, 0.0)  # ΔX tecleado en modo relativo
        self.last_recibidos = []
        self.puntos = []

    def getPoint(self, last=None, callback=None, movecallback=None, title=None, **_kw):
        self.last_recibidos.append(last)
        if callback is None:
            return
        ref = last if last is not None else App.Vector(0, 0, 0)
        punto = ref + self.delta
        self.puntos.append(punto)
        callback(punto)


class _GuiFalsa:
    def __init__(self, snapper):
        self.Snapper = snapper
        self.ActiveDocument = types.SimpleNamespace(ActiveView=object())

    def getMainWindow(self):
        return None


def _colocar_en_fila(nombres, delta):
    """Crea y coloca cada módulo con el Snapper relativo; devuelve (snapper, objetos)."""
    snapper = _SnapperRelativo(delta)
    gui_anterior = placement.Gui
    placement.Gui = _GuiFalsa(snapper)
    objetos = []
    try:
        for nombre in nombres:
            obj = crear_modulo_interactivo("panel_estandar", {"nombre": nombre})
            placement.iniciar_colocacion(
                obj, on_done=lambda: None, on_cancel=lambda: None)
            objetos.append(obj)
    finally:
        placement.Gui = gui_anterior
    return snapper, objetos


@requiere_freecad
class ColocacionRelativaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestColocacionRelativa")
        App.setActiveDocument(self.doc.Name)
        self.otros_docs = []

    def tearDown(self):
        for nombre in self.otros_docs:
            App.closeDocument(nombre)
        App.closeDocument(self.doc.Name)

    def _comprobar_fila(self, delta, nombres):
        snapper, objetos = _colocar_en_fila(nombres, delta)
        self.assertEqual(len(objetos), len(nombres))
        # El primero no tiene referencia; cada siguiente toma el último punto colocado.
        self.assertIsNone(snapper.last_recibidos[0])
        for i, referencia in enumerate(snapper.last_recibidos[1:], start=1):
            self.assertIsNotNone(referencia,
                                 f"módulo {i + 1}: el modo relativo no recibió referencia")
            self.assertAlmostEqual(referencia.x, snapper.puntos[i - 1].x, places=6)
        # Cada módulo queda a i*delta del primero (no todos a delta desde el origen).
        x0 = objetos[0].Placement.Base.x
        for i, obj in enumerate(objetos):
            self.assertAlmostEqual(obj.Placement.Base.x - x0, i * delta, places=6,
                                   msg=f"módulo {obj.Name} fuera de la fila")

    def test_fila_con_delta_800_avanza_desde_el_modulo_anterior(self):
        # Caso de U: tres módulos, ΔX=800. El tercero debe quedar en 1600, no en 800.
        self._comprobar_fila(800.0, ["Panel_Fila_1", "Panel_Fila_2", "Panel_Fila_3"])

    def test_fila_con_otro_delta_y_otros_nombres(self):
        # Mismo contrato con otro ΔX, otro número de módulos y otros nombres.
        self._comprobar_fila(450.0, ["Tablero_A", "Tablero_B", "Tablero_C", "Tablero_D"])

    def test_referencia_no_se_mezcla_entre_documentos(self):
        # Tras colocar en un documento, el primer módulo de otro documento parte del origen.
        _colocar_en_fila(["Panel_Doc_A1", "Panel_Doc_A2"], 800.0)
        otro = App.newDocument("TestColocacionRelativaB")
        self.otros_docs.append(otro.Name)
        App.setActiveDocument(otro.Name)
        snapper, _objetos = _colocar_en_fila(["Panel_Doc_B1"], 450.0)
        self.assertIsNone(snapper.last_recibidos[0])


if __name__ == "__main__":
    unittest.main()
