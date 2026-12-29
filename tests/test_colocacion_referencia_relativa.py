"""BUG-07 (U, ronda 4): la colocación relativa mide desde el módulo anterior, no desde el origen.

Contrato de Draft (draftguitools/gui_snapper.py, getPoint y getcoords): en modo relativo el
punto tecleado se suma a `last`; si `last` es None, se suma al origen (0, 0, 0). La
herramienta de colocación debe pasar como `last` el ancla del último COCO vigente del documento
(D-47, ronda 38: solo los COCO son referencia).

El Snapper falso reproduce ese contrato. La prueba en GUI real queda para U.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui import placement
from tests.soporte.requisitos import requiere_freecad

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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


def _colocar_en_fila(nombres, delta, clave="coco_4c", config=None):
    """Crea y coloca cada módulo con el Snapper relativo; devuelve (snapper, objetos)."""
    snapper = _SnapperRelativo(delta)
    gui_anterior = placement.Gui
    placement.Gui = _GuiFalsa(snapper)
    objetos = []
    try:
        for nombre in nombres:
            obj = crear_modulo_interactivo(clave, {"nombre": nombre, **(config or {})})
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

    def _ancla_x(self, obj):
        """X del punto de anclaje en mundo: la caja de la forma ya está en mundo."""
        return obj.Shape.BoundBox.XMin

    def _sonda(self, nombre, delta):
        """Coloca un módulo de sonda con ΔX ``delta``, lo borra y devuelve (snapper, X de anclaje)."""
        # La sonda es un panel: un módulo que no es COCO no debe ser referencia (D-47).
        snap, (s,) = _colocar_en_fila([nombre], delta, "panel_estandar")
        x = self._ancla_x(s)
        self.doc.removeObject(s.Name)
        self.doc.recompute()
        return snap, x

    def _cadena_de_borrados(self, prefijo, delta):
        # R16-01 (decisión del director, ronda 17): la referencia es el último módulo que todavía
        # existe. A en el origen; B y C a ΔX delta de su anterior. Al borrar el último, la
        # referencia pasa al anterior vigente; sin ninguno, vuelve al origen.
        _snap_a, (a,) = _colocar_en_fila([prefijo + "A"], 0.0)
        _snap_b, (b,) = _colocar_en_fila([prefijo + "B"], delta)
        _snap_c, (c,) = _colocar_en_fila([prefijo + "C"], delta)
        self.assertAlmostEqual(self._ancla_x(c), 2 * delta, places=6)

        self.doc.removeObject(c.Name)
        self.doc.recompute()
        snap, x = self._sonda(prefijo + "S1", delta)  # referencia B
        self.assertAlmostEqual(snap.last_recibidos[0].x, delta, places=6)
        self.assertAlmostEqual(x, 2 * delta, places=6)

        self.doc.removeObject(b.Name)
        self.doc.recompute()
        snap, x = self._sonda(prefijo + "S2", delta)  # referencia A, en el origen
        self.assertAlmostEqual(snap.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(x, delta, places=6)

        self.doc.removeObject(a.Name)
        self.doc.recompute()
        snap, x = self._sonda(prefijo + "S3", delta)  # sin módulos vigentes: origen
        self.assertIsNone(snap.last_recibidos[0])
        self.assertAlmostEqual(x, delta, places=6)

    def test_cadena_de_borrados_con_delta_800(self):
        self._cadena_de_borrados("Cad8_", 800.0)

    def test_cadena_de_borrados_con_delta_650(self):
        self._cadena_de_borrados("Cad6_", 650.0)

    def test_tras_borrar_el_ultimo_modulo_la_referencia_pasa_al_anterior_vigente(self):
        # R15-02 (corregido en R16-01): A en el origen, B a ΔX 800 de A, se borra B. C a ΔX 800
        # parte de A, el último módulo que sigue existiendo. Antes, la referencia era B y C
        # quedaba a 1600.
        _colocar_en_fila(["Panel_Ref_A"], 0.0)
        _snap_b, (b,) = _colocar_en_fila(["Panel_Ref_B"], 800.0)
        self.assertAlmostEqual(self._ancla_x(b), 800.0, places=6)
        self.doc.removeObject(b.Name)
        self.doc.recompute()
        snap_c, (c,) = _colocar_en_fila(["Panel_Ref_C"], 800.0)
        self.assertAlmostEqual(snap_c.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(self._ancla_x(c), 800.0, places=6)

    def test_otros_valores_tras_borrar_la_referencia_sigue_al_vigente(self):
        # Mismo contrato con otros ΔX y otro número de módulos. D (origen) sigue vigente.
        _colocar_en_fila(["Panel_Ref_D"], 0.0)
        _snap_e, (e,) = _colocar_en_fila(["Panel_Ref_E"], 450.0)
        _snap_f, (f,) = _colocar_en_fila(["Panel_Ref_F"], 450.0)
        self.assertAlmostEqual(self._ancla_x(f), 900.0, places=6)
        self.doc.removeObject(f.Name)
        self.doc.removeObject(e.Name)
        self.doc.recompute()
        snap_g, (g,) = _colocar_en_fila(["Panel_Ref_G"], 1000.0)
        self.assertAlmostEqual(snap_g.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(self._ancla_x(g), 1000.0, places=6)

    def test_modulo_nuevo_tras_borrar_no_hereda_la_referencia(self):
        # Premisa cambiada en R36-04 (ronda 39): antes FreeCAD reutilizaba el Name de I tras
        # borrarlo y la prueba comprobaba que la referencia no se ligaba al nombre. Ahora el
        # generador no entrega un nombre borrado en la sesión, así que el módulo nuevo tiene otro
        # nombre. La referencia sigue siendo el origen (H), no I: tras borrar I, el nuevo queda a 800.
        _colocar_en_fila(["Panel_Ref_H"], 0.0)
        _snap_i, (i,) = _colocar_en_fila(["Panel_Ref_I"], 800.0)
        nombre_borrado = i.Name
        self.doc.removeObject(i.Name)
        self.doc.recompute()
        snap_j, (j,) = _colocar_en_fila([nombre_borrado], 800.0)
        self.assertNotEqual(j.Name, nombre_borrado)
        self.assertAlmostEqual(snap_j.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(self._ancla_x(j), 800.0, places=6)

    def test_referencia_no_se_mezcla_entre_documentos(self):
        # Tras colocar en un documento, el primer módulo de otro documento parte del origen.
        _colocar_en_fila(["Panel_Doc_A1", "Panel_Doc_A2"], 800.0)
        otro = App.newDocument("TestColocacionRelativaB")
        self.otros_docs.append(otro.Name)
        App.setActiveDocument(otro.Name)
        snapper, _objetos = _colocar_en_fila(["Panel_Doc_B1"], 450.0)
        self.assertIsNone(snapper.last_recibidos[0])


@requiere_freecad
class ReferenciaSoloCocoTests(unittest.TestCase):
    """B35-04 (D-47, ronda 38): la referencia de Relativo es SIEMPRE el último COCO vigente.

    Un panel suelto (fuera de cualquier COCO) colocado después no es referencia. Antes su punto
    entraba en el registro y el COCO siguiente quedaba a ΔX desde el panel (3800 en vez de 800).
    Los valores son datos de la prueba; el código de producción no los conoce.
    """

    def setUp(self):
        self.doc = App.newDocument("TestReferenciaSoloCoco")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _ancla_x(self, obj):
        return obj.Shape.BoundBox.XMin

    def _coco_a_panel_suelto_coco_b(self, delta):
        # COCO A en el origen; un panel suelto a ΔX 3000 (fuera de A); COCO B a ΔX delta.
        _snap_a, (a,) = _colocar_en_fila(["Coco_A"], 0.0)
        _snap_p, (p,) = _colocar_en_fila(["Panel_Suelto"], 3000.0, "panel_estandar")
        self.assertIsNone(getattr(p, "ParentCOCO", None), "precondición: el panel queda suelto")
        self.doc.recompute()
        snap_b, (b,) = _colocar_en_fila(["Coco_B"], delta)
        return a, snap_b, b

    def test_panel_suelto_no_es_referencia_con_delta_800(self):
        _a, snap_b, b = self._coco_a_panel_suelto_coco_b(800.0)
        self.assertAlmostEqual(snap_b.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(self._ancla_x(b), 800.0, places=6)

    def test_panel_suelto_no_es_referencia_con_delta_1035(self):
        _a, snap_b, b = self._coco_a_panel_suelto_coco_b(1035.0)
        self.assertAlmostEqual(snap_b.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(self._ancla_x(b), 1035.0, places=6)

    def test_sin_coco_la_referencia_es_el_origen(self):
        # Solo hay un panel suelto: no hay COCO vigente, así que la siguiente parte del origen.
        _snap_p, (p,) = _colocar_en_fila(["Panel_Solo"], 3000.0, "panel_estandar")
        self.assertIsNone(getattr(p, "ParentCOCO", None), "precondición: el panel queda suelto")
        self.doc.recompute()
        snap_b, (b,) = _colocar_en_fila(["Coco_Solo"], 800.0)
        self.assertIsNone(snap_b.last_recibidos[0])
        self.assertAlmostEqual(self._ancla_x(b), 800.0, places=6)

    def test_coco_corregido_a_mano_es_la_referencia_actual(self):
        # Un COCO movido a mano (Datos > Placement, como en r35) es la referencia en su nueva
        # posición. El registro no guarda el punto de colocación: no queda un punto de sesión.
        _snap_a, (a,) = _colocar_en_fila(["Coco_A_Mano"], 0.0)
        a.Placement = App.Placement(App.Vector(500.0, 0.0, 0.0), App.Rotation())
        self.doc.recompute()
        self.assertAlmostEqual(self._ancla_x(a), 500.0, places=6)
        snap_b, (b,) = _colocar_en_fila(["Coco_B_Mano"], 800.0)
        self.assertAlmostEqual(snap_b.last_recibidos[0].x, 500.0, places=6)
        self.assertAlmostEqual(self._ancla_x(b), 1300.0, places=6)


# Hijo que abre el documento guardado y coloca un COCO con el mismo camino que la GUI.
# Va en un proceso nuevo: una sesión nueva de FreeCAD no conserva ningún registro en memoria.
_SCRIPT_REABRIR = r"""
import sys
raiz, ruta, delta, ancho = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
sys.path.insert(0, raiz)
import FreeCAD as App
# Importado después de FreeCAD: con `python -c`, su arranque quita json de los globales (ronda 17).
import json
from tests.soporte.freecad_repo import fijar_paquete_freecad
fijar_paquete_freecad(raiz)
from tests.test_colocacion_referencia_relativa import _colocar_en_fila
doc = App.openDocument(ruta)
App.setActiveDocument(doc.Name)
snap, (c,) = _colocar_en_fila(["Coco_C"], delta, "coco_4c", {"ancho": ancho})
ref = snap.last_recibidos[0]
print("REFERENCIA " + json.dumps({"last": None if ref is None else ref.x,
                                  "x": c.Shape.BoundBox.XMin}))
