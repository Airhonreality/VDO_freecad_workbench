"""B35-05 (ronda 40, D-53): el contenido de un panel de tarea cabe en el ancho del dock y el foco no desplaza el área.

Dos formularios (Subdiv del vano en el inspector; Panel Estándar en un panel de tarea) y dos anchos de
dock (360 y 380 px). Una sola regla común en ui/task_base.py, no por formulario. Las piezas y vanos de
prueba son genéricos: no se usan medidas de la referencia.

El Panel Estándar cabe desde la ronda 41 (D-54): las filas de botones y medidas del reengrose saltan
de línea dentro del ancho del dock, y los spins de medidas no se recortan.
"""

from __future__ import annotations

import importlib
import unittest

import FreeCAD as App

# Fija QT_QPA_PLATFORM=offscreen antes de crear la QApplication (ver test_rueda_sin_foco.py).
from tests.soporte import qt_offscreen  # noqa: F401
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ANCHOS_DOCK = (360, 380)
ALTO_DOCK = 700
PULSACIONES_TAB = 8

MOTIVO_PANEL = (
    "El contenido del Panel Estándar supera el ancho del dock (D-53, D-54: filas del reengrose).")


def _qtest():
    for modulo in ("PySide6", "PySide2", "PySide"):
        try:
            return importlib.import_module(modulo + ".QtTest")
        except ImportError:
            continue
    raise unittest.SkipTest("QtTest no disponible")


def _recorrer_tab(qtest, qtcore, qtwidgets, qapp, primer_campo, area):
    """Pulsa Tab varias veces desde `primer_campo` y devuelve el desplazamiento horizontal de `area`."""
    primer_campo.setFocus()
    qapp.processEvents()
    barra = area.horizontalScrollBar()
    valores = [barra.value()]
    for _ in range(PULSACIONES_TAB):
        foco = qtwidgets.QApplication.focusWidget()
        if foco is None:
            break
        qtest.QTest.keyClick(foco, qtcore.Qt.Key_Tab)
        qapp.processEvents()
        valores.append(barra.value())
    return valores


@requiere_freecad
@requiere_qt
class SubdivAnchoDockTests(unittest.TestCase):
    """Subdiv del vano: la página del inspector cabe en el área visible a cada ancho de dock."""

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._qtest = _qtest()

    def setUp(self):
        self.doc = App.newDocument("TestAnchoDockSubdiv")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _pagina_subdiv(self, ancho, indice):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout
        from freecad.vdo.qt_compat import QtCore
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        coco = make_coco(self.doc, {"nombre": f"COCO_Ancho_{indice}", "alto": 1000.0,
                                    "ancho": 600.0, "fondo_modulo": 580.0})
        coco.VDO_Divisiones = Layout().dumps()
        self.doc.recompute()
        insp = VDOUniversalInspectorWidget()
        self.addCleanup(insp.deleteLater)
        insp.resize(ancho, ALTO_DOCK)
        insp.show()
        insp.mostrar_objeto(coco)
        self._qapp.processEvents()
        raiz = insp.master_tree.topLevelItem(0)
        rama = next(raiz.child(i) for i in range(raiz.childCount())
                    if "Vanos" in raiz.child(i).text(0))
        for i in range(rama.childCount()):
            item = rama.child(i)
            datos = item.data(0, QtCore.Qt.UserRole)
            if datos and datos.get("tipo") == "vano" and not datos["cell"].children:
                insp.master_tree.itemClicked.emit(item, 0)
                break
        self._qapp.processEvents()
        insp.resize(ancho, ALTO_DOCK)
        self._qapp.processEvents()
        pagina = insp.pagina_vano
        pagina.btn_dock["subdividir"].click()
        self._qapp.processEvents()
        return pagina

    def test_contenido_de_subdiv_cabe_en_el_dock(self):
        for indice, ancho in enumerate(ANCHOS_DOCK):
            with self.subTest(ancho=ancho):
                pagina = self._pagina_subdiv(ancho, indice)
                minimo = pagina.contenido.minimumSizeHint().width()
                disponible = pagina.scroll.viewport().width()
                self.assertLessEqual(
                    minimo, disponible,
                    f"Subdiv a {ancho} px: el contenido pide {minimo} px y hay {disponible}")

    def test_tab_no_desplaza_el_area_de_subdiv(self):
        from freecad.vdo.qt_compat import QtCore, QtWidgets

        for indice, ancho in enumerate(ANCHOS_DOCK):
            with self.subTest(ancho=ancho):
                pagina = self._pagina_subdiv(ancho, 10 + indice)
                valores = _recorrer_tab(self._qtest, QtCore, QtWidgets, self._qapp,
                                        pagina.combo_eje, pagina.scroll)
                self.assertEqual(set(valores), {valores[0]},
                                 f"Subdiv a {ancho} px: Tab movió el área: {valores}")


