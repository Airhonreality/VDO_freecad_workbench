"""Casos NO PROBADO del plan (3.10, F3-1): Params, vanos (subdividir y quitar) y nesting sin addon.

Vanos: la subdivisión se pide por la vía del usuario (botón "Subdividir" del dock, spinbox
de partes y botón "Aplicar Subdivisión"; "Restaurar Vacío" para quitar). Los valores
esperados salen del cálculo a mano: cavidad = medida - 2 x espesor; cada montante ocupa
el espesor del tablero.

Los casos con ``expectedFailure`` son defectos confirmados con sondeo (F3-1).
"""

from __future__ import annotations

import importlib
import os
import shutil
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

_RAIZ_TMP = "/tmp/vdo_plan/fase3/np/tmp"


def _qt_test():
    for modulo in ("PySide6", "PySide2", "PySide"):
        try:
            return importlib.import_module(modulo + ".QtTest")
        except ImportError:
            continue
    raise unittest.SkipTest("QtTest no disponible")


def _hojas_leidas(doc):
    """Valores de la hoja Params (capa local) como {alias: valor}."""
    hoja = doc.getObject("Params")
    return {hoja.getAlias(f"A{i}"): hoja.get(f"A{i}") for i in range(1, 5)}


@requiere_freecad
class ParamsTests(unittest.TestCase):
    """(d) Params: valores por defecto, enlace por objeto, sobrescritura y guardar/cargar."""

    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestParams")
        from freecad.vdo.cad.guardian import vdo_guard
        vdo_guard(self.doc)
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_guardian_crea_params_con_los_valores_por_defecto_del_manifiesto(self):
        from freecad.vdo.core import manifest as VM
        esperados = {nombre: info["valor"]
                     for nombre, info in VM.VDO_MANIFEST["parametros_locales"].items()}
        self.assertEqual(_hojas_leidas(self.doc), esperados)

    def test_panel_vertical_toma_las_medidas_de_params(self):
        from freecad.vdo.cad.panel import crear_pieza
        pieza = crear_pieza(self.doc, {"nombre": "PanelP", "orientacion": "vertical",
                                       "cantos": {}})
        self.doc.recompute()
        self.assertEqual(dict(pieza.ExpressionEngine)["Largo"], "<<Params>>.alto")
        self.assertAlmostEqual(float(pieza.Largo), 720.0)
        self.assertAlmostEqual(float(pieza.Ancho), 580.0)
        self.assertAlmostEqual(float(pieza.Espesor), 18.0)

    def test_cambiar_params_recalcula_el_panel_enlazado(self):
        from freecad.vdo.cad.panel import crear_pieza
        pieza = crear_pieza(self.doc, {"nombre": "PanelQ", "orientacion": "vertical",
                                       "cantos": {}})
        self.doc.recompute()
        hoja = self.doc.getObject("Params")
        hoja.set("A1", "500")
        self.doc.recompute()
        self.assertAlmostEqual(float(pieza.Largo), 500.0)

    def test_medida_explicita_no_sigue_a_params(self):
        from freecad.vdo.cad.panel import crear_pieza
        pieza = crear_pieza(self.doc, {"nombre": "PanelR", "orientacion": "vertical",
                                       "cantos": {}, "usar_params": False, "largo": 300.0})
        self.doc.recompute()
        self.assertNotIn("Largo", dict(pieza.ExpressionEngine or []))
        self.assertAlmostEqual(float(pieza.Largo), 300.0)
        self.doc.getObject("Params").set("A1", "500")
        self.doc.recompute()
        self.assertAlmostEqual(float(pieza.Largo), 300.0)

    def test_guardar_y_cargar_conserva_params_y_el_enlace(self):
        from freecad.vdo.cad.panel import crear_pieza
        os.makedirs(_RAIZ_TMP, exist_ok=True)
        carpeta = tempfile.mkdtemp(prefix="params_", dir=_RAIZ_TMP)
        self.addCleanup(shutil.rmtree, carpeta, True)
        pieza = crear_pieza(self.doc, {"nombre": "PanelS", "orientacion": "vertical",
                                       "cantos": {}})
        self.doc.getObject("Params").set("A1", "650")
        self.doc.recompute()
        ruta = os.path.join(carpeta, "params.FCStd")
        self.doc.saveAs(ruta)
        nombre = self.doc.Name
        App.closeDocument(nombre)
        self.doc = App.openDocument(ruta)
        self.doc.recompute()
        self.assertEqual(_hojas_leidas(self.doc)["alto"], 650)
        pieza = self.doc.getObject("PanelS")
        self.assertEqual(dict(pieza.ExpressionEngine)["Largo"], "<<Params>>.alto")
        self.assertAlmostEqual(float(pieza.Largo), 650.0)