"""


@requiere_freecad
class ReferenciaTrasReabrirTests(unittest.TestCase):
    """R36-01 (D-52, ronda 39): la referencia de Relativo se deriva del documento, no de la sesión.

    Se guarda el documento con dos COCO, se cierra y se reabre en un proceso hijo. Antes, el
    registro de la referencia vivía solo en memoria: tras reabrir, la referencia era el origen.
    Los valores son datos de la prueba; el código de producción no los conoce.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="vdo_ref_reabrir_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _caso(self, prefijo, ancho, delta_b, delta_c):
        # A en el origen; B a ΔX delta_b de A. Se guarda, se cierra y C se coloca en un hijo nuevo.
        doc = App.newDocument(prefijo + "Doc")
        App.setActiveDocument(doc.Name)
        _colocar_en_fila([prefijo + "A"], 0.0, "coco_4c", {"ancho": ancho})
        _colocar_en_fila([prefijo + "B"], delta_b, "coco_4c", {"ancho": ancho})
        doc.recompute()
        ruta = os.path.join(self.tmp, prefijo + ".FCStd")
        doc.saveAs(ruta)
        App.closeDocument(doc.Name)
        return _colocar_en_hijo(ruta, delta_c, ancho)

    def test_tras_reabrir_la_referencia_es_el_ultimo_coco(self):
        # A (X 0, ancho 800), B (ΔX 800 → X 800). Reabierto, C con ΔX 1035 cae en 800 + 1035.
        ref, x_c = self._caso("Reabrir800_", 800.0, 800.0, 1035.0)
        self.assertIsNotNone(ref, "tras reabrir, el modo relativo no recibió referencia")
        self.assertAlmostEqual(ref, 800.0, places=6)
        self.assertAlmostEqual(x_c, 1835.0, places=6)

    def test_tras_reabrir_con_otros_valores(self):
        # Mismo contrato con otro ancho, otro ΔX de B y otro ΔX de C.
        ref, x_c = self._caso("Reabrir600_", 600.0, 600.0, 900.0)
        self.assertIsNotNone(ref, "tras reabrir, el modo relativo no recibió referencia")
        self.assertAlmostEqual(ref, 600.0, places=6)
        self.assertAlmostEqual(x_c, 1500.0, places=6)


