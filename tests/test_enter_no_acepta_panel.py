"""BUG-04 / decisión D-01 (ronda 7): Enter en un campo confirma el campo y no acepta el panel.

Enter en un campo numérico o de texto confirma el valor del campo (editingFinished) y no
llega al botón por defecto del contenedor. El botón Aceptar con el ratón sigue funcionando.

La prueba aloja el formulario en un QDialog con su propio Ok, como el TaskView de FreeCAD:
ahí es donde antes el Return activaba Aceptar. Se usan dos paneles distintos: COCO (campo
numérico) y Panel División (campo de fórmula, texto).
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


def _qtest():
    import importlib
    for modulo in ("PySide6", "PySide2", "PySide"):
        try:
            return importlib.import_module(modulo + ".QtTest")
        except ImportError:
            continue
    raise unittest.SkipTest("QtTest no disponible")


@requiere_freecad
@requiere_qt
class EnterNoAceptaPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._QtTest = _qtest()

    def setUp(self):
        self.doc = App.newDocument("TestEnterNoAcepta")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    # -----------------------------------------------------------------
    # Ayudas
    # -----------------------------------------------------------------
    def _alojar(self, panel):
        """Formulario del panel dentro de un QDialog con Ok/Cancel, como el TaskView."""
        from freecad.vdo.qt_compat import QtWidgets

        dialogo = QtWidgets.QDialog()
        capa = QtWidgets.QVBoxLayout(dialogo)
        capa.addWidget(panel.form)
        caja = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        # El TaskView de FreeCAD llama a accept() del panel al pulsar su Ok.
        caja.accepted.connect(lambda: panel.accept())
        capa.addWidget(caja)
        dialogo.show()
        self.addCleanup(dialogo.deleteLater)
        return dialogo

    def _pulsar_aceptar_del_panel(self, panel):
        from freecad.vdo.qt_compat import QtWidgets

        for caja in panel.form.findChildren(QtWidgets.QDialogButtonBox):
            for boton in caja.buttons():
                if caja.buttonRole(boton) == QtWidgets.QDialogButtonBox.AcceptRole:
                    boton.click()
                    return
        self.fail("el panel no tiene botón Aceptar")

    def _enfocar(self, dialogo, campo):
        from freecad.vdo.qt_compat import QtWidgets

        dialogo.activateWindow()
        campo.setFocus()
        QtWidgets.QApplication.processEvents()
        self.assertIs(QtWidgets.QApplication.focusWidget(), campo,
                      "el campo debe tener el foco para recibir el teclado")

    def _tecleo_y_enter(self, dialogo, campo, texto):
        from freecad.vdo.qt_compat import QtCore

        self._enfocar(dialogo, campo)
        campo.selectAll()
        self._QtTest.QTest.keyClicks(campo, texto)
        self._QtTest.QTest.keyClick(campo, QtCore.Qt.Key_Return)

    # -----------------------------------------------------------------
    # Paneles
    # -----------------------------------------------------------------
    def test_enter_en_ancho_del_coco_confirma_sin_aceptar_el_panel(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel

        obj = make_coco(self.doc, {"nombre": "COCO_Enter", "ancho": 600.0,
                                   "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        self.doc.recompute()
        panel = CocoUnifiedTaskPanel(obj, on_accept=None, on_cancel=None,
                                     auto_transaction=False)
        self.addCleanup(panel.form.deleteLater)
        dialogo = self._alojar(panel)

        with mock.patch.object(panel, "accept", return_value=True) as aceptar:
            self._tecleo_y_enter(dialogo, panel.spin_ancho, "800")

            self.assertEqual(aceptar.call_count, 0,
                             "Enter en un campo no debe aceptar el panel")
            self.assertAlmostEqual(panel.spin_ancho.value(), 800.0, places=3,
                                   msg="el valor escrito debe quedar confirmado")

            # Control: el Aceptar con el botón del panel sigue funcionando.
            self._pulsar_aceptar_del_panel(panel)
            self.assertEqual(aceptar.call_count, 1)

    def test_enter_en_formula_del_panel_division_confirma_sin_aceptar(self):
        from freecad.vdo.creacion import crear_modulo_interactivo
        from freecad.vdo.qt_compat import QtCore, QtWidgets
        from freecad.vdo.ui.panel_task import PanelTaskPanel

        obj = crear_modulo_interactivo("panel_division", {"nombre": "Division_Enter"})
        self.doc.recompute()
        panel = PanelTaskPanel(obj, on_accept=None, on_cancel=None, auto_transaction=False)
        self.addCleanup(panel.form.deleteLater)
        dialogo = self._alojar(panel)
        campo = panel.spin_largo.findChild(QtWidgets.QLineEdit)
        self.assertIsNotNone(campo, "el campo de fórmula debe contener un QLineEdit")

        confirmados = []
        campo.editingFinished.connect(lambda: confirmados.append(True))

        with mock.patch.object(panel, "accept", return_value=True) as aceptar:
            self._enfocar(dialogo, campo)
            campo.selectAll()
            self._QtTest.QTest.keyClicks(campo, "650")
            self._QtTest.QTest.keyClick(campo, QtCore.Qt.Key_Return)

            self.assertEqual(aceptar.call_count, 0,
                             "Enter en la fórmula no debe aceptar el panel")
            self.assertEqual(campo.text(), "650")
            self.assertEqual(len(confirmados), 1,
                             "el campo debe emitir editingFinished (valor confirmado)")

            self._pulsar_aceptar_del_panel(panel)
            self.assertEqual(aceptar.call_count, 1)


if __name__ == "__main__":
    unittest.main()