@requiere_freecad
@requiere_qt
class PanelEstandarAnchoDockTests(unittest.TestCase):
    """Panel Estándar: el formulario de un panel de tarea cabe en el área del TaskView a cada ancho."""

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._qtest = _qtest()

    def setUp(self):
        self.doc = App.newDocument("TestAnchoDockPanel")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _panel_en_area(self, ancho, indice):
        from freecad.vdo.cad.panel import crear_pieza
        from freecad.vdo.qt_compat import QtWidgets
        from freecad.vdo.ui.panel_task import PanelTaskPanel

        obj = crear_pieza(self.doc, {"nombre": f"Panel_Ancho_{indice}", "orientacion": "horizontal",
                                     "largo": 600.0, "ancho": 400.0, "espesor": 18.0,
                                     "usar_params": False})
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        area = QtWidgets.QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QtWidgets.QFrame.NoFrame)
        area.setWidget(panel.form)
        self.addCleanup(area.deleteLater)
        area.resize(ancho, ALTO_DOCK)
        area.show()
        self._qapp.processEvents()
        return panel, area

    def test_contenido_de_panel_estandar_cabe_en_el_dock(self):
        for indice, ancho in enumerate(ANCHOS_DOCK):
            with self.subTest(ancho=ancho):
                panel, area = self._panel_en_area(ancho, indice)
                minimo = panel.form.minimumSizeHint().width()
                disponible = area.viewport().width()
                self.assertLessEqual(
                    minimo, disponible,
                    f"Panel Estándar a {ancho} px: el contenido pide {minimo} px y hay {disponible}. "
                    f"{MOTIVO_PANEL}")

    def test_spins_de_medidas_del_reengrose_no_se_recortan(self):
        """D-54: los spins de la fila de medidas del reengrose se ven con su tamaño, no comprimidos."""
        for indice, ancho in enumerate(ANCHOS_DOCK):
            with self.subTest(ancho=ancho):
                panel, _area = self._panel_en_area(ancho, 20 + indice)
                for nombre in ("spin_ancho", "spin_offset", "spin_espesor"):
                    spin = getattr(panel.re_editor, nombre)
                    self.assertGreaterEqual(
                        spin.width(), spin.sizeHint().width(),
                        f"Panel Estándar a {ancho} px: {nombre} mide {spin.width()} px y pide "
                        f"{spin.sizeHint().width()} px (D-54: el spin no debe recortarse).")

    def test_tab_no_desplaza_el_area_del_panel_estandar(self):
        from freecad.vdo.qt_compat import QtCore, QtWidgets

        for indice, ancho in enumerate(ANCHOS_DOCK):
            with self.subTest(ancho=ancho):
                panel, area = self._panel_en_area(ancho, 10 + indice)
                primer_campo = panel.form.findChildren(QtWidgets.QLineEdit)[0]
                valores = _recorrer_tab(self._qtest, QtCore, QtWidgets, self._qapp,
                                        primer_campo, area)
                self.assertEqual(set(valores), {valores[0]},
                                 f"Panel Estándar a {ancho} px: Tab movió el área: {valores}")
