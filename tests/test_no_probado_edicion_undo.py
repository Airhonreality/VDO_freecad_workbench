"""Casos NO PROBADO del plan (3.10, F3-1): edición por campo, deshacer/rehacer, cambio de marca y cantos.

La entrada de valores se hace con teclado (QTest) en los spinbox del inspector y de los
paneles; los combos se eligen por índice (llamada directa al panel). Las pruebas no dependen
de la ventana principal de FreeCAD: el documento y los paneles son reales, sin pantalla.

Los defectos de F3-1 (cambio de marca, deshacer de vanos, nesting) están corregidos y sus
pruebas son normales. Los de vanos están en test_no_probado_params_vanos_nesting.py.
"""

from __future__ import annotations

import importlib
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


def _qt_test():
    for modulo in ("PySide6", "PySide2", "PySide"):
        try:
            return importlib.import_module(modulo + ".QtTest")
        except ImportError:
            continue
    raise unittest.SkipTest("QtTest no disponible")


def _teclear(QtTest, widget, texto):
    """Escribe ``texto`` en un spinbox como un usuario (seleccionar, teclear, Enter)."""
    from freecad.vdo.qt_compat import QtCore
    widget.setFocus()
    if hasattr(widget, "lineEdit"):
        widget.lineEdit().selectAll()
    QtTest.QTest.keyClicks(widget, texto)
    QtTest.QTest.keyClick(widget, QtCore.Qt.Key_Return)


def _nombre_marca(marca_id):
    from freecad.vdo.core.cajon_correderas import obtener_marca
    return obtener_marca(marca_id)["nombre"]