def _colocar_en_hijo(ruta, delta, ancho):
    """Ejecuta _SCRIPT_REABRIR en un proceso nuevo. Devuelve (referencia x o None, X de C)."""
    r = subprocess.run(
        [sys.executable, "-c", _SCRIPT_REABRIR, RAIZ, ruta, repr(delta), repr(ancho)],
        capture_output=True, text=True, timeout=300)
    for linea in r.stdout.splitlines():
        if linea.startswith("REFERENCIA "):
            datos = json.loads(linea[len("REFERENCIA "):])
            return datos["last"], datos["x"]
    raise AssertionError(f"el proceso hijo no dio resultado:\n{r.stdout}\n{r.stderr}")


@requiere_freecad
class ReferenciaSoloModulosTests(unittest.TestCase):
    """R19-01 (D-14, ronda 19): los insertos no son referencia de Relativo.

    Escenario de la captura: COCO A en el origen, dos puertas en A (la segunda a ΔX = su ancho) y
    un COCO B a ΔX = ancho de A. La referencia debe ser A (origen), no la última puerta. Antes
    B quedaba en ancho_A + ancho_puerta (1605 con 1070 y 535).
    """

    def setUp(self):
        self.doc = App.newDocument("TestReferenciaSoloModulos")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _cadena_con_puertas(self, prefijo, ancho_coco, ancho_puerta):
        config_puerta = {"ancho": ancho_puerta, "sistema_apertura": APERTURA_TIRADOR,
                         "tipo_montaje": "Embebida"}
        _snap_a, (a,) = _colocar_en_fila([prefijo + "A"], 0.0,
                                         "coco_4c", {"ancho": ancho_coco})
        _colocar_en_fila([prefijo + "P1"], 0.0, "puerta", config_puerta)
        _colocar_en_fila([prefijo + "P2"], ancho_puerta, "puerta", config_puerta)
        self.doc.recompute()
        snap_b, (b,) = _colocar_en_fila([prefijo + "B"], ancho_coco,
                                        "coco_4c", {"ancho": ancho_coco})
        self.doc.recompute()
        return snap_b, a, b

    def test_relativo_tras_puertas_parte_del_coco_1070(self):
        snap_b, _a, b = self._cadena_con_puertas("Coco1070_", 1070.0, 535.0)
        self.assertAlmostEqual(snap_b.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(b.Shape.BoundBox.XMin, 1070.0, places=6)

    def test_relativo_tras_puertas_parte_del_coco_800(self):
        snap_b, _a, b = self._cadena_con_puertas("Coco800_", 800.0, 400.0)
        self.assertAlmostEqual(snap_b.last_recibidos[0].x, 0.0, places=6)
        self.assertAlmostEqual(b.Shape.BoundBox.XMin, 800.0, places=6)


if __name__ == "__main__":
    unittest.main()