@requiere_freecad
@requiere_qt
class VanosTests(unittest.TestCase):
    """(e) Vanos: subdividir y quitar; número de vanos y geometría frente al cálculo a mano."""

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._QtTest = _qt_test()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        self.doc = App.newDocument("TestVanos")
        self.obj = make_coco(self.doc, {"nombre": "COCO_VA", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)
        self.insp.cargar_coco(self.obj)
        self.insp.show()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _seleccionar_raiz(self):
        raiz = next(self.insp._resolved_layout.walk_cells())
        self.insp._on_preview_cell_clicked(raiz.label)

    def _boton(self, texto):
        from freecad.vdo.qt_compat import QtWidgets
        return next(b for b in self.insp.pagina_vano.findChildren(QtWidgets.QPushButton)
                    if texto in b.text())

    def _subdividir(self, eje_vertical, partes):
        pv = self.insp.pagina_vano
        self._seleccionar_raiz()
        pv.btn_dock["subdividir"].click()
        pv.combo_eje.setCurrentIndex(1 if eje_vertical else 0)
        pv.spin_n_partes.setValue(partes)
        self._boton("Aplicar Subdivisión").click()
        self.doc.recompute()

    def _hojas(self):
        """Vanos hoja del layout resuelto y su tamaño (w, h)."""
        return [(round(c.w, 3), round(c.h, 3)) for c in self.insp._resolved_layout.walk_cells()
                if not c.children]

    def test_subdividir_en_x_da_el_numero_de_vanos_y_la_anchura_del_calculo(self):
        # cavidad 564 x 684; 3 vanos separados por 2 montantes de 18 mm: (564 - 2*18) / 3 = 176
        self._subdividir(eje_vertical=True, partes=3)
        hojas = self._hojas()
        self.assertEqual(len(hojas), 3)
        self.assertEqual(set(hojas), {(176.0, 684.0)})

    def test_subdividir_en_y_da_la_altura_del_calculo(self):
        # cavidad 684 de alto; 2 vanos con 1 repisa de 18 mm: (684 - 18) / 2 = 333
        self._subdividir(eje_vertical=False, partes=2)
        hojas = self._hojas()
        self.assertEqual(len(hojas), 2)
        self.assertEqual(set(hojas), {(564.0, 333.0)})

    def test_restaurar_vacio_quita_la_subdivision(self):
        self._subdividir(eje_vertical=True, partes=3)
        self._seleccionar_raiz()
        self._boton("Restaurar Vacío").click()
        self.doc.recompute()
        self.assertEqual(self._hojas(), [(564.0, 684.0)])

    def test_subdividir_y_quitar_dejan_el_objeto_valido(self):
        self._subdividir(eje_vertical=True, partes=2)
        self.assertNotIn("Invalid", self.obj.State)
        self._seleccionar_raiz()
        self._boton("Restaurar Vacío").click()
        self.doc.recompute()
        self.assertNotIn("Invalid", self.obj.State)

    def test_subdividir_deja_entrada_de_deshacer(self):
        # QA-D16 (F3-1): los cambios de vano no abrían transacción (UndoCount no subía).
        # Pulsar "Subdividir" en el dock solo abre el panel (D-45, ronda 36); la división es
        # la única entrada de "Aplicar Subdivisión". Lo que se exige es que deshacer
        # devuelva el vano a su estado original.
        undo_antes = self.doc.UndoCount
        div_antes = getattr(self.obj, "VDO_Divisiones", "") or ""
        self._subdividir(eje_vertical=True, partes=3)
        self.assertGreater(self.doc.UndoCount, undo_antes)
        while self.doc.UndoCount > undo_antes:
            self.doc.undo()
        self.doc.recompute()
        self.assertEqual(getattr(self.obj, "VDO_Divisiones", "") or "", div_antes)

    def test_aplicar_subdivision_sin_elegir_subdividir_no_falla(self):
        # DEFECTO F3-1: con el dock en "Vacío", Aplicar Subdivisión lanza KeyError('eje').
        import sys
        errores = []
        self._seleccionar_raiz()
        self.insp.pagina_vano.btn_dock["vacio"].click()
        with mock.patch.object(sys, "excepthook", lambda t, v, tb: errores.append(v)):
            self._boton("Aplicar Subdivisión").click()  # la ranura no debe lanzar
        self.assertEqual(errores, [])
        # "Aplicar Subdivisión" selecciona el modo Subdividir y aplica las partes por defecto
        # (QA-D17): el vano queda dividido en tantos huecos como indica el spinbox.
        self.assertEqual(len(self._hojas()), self.insp.pagina_vano.spin_n_partes.value())


def _sin_addon_nesting():
    """Deja el proceso como si el addon no estuviera instalado; devuelve los parches a parar.

    Otro test (test_nesting_workflow_init) puede dejar stubs en sys.modules y el atributo
    ``nesting_workflow`` en el paquete. Entonces el workflow se importa y CmdNesting abre el
    diálogo modal (exec_), que bloquea la suite. Se quitan ambos y se prohíbe exec_.
    """
    import sys
    import freecad.vdo.ui as ui_pkg
    from freecad.vdo.qt_compat import QtWidgets
    parches = [mock.patch.dict(sys.modules), mock.patch.dict(ui_pkg.__dict__),
               mock.patch.object(QtWidgets.QDialog, "exec_", side_effect=RuntimeError("exec_ bloqueado en la prueba")),
               mock.patch.object(QtWidgets.QDialog, "exec", side_effect=RuntimeError("exec bloqueado en la prueba")),
               mock.patch.object(QtWidgets.QMessageBox, "warning", return_value=None),
               mock.patch.object(QtWidgets.QMessageBox, "critical", return_value=None)]
    for parche in parches:
        parche.start()
    for nombre in list(sys.modules):
        if nombre.startswith("freecad.nestingworkbench") or nombre == "freecad.vdo.ui.nesting_workflow":
            del sys.modules[nombre]
    ui_pkg.__dict__.pop("nesting_workflow", None)
    return parches


@requiere_freecad
class NestingSinAddonTests(unittest.TestCase):
    """(g) Nesting sin el addon Nesting Workbench: debe avisar, no fallar en silencio."""

    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestNestingSinAddon")
        for parche in _sin_addon_nesting():
            self.addCleanup(parche.stop)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_importar_el_workflow_sin_addon_lanza_importerror_con_mensaje_en_consola(self):
        with mock.patch.object(App.Console, "PrintError") as imprimir:
            with self.assertRaises(ImportError):
                importlib.import_module("freecad.vdo.ui.nesting_workflow")
        textos = " ".join(str(c.args[0]) for c in imprimir.call_args_list)
        self.assertIn("Nesting Workbench no instalado", textos)

    def test_comando_nesting_sin_addon_no_lanza_y_lo_dice_en_consola(self):
        from freecad.vdo import commands
        with mock.patch.object(commands, "_gui_activa", return_value=True), \
                mock.patch.object(App.Console, "PrintError") as imprimir:
            commands.CmdNesting().Activated()  # no debe lanzar
        textos = " ".join(str(c.args[0]) for c in imprimir.call_args_list)
        self.assertIn("Nesting no disponible", textos)

    def test_comando_nesting_sin_addon_muestra_aviso_al_usuario(self):
        # DEFECTO F3-1 (H1 del plan): el aviso sale solo por la consola; no hay diálogo.
        from freecad.vdo import commands
        from freecad.vdo.qt_compat import QtWidgets
        with mock.patch.object(commands, "_gui_activa", return_value=True), \
                mock.patch.object(QtWidgets.QMessageBox, "warning") as aviso, \
                mock.patch.object(QtWidgets.QMessageBox, "critical") as critico:
            commands.CmdNesting().Activated()
        self.assertTrue(aviso.called or critico.called)


if __name__ == "__main__":
    unittest.main()