@requiere_freecad
@requiere_qt
class EdicionCampoCocoTests(unittest.TestCase):
    """(a) Cada campo de cabecera y del panel COCO: el valor llega al objeto y hay una transacción."""

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._QtTest = _qt_test()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        self.doc = App.newDocument("TestEdicionCampoCoco")
        self.obj = make_coco(self.doc, {"nombre": "COCO_EC", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()
        self.avisos = []
        from freecad.vdo.qt_compat import QtWidgets
        parche = mock.patch.object(QtWidgets.QMessageBox, "warning",
                                   side_effect=lambda *a, **k: self.avisos.append(a))
        parche.start()
        self.addCleanup(parche.stop)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _inspector(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget
        insp = VDOUniversalInspectorWidget()
        self.addCleanup(insp.deleteLater)
        insp.cargar_coco(self.obj)
        insp.show()
        return insp

    def test_campos_de_cabecera_aplican_el_valor_con_una_transaccion(self):
        # (campo del inspector, spinbox de la cabecera, texto, propiedad, valor esperado)
        casos = [
            ("ancho", "spin_w", "550", "Ancho", 550.0),
            ("alto", "spin_h", "700", "Alto", 700.0),
            ("fondo", "spin_d", "560", "FondoModulo", 560.0),
            ("espesor", "spin_e", "16", "Espesor", 16.0),
        ]
        for campo, attr, texto, prop, esperado in casos:
            with self.subTest(campo=campo):
                self.obj.Ancho, self.obj.Alto = 600.0, 720.0
                self.obj.FondoModulo, self.obj.Espesor = 580.0, 18
                self.doc.recompute()
                insp = self._inspector()
                undo_antes = self.doc.UndoCount
                _teclear(self._QtTest, getattr(insp.micro_header, attr), texto)
                self.doc.recompute()
                self.assertEqual(float(getattr(self.obj, prop)), esperado)
                self.assertEqual(self.doc.UndoCount, undo_antes + 1,
                                 f"{campo}: sin entrada de deshacer")
                self.assertEqual(self.doc.UndoNames[-1], "Editar dimensiones COCO")
                self.assertFalse(self.doc.HasPendingTransaction)
                self.assertEqual(self.avisos, [])
                insp.deleteLater()
                self.doc.undo()  # deja el documento como estaba para el siguiente subTest

    def test_campos_numericos_del_panel_coco_aplican_y_abren_transaccion(self):
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        casos = [
            ("ancho", "Ancho", "550", 550.0),
            ("alto", "Alto", "700", 700.0),
            ("fondo_modulo", "FondoModulo", "560", 560.0),
            ("espesor", "Espesor", "16", 16.0),
        ]
        for campo, prop, texto, esperado in casos:
            with self.subTest(campo=campo):
                self.obj.Ancho, self.obj.Alto = 600.0, 720.0
                self.obj.FondoModulo, self.obj.Espesor = 580.0, 18
                self.doc.recompute()
                panel = CocoUnifiedTaskPanel(obj=self.obj, on_accept=None, on_cancel=None,
                                             auto_transaction=True)
                undo_antes = self.doc.UndoCount
                _teclear(self._QtTest, panel.form_coco.campos[campo].widget, texto)
                self.assertTrue(panel.accept())
                self.doc.recompute()
                self.assertEqual(float(getattr(self.obj, prop)), esperado)
                self.assertEqual(self.doc.UndoCount, undo_antes + 1,
                                 f"{campo}: el panel no dejó entrada de deshacer")
                self.assertFalse(self.doc.HasPendingTransaction)
                self.doc.undo()


    def test_anclaje_rotacion_y_exposicion_del_panel_coco(self):
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        panel = CocoUnifiedTaskPanel(obj=self.obj, on_accept=None, on_cancel=None,
                                     auto_transaction=True)
        combo = panel.form_coco.campos["anclaje"].widget
        otro = next(i for i in range(combo.count())
                    if combo.itemData(i) != getattr(self.obj, "VDO_Anclaje", None))
        combo.setCurrentIndex(otro)
        _teclear(self._QtTest, panel.form_coco.campos["rotacion"].widget, "90")
        combo_frente = panel.form_coco.campos["exp_frente"].widget
        combo_frente.setCurrentIndex(combo_frente.findText("Visto") if combo_frente.findText("Visto") >= 0 else 1)
        undo_antes = self.doc.UndoCount
        self.assertTrue(panel.accept())
        self.doc.recompute()
        self.assertEqual(self.obj.VDO_Anclaje, combo.itemData(otro))
        self.assertAlmostEqual(float(self.obj.VDO_RotacionZ), 90.0)
        self.assertIn("frente", str(self.obj.VDO_Lados_Vistos).lower())
        self.assertEqual(self.doc.UndoCount, undo_antes + 1)
        self.doc.undo()
        self.doc.recompute()
        self.assertAlmostEqual(float(self.obj.VDO_RotacionZ), 0.0)


@requiere_freecad
@requiere_qt
class DeshacerEdicionTests(unittest.TestCase):
    """(b) Edición -> deshacer -> valor original; rehacer -> valor nuevo."""

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._QtTest = _qt_test()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        self.doc = App.newDocument("TestDeshacerEdicion")
        self.obj = make_coco(self.doc, {"nombre": "COCO_UD", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_cabecera_editar_deshacer_rehacer(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget
        insp = VDOUniversalInspectorWidget()
        self.addCleanup(insp.deleteLater)
        insp.cargar_coco(self.obj)
        undo_antes = self.doc.UndoCount
        _teclear(self._QtTest, insp.micro_header.spin_w, "550")
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 550.0)
        self.assertEqual(self.doc.UndoCount, undo_antes + 1)
        self.assertFalse(self.doc.HasPendingTransaction)
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 600.0)
        # El refresco visual del spinbox tras deshacer depende del observador de selección,
        # que no está activo sin la ventana principal: no se afirma aquí (ver docs).
        self.doc.redo()
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 550.0)

    def test_panel_coco_editar_deshacer_rehacer(self):
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        panel = CocoUnifiedTaskPanel(obj=self.obj, on_accept=None, on_cancel=None,
                                     auto_transaction=True)
        _teclear(self._QtTest, panel.form_coco.campos["alto"].widget, "700")
        self.assertTrue(panel.accept())
        self.doc.recompute()
        self.assertEqual(float(self.obj.Alto), 700.0)
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(float(self.obj.Alto), 720.0)
        self.doc.redo()
        self.doc.recompute()
        self.assertEqual(float(self.obj.Alto), 700.0)


def _anchos_caja_y_frente(obj):
    """Anchura X de la caja y del frente por separado. El frente es la pieza más ancha en X."""
    solidos = list(obj.Shape.Solids)
    indice_frente = max(range(len(solidos)), key=lambda i: solidos[i].BoundBox.XLength)
    cajas = [s.BoundBox for i, s in enumerate(solidos) if i != indice_frente]
    caja = max(b.XMax for b in cajas) - min(b.XMin for b in cajas)
    return caja, solidos[indice_frente].BoundBox.XLength


@requiere_freecad
@requiere_qt
class CambioMarcaYCantosTests(unittest.TestCase):
    """(c) Cambio de marca en el panel de cajón y (f) cantos en el panel de pieza."""

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestMarcaCantos")
        from freecad.vdo.cad.guardian import vdo_guard
        vdo_guard(self.doc)  # crea Params: crear_pieza enlaza Largo/Ancho/Espesor a esa hoja

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _cajon(self):
        from freecad.vdo.cad.cajon import make_cajon
        obj = make_cajon(self.doc, {"nombre": "Cajon_MC"})
        self.doc.recompute()
        return obj

    def _panel_cajon(self, obj, auto_transaction=False):
        from freecad.vdo.ui.cajon_task import CajonTaskPanel
        return CajonTaskPanel(obj=obj, auto_transaction=auto_transaction)

    def _elegir_marca(self, panel, marca_id):
        idx = panel.combo_marca.findText(marca_id)
        self.assertGreaterEqual(idx, 0, f"marca {marca_id!r} no está en el selector")
        panel.combo_marca.setCurrentIndex(idx)

    def test_cambiar_marca_aplica_el_delta_de_la_marca_nueva(self):
        from freecad.vdo.core.cajon_correderas import obtener_marca
        obj = self._cajon()
        caja, frente = {}, {}
        for marca in ("blum_tandem", "ducasse"):
            panel = self._panel_cajon(obj)
            self._elegir_marca(panel, marca)
            self.assertTrue(panel.accept())
            self.doc.recompute()
            self.assertEqual(obj.MarcaCorredera, marca)
            caja[marca], frente[marca] = _anchos_caja_y_frente(obj)
        # El delta de la marca mueve la caja: la diferencia de anchura es la diferencia de delta.
        # El frente no depende de la marca (D-20, R20-01): cambiar la corredera no lo mueve.
        delta_blum = float(obtener_marca("blum_tandem")["delta_ancho"])
        delta_ducasse = float(obtener_marca("ducasse")["delta_ancho"])
        self.assertAlmostEqual(caja["ducasse"] - caja["blum_tandem"],
                               delta_blum - delta_ducasse, places=3)
        self.assertAlmostEqual(frente["ducasse"], frente["blum_tandem"], places=3)

    def test_cambio_de_marca_deshace_marca_y_geometria(self):
        obj = self._cajon()
        ancho_inicial = obj.Shape.BoundBox.XLength
        marca_inicial = obj.MarcaCorredera
        panel = self._panel_cajon(obj, auto_transaction=True)
        self._elegir_marca(panel, "ducasse")
        undo_antes = self.doc.UndoCount
        self.assertTrue(panel.accept())
        self.doc.recompute()
        self.assertEqual(self.doc.UndoCount, undo_antes + 1)
        self.assertEqual(obj.MarcaCorredera, "ducasse")
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(obj.MarcaCorredera, marca_inicial)
        self.assertAlmostEqual(obj.Shape.BoundBox.XLength, ancho_inicial, places=3)
        self.doc.redo()
        self.doc.recompute()
        self.assertEqual(obj.MarcaCorredera, "ducasse")

    def test_cambio_de_marca_actualiza_la_referencia_de_herraje(self):
        # QA-D15 (F3-1): el combo de SKU (cajon_task.py) no seguía al selector de marca.
        # VDO_Herraje_Ref conservaba la marca anterior y el despiece citaba el herraje antiguo.
        obj = self._cajon()
        panel = self._panel_cajon(obj)
        self._elegir_marca(panel, "ducasse")
        self.assertTrue(panel.accept())
        self.doc.recompute()
        self.assertEqual(_nombre_marca(obj.VDO_Herraje_Ref), _nombre_marca(obj.MarcaCorredera))

    def test_cantos_de_pieza_se_aplican_y_se_deshacen(self):
        from freecad.vdo.cad.panel import crear_pieza
        from freecad.vdo.ui.panel_task import DIRECCIONES_CANTO, PanelTaskPanel
        for direccion in DIRECCIONES_CANTO:
            with self.subTest(canto=direccion):
                pieza = crear_pieza(self.doc, {
                    "nombre": f"Panel_{direccion}", "orientacion": "vertical",
                    "cantos": {"norte": "FX", "sur": "FX", "este": "FX", "oeste": "FX"}})
                self.doc.recompute()
                panel = PanelTaskPanel(obj=pieza, auto_transaction=True)
                combo = panel.combo_cantos[direccion]
                valor = "RIG" if combo.findText("RIG") >= 0 else combo.itemText(0)
                combo.setCurrentIndex(combo.findText(valor))
                undo_antes = self.doc.UndoCount
                self.assertTrue(panel.accept())
                self.doc.recompute()
                self.assertEqual(getattr(pieza, f"VDO_Canto_{direccion}"), valor)
                self.assertEqual(self.doc.UndoCount, undo_antes + 1)
                self.doc.undo()
                self.doc.recompute()
                self.assertEqual(getattr(pieza, f"VDO_Canto_{direccion}"), "FX")


if __name__ == "__main__":
    unittest.main()
