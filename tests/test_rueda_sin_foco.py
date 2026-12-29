"""R21-02 (ronda 22): la rueda no cambia un desplegable ni un campo numérico de VDO sin foco.

Qt da WheelFocus por defecto a QComboBox y QAbstractSpinBox: la rueda sobre el control lo cambia
aunque el usuario no lo haya tocado (en una Puerta, PARCHE pasó a EMBEBIDA durante un scroll).
La regla es única para todos los controles de los formularios VDO (ui/task_base.py), no por
nombre de campo. Se prueban dos controles distintos del mismo panel (desplegable y campo numérico)
y un control fuera de VDO, que no debe cambiar: la regla no toca la interfaz de FreeCAD.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

# Fija QT_QPA_PLATFORM=offscreen antes de crear la QApplication. Sin esto, con sesión de
# escritorio Qt usa wayland, la ventana no se activa y el foco de la prueba no se concede.
from tests.soporte import qt_offscreen  # noqa: F401
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


def _rueda(qtgui, qtcore, abajo=True):
    """Evento de rueda vertical de una muesca (hacia abajo si `abajo`)."""
    delta = -120 if abajo else 120
    return qtgui.QWheelEvent(
        qtcore.QPointF(5, 5), qtcore.QPointF(5, 5), qtcore.QPoint(0, 0),
        qtcore.QPoint(0, delta), qtcore.Qt.NoButton, qtcore.Qt.NoModifier,
        qtcore.Qt.NoScrollPhase, False)


@requiere_freecad
@requiere_qt
class RuedaSinFocoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestRuedaSinFoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _panel_en_dialogo(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.qt_compat import QtWidgets
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel

        obj = make_coco(self.doc, {"nombre": "COCO_Rueda", "ancho": 600.0,
                                   "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        self.doc.recompute()
        panel = CocoUnifiedTaskPanel(obj, on_accept=None, on_cancel=None,
                                     auto_transaction=False)
        self.addCleanup(panel.form.deleteLater)
        dialogo = QtWidgets.QDialog()
        capa = QtWidgets.QVBoxLayout(dialogo)
        capa.addWidget(panel.form)
        dialogo.resize(900, 900)
        dialogo.show()
        dialogo.activateWindow()
        self.addCleanup(dialogo.deleteLater)
        self._qapp.processEvents()
        return panel, dialogo

    def _desplegable_visible(self, panel, dialogo):
        from freecad.vdo.qt_compat import QtWidgets

        for combo in panel.form.findChildren(QtWidgets.QComboBox):
            if combo.isVisibleTo(dialogo) and combo.count() > 1:
                return combo
        self.fail("el panel debe tener un desplegable visible con varias opciones")

    def _enfocar(self, dialogo, control):
        from freecad.vdo.qt_compat import QtWidgets

        dialogo.activateWindow()
        control.setFocus()
        self._qapp.processEvents()
        self.assertIs(QtWidgets.QApplication.focusWidget(), control,
                      "el control debe tener el foco para la prueba con foco")

    def _rueda_sobre(self, control):
        from freecad.vdo.qt_compat import QtCore, QtGui, QtWidgets

        QtWidgets.QApplication.sendEvent(control, _rueda(QtGui, QtCore))
        self._qapp.processEvents()

    def test_rueda_sin_foco_no_cambia_desplegable_ni_campo_numerico(self):
        panel, dialogo = self._panel_en_dialogo()
        desplegable = self._desplegable_visible(panel, dialogo)
        campo = panel.spin_ancho
        self.assertTrue(campo.isVisibleTo(dialogo), "el campo numérico debe estar visible")

        indice_antes = desplegable.currentIndex()
        valor_antes = campo.value()
        self.assertFalse(desplegable.hasFocus())
        self.assertFalse(campo.hasFocus())

        self._rueda_sobre(desplegable)
        self._rueda_sobre(campo)

        self.assertEqual(desplegable.currentIndex(), indice_antes,
                         "la rueda sin foco no debe cambiar el desplegable")
        self.assertAlmostEqual(campo.value(), valor_antes, places=6,
                               msg="la rueda sin foco no debe cambiar el campo numérico")

    def test_rueda_con_foco_si_cambia_desplegable_y_campo_numerico(self):
        panel, dialogo = self._panel_en_dialogo()
        desplegable = self._desplegable_visible(panel, dialogo)
        campo = panel.spin_ancho

        indice_antes = desplegable.currentIndex()
        valor_antes = campo.value()

        self._enfocar(dialogo, desplegable)
        self._rueda_sobre(desplegable)
        self._enfocar(dialogo, campo)
        self._rueda_sobre(campo)

        self.assertNotEqual(desplegable.currentIndex(), indice_antes,
                            "con foco explícito la rueda sí cambia el desplegable")
        self.assertNotAlmostEqual(campo.value(), valor_antes, places=6,
                                  msg="con foco explícito la rueda sí cambia el campo")

    def test_rueda_fuera_de_vdo_no_se_cambia(self):
        from freecad.vdo.qt_compat import QtWidgets

        ajeno = QtWidgets.QComboBox()
        ajeno.addItems(["uno", "dos", "tres"])
        ajeno.show()
        self.addCleanup(ajeno.deleteLater)
        self._qapp.processEvents()

        self._rueda_sobre(ajeno)

        self.assertEqual(ajeno.currentIndex(), 1,
                         "la regla solo cubre formularios VDO; un control ajeno sigue igual")


if __name__ == "__main__":
    unittest.main()
