"""Ronda 15 (división en la raíz): un inserto creado con COCO seleccionado cuelga de ese COCO.

Causa: D-09 (111dcf0) quitó COCO.Hijos, la única escritura del padre que hacía que el árbol de
FreeCAD reclamara al hijo al crearlo. Esa escritura se sustituyó por `padre.touch()` en
asociar_inserto, y D-10 (5343911) lo retiró. Con ParentCOCO escrito, el árbol deja el hijo en la
raíz hasta que el COCO cambie. Sondas: el árbol reubica al hijo solo tras touch del COCO.

Este archivo fija:
- asociar_inserto marca el contenedor como cambiado (headless);
- el árbol real de la GUI cuelga cajón, puerta y división del COCO seleccionado, con dos COCO;
  sin COCO seleccionado, el inserto queda en la raíz (GUI bajo Xvfb; se omite sin xvfb-run).

Ningún nombre ni medida de la referencia aparece en la lógica.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Escenario que corre dentro de `freecad` con interfaz (Xvfb). Escribe un JSON en VDO_TEST_SALIDA.
_ESCENARIO_GUI = r'''
import json, os, sys, time, traceback
RAIZ = os.environ["VDO_TEST_RAIZ"]
SALIDA = os.environ["VDO_TEST_SALIDA"]
sys.path.insert(0, RAIZ)
from tests.soporte.freecad_repo import fijar_paquete_freecad
fijar_paquete_freecad(RAIZ)
resultado = {}
try:
    import FreeCAD as App
    import FreeCADGui as Gui
    from freecad.vdo.qt_compat import QtCore, QtWidgets
    from freecad.vdo.cad.guardian import vdo_guard
    from freecad.vdo.commands import CmdCajonOculta, CmdPanelDivision, CmdPuerta
    from freecad.vdo.creacion import crear_modulo_interactivo
    from freecad.vdo.ui.view_providers import reparar_viewprovider

    def procesar(segundos=1.0):
        t0 = time.time()
        while time.time() - t0 < segundos:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.05)

    def rutas_de(etiqueta):
        rutas = []
        for arbol in Gui.getMainWindow().findChildren(QtWidgets.QTreeWidget):
            arbol.expandAll()
            for item in arbol.findItems(etiqueta, QtCore.Qt.MatchExactly | QtCore.Qt.MatchRecursive, 0):
                camino, p = [], item
                while p is not None:
                    camino.append(p.text(0))
                    p = p.parent()
                rutas.append("/".join(reversed(camino)))
        return rutas

    doc = App.newDocument("EscenarioArbol")
    vdo_guard(doc)
    coco_a = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_A"}, adjuntar_vista=reparar_viewprovider)
    coco_b = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_B"}, adjuntar_vista=reparar_viewprovider)
    procesar()

    def crear(clave, comando, seleccion, nombre):
        cfg = comando()._configuracion_con_contenedor(seleccion)
        cfg["nombre"] = nombre
        obj = crear_modulo_interactivo(clave, cfg, adjuntar_vista=reparar_viewprovider)
        procesar()
        return obj

    casos = {
        "division_con_coco_b": crear("panel_division", CmdPanelDivision, [coco_b], "Division_B"),
        "cajon_con_coco_a": crear("cajon_oculta", CmdCajonOculta, [coco_a], "Cajon_A"),
        "puerta_con_coco_a": crear("puerta", CmdPuerta, [coco_a], "Puerta_A"),
        "division_sin_coco": crear("panel_division", CmdPanelDivision, [], "Division_Suelta"),
    }
    for clave, obj in casos.items():
        resultado[clave] = {"etiqueta": obj.Label, "rutas": rutas_de(obj.Label),
                            "padre": getattr(getattr(obj, "ParentCOCO", None), "Name", None),
                            "doc": doc.Name}
except Exception:
    resultado["error"] = traceback.format_exc()
finally:
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(resultado, fh)
    os._exit(0)
'''


def _ejecutar_gui(tmp):
    """Corre el escenario en `freecad` con Xvfb y HOME aislado. Devuelve el resultado o None."""
    guion = os.path.join(tmp, "escenario_arbol.py")
    salida = os.path.join(tmp, "salida.json")
    with open(guion, "w", encoding="utf-8") as fh:
        fh.write(_ESCENARIO_GUI)
    home = os.path.join(tmp, "home")
    for sub in (".config", ".local/share", ".cache"):
        os.makedirs(os.path.join(home, sub), exist_ok=True)
    entorno = {
        **os.environ,
        "HOME": home,
        "XDG_CONFIG_HOME": os.path.join(home, ".config"),
        "XDG_DATA_HOME": os.path.join(home, ".local", "share"),
        "XDG_CACHE_HOME": os.path.join(home, ".cache"),
        "VDO_TEST_RAIZ": RAIZ,
        "VDO_TEST_SALIDA": salida,
    }
    subprocess.run(["xvfb-run", "-a", "freecad", guion], env=entorno,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240, check=False)
    if not os.path.exists(salida):
        return None
    with open(salida, encoding="utf-8") as fh:
        return json.load(fh)


@requiere_freecad
class AsociarInsertoMarcaContenedorTests(unittest.TestCase):
    """Contrato de la pertenencia: escribir ParentCOCO avisa al contenedor para que el árbol lo
    reclame."""

    def setUp(self):
        self.doc = App.newDocument("DocArbolAsociar")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_asociar_inserto_marca_el_contenedor_como_cambiado(self):
        from freecad.vdo.cad.cascada_borrado import asociar_inserto
        from freecad.vdo.commands import CmdCajonOculta
        from freecad.vdo.creacion import crear_modulo_interactivo
        from freecad.vdo.cad.guardian import vdo_guard

        vdo_guard(self.doc)
        coco = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_A"})
        self.doc.recompute()
        self.assertNotIn("Touched", coco.State)
        cajon = crear_modulo_interactivo("cajon_oculta", CmdCajonOculta()._configuracion())
        asociar_inserto(coco, cajon)
        self.assertIn("Touched", coco.State, "el COCO no se marcó: el árbol no reclama el hijo")


@unittest.skipUnless(shutil.which("xvfb-run") and shutil.which("freecad"),
                     "necesita xvfb-run y el binario gráfico de freecad")
class ArbolGuiCuelgaInsertosDelCocoTests(unittest.TestCase):
    """Flujo de creación en la GUI real: el inserto cuelga del COCO seleccionado en el árbol."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.mkdtemp(prefix="vdo_arbol_")
        cls.resultado = _ejecutar_gui(cls._tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def setUp(self):
        self.assertIsNotNone(self.resultado, "el escenario GUI no produjo resultado")
        self.assertNotIn("error", self.resultado, self.resultado.get("error", ""))

    def _ruta(self, caso):
        datos = self.resultado[caso]
        return datos["rutas"], datos["doc"], datos["etiqueta"]

    def test_division_con_coco_seleccionado_cuelga_de_ese_coco(self):
        rutas, doc, etiqueta = self._ruta("division_con_coco_b")
        self.assertEqual(rutas, [f"{doc}/COCO_B/{etiqueta}"])

    def test_cajon_con_coco_seleccionado_cuelga_de_ese_coco(self):
        rutas, doc, etiqueta = self._ruta("cajon_con_coco_a")
        self.assertEqual(rutas, [f"{doc}/COCO_A/{etiqueta}"])

    def test_puerta_con_coco_seleccionado_cuelga_de_ese_coco(self):
        rutas, doc, etiqueta = self._ruta("puerta_con_coco_a")
        self.assertEqual(rutas, [f"{doc}/COCO_A/{etiqueta}"])

    def test_sin_coco_seleccionado_la_division_queda_en_la_raiz(self):
        rutas, doc, etiqueta = self._ruta("division_sin_coco")
        self.assertEqual(rutas, [f"{doc}/{etiqueta}"])


if __name__ == "__main__":
    unittest.main()
