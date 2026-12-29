"""Ronda 34 (R33-03, D-41): una medida se aplica al confirmar, no en cada tecla.

Teclear 200 en un campo de medida emite un único cambio con 200 (no 2 ni 20). La regla es una
sola (ui/qt.py, confirmar_al_terminar) y cubre los campos VDO y los que crea el builder. D-01
no cambia: Return confirma el campo y no acepta el panel (tests/test_enter_no_acepta_panel.py).
"""

import unittest

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_qt


def _qtest():
    import importlib
    for modulo in ("PySide6", "PySide2", "PySide"):
        try:
            return importlib.import_module(modulo + ".QtTest")
        except ImportError:
            continue
    raise unittest.SkipTest("QtTest no disponible")


@requiere_qt
class MedidaConfirmaAlTerminarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._QtTest = _qtest()

    def _teclear_y_confirmar(self, campo, texto):
        """Escribe `texto` sobre el valor actual, confirma con Return y devuelve los cambios."""
        from freecad.vdo.qt_compat import QtCore
        emitidos = []
        campo.valueChanged.connect(emitidos.append)
        campo.selectAll()
        self._QtTest.QTest.keyClicks(campo, texto)
        self._QtTest.QTest.keyClick(campo, QtCore.Qt.Key_Return)
        return emitidos

    def test_medida_vdo_decimal_teclear_200_emite_un_cambio(self):
        from freecad.vdo.ui.qt import VDO_DoubleSpinBox
        campo = VDO_DoubleSpinBox()
        campo.setRange(0, 3000)
        campo.setValue(0.0)
        self.assertEqual(self._teclear_y_confirmar(campo, "200"), [200.0])

    def test_campo_del_builder_teclear_200_emite_un_cambio(self):
        from freecad.vdo.ui.form_builder import FormField
        campo = FormField({"tipo": "double_spin", "clave": "x", "etiqueta": "X",
                           "valor_defecto": 0.0, "rango": (0, 3000), "decimales": 1})
        widget = campo.crear_widget(None)
        self.assertEqual(self._teclear_y_confirmar(widget, "200"), [200.0])

    def test_medida_vdo_entera_teclear_200_emite_un_cambio(self):
        from freecad.vdo.ui.qt import VDO_SpinBox
        campo = VDO_SpinBox()
        campo.setRange(0, 3000)
        campo.setValue(0)
        self.assertEqual(self._teclear_y_confirmar(campo, "200"), [200])


if __name__ == "__main__":
    unittest.main()
