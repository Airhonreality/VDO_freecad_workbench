"""Prueba de aceptación de QA-D05 por la vía de usuario (plan de corrección, 3.1).

Entradas −100, 0 y "abc" en el inspector y en el panel COCO: cada una muestra un
aviso dentro del inspector o del panel, el objeto no queda Invalid y el documento
(propiedades, deshacer, número de objetos) queda como estaba antes.

La entrada se hace con teclado (QTest), no llamando a los manejadores directamente.
El cuadro de aviso se sustituye por un mock que registra el padre y el texto.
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


def _foto(doc, obj):
    """Estado observable del documento: propiedades del COCO, deshacer y nº de objetos."""
    props = {}
    for nombre in obj.PropertiesList:
        if nombre in ("Shape", "Proxy"):
            continue  # geometría y envoltorio Python: no son datos del documento
        valor = repr(getattr(obj, nombre))
        if " at 0x" in valor:  # referencias a objetos Python (p. ej. ShapeMaterial): comparar por tipo
            valor = type(getattr(obj, nombre)).__name__
        props[nombre] = valor
    return {"props": props, "undo": doc.UndoCount, "objetos": len(doc.Objects),
            "tx": doc.HasPendingTransaction}


def _dentro_de(widget, ancestro):
    while widget is not None:
        if widget is ancestro:
            return True
        widget = widget.parent() if hasattr(widget, "parent") else None
    return False


@requiere_freecad
@requiere_qt
class AceptacionD05Tests(unittest.TestCase):
    maxDiff = None
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()
        cls._QtTest = _qt_test()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestAceptacionD05")
        self.obj = make_coco(self.doc, {"nombre": "COCO_D05", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()
        self.avisos: list[tuple[object, str]] = []
        from freecad.vdo.qt_compat import QtWidgets
        parche = mock.patch.object(
            QtWidgets.QMessageBox, "warning",
            side_effect=lambda padre, titulo, texto, *a, **k: self.avisos.append((padre, texto)))
        parche.start()
        self.addCleanup(parche.stop)
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)
        self.insp.cargar_coco(self.obj)
        self.insp.show()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    # --- utilidades de entrada por teclado -------------------------------------

    def _teclear(self, spin, texto):
        """Escribe ``texto`` en el spinbox como un usuario (seleccionar, teclear, Enter)."""
        from freecad.vdo.qt_compat import QtCore
        spin.setFocus()
        spin.lineEdit().selectAll()
        self._QtTest.QTest.keyClicks(spin, texto)
        self._QtTest.QTest.keyClick(spin, QtCore.Qt.Key_Return)

    def _avisos_nuevos(self, antes):
        return self.avisos[antes:]

    # --- inspector: cabecera de medidas ----------------------------------------

    def _probar_cabecera(self, spin_attr, nombre_medida, texto):
        spin = getattr(self.insp.micro_header, spin_attr)
        antes_valor = spin.value()
        foto_antes = _foto(self.doc, self.obj)
        n_avisos = len(self.avisos)

        self._teclear(spin, texto)
        self.doc.recompute()

        nuevos = self._avisos_nuevos(n_avisos)
        self.assertEqual(len(nuevos), 1, f"{nombre_medida} {texto!r}: sin aviso")
        padre, mensaje = nuevos[0]
        self.assertIn(nombre_medida, mensaje)
        self.assertTrue(_dentro_de(padre, self.insp),
                        f"{nombre_medida} {texto!r}: el aviso no sale del inspector")
        self.assertNotIn("Invalid", self.obj.State)
        self.assertEqual(_foto(self.doc, self.obj), foto_antes)
        self.assertEqual(spin.value(), antes_valor)

    def test_cabecera_menos_cien_avisa_y_no_cambia_el_documento(self):
        self._probar_cabecera("spin_w", "Ancho", "-100")

    def test_cabecera_cero_avisa_y_no_cambia_el_documento(self):
        self._probar_cabecera("spin_w", "Ancho", "0")
        self._probar_cabecera("spin_h", "Alto", "0")
        self._probar_cabecera("spin_d", "Fondo", "0")

    def test_cabecera_abc_no_entra_en_el_spinbox(self):
        # El spinbox filtra las letras: "abc" no llega a core ni genera aviso.
        # Lo que se comprueba es que el documento y el valor quedan como estaban.
        spin = self.insp.micro_header.spin_w
        foto_antes = _foto(self.doc, self.obj)
        valor_antes = spin.value()
        n_avisos = len(self.avisos)

        self._teclear(spin, "abc")
        self.doc.recompute()

        self.assertEqual(spin.value(), valor_antes)
        self.assertEqual(len(self._avisos_nuevos(n_avisos)), 0)
        self.assertNotIn("Invalid", self.obj.State)
        self.assertEqual(_foto(self.doc, self.obj), foto_antes)

    # --- panel COCO: accept ------------------------------------------------------

    def _panel(self):
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel
        panel = CocoUnifiedTaskPanel(self.obj, on_accept=None, on_cancel=None,
                                     auto_transaction=False)
        self.addCleanup(panel.form.deleteLater)
        return panel

    def _probar_panel(self, clave, texto, etiqueta):
        panel = self._panel()
        widget = panel.form_coco.campos[clave].widget
        valor_antes = widget.value()
        foto_antes = _foto(self.doc, self.obj)
        n_avisos = len(self.avisos)

        self._teclear(widget, texto)
        aceptado = panel.accept()
        self.doc.recompute()

        nuevos = self._avisos_nuevos(n_avisos)
        self.assertFalse(aceptado, f"{etiqueta} {texto!r}: el panel cerró")
        self.assertEqual(len(nuevos), 1, f"{etiqueta} {texto!r}: sin aviso")
        padre, mensaje = nuevos[0]
        self.assertIn(etiqueta, mensaje)
        self.assertTrue(_dentro_de(padre, panel.form),
                        f"{etiqueta} {texto!r}: el aviso no sale del panel")
        self.assertNotIn("Invalid", self.obj.State)
        self.assertEqual(_foto(self.doc, self.obj), foto_antes)
        self.assertEqual(widget.value(), valor_antes)

    def test_panel_menos_cien_avisa_y_no_cambia_el_documento(self):
        self._probar_panel("ancho", "-100", "Ancho")

    def test_panel_cero_avisa_y_no_cambia_el_documento(self):
        self._probar_panel("ancho", "0", "Ancho")

    def test_panel_abc_no_entra_en_el_spinbox(self):
        panel = self._panel()
        widget = panel.form_coco.campos["ancho"].widget
        valor_antes = widget.value()
        foto_antes = _foto(self.doc, self.obj)
        self._teclear(widget, "abc")
        self.assertEqual(widget.value(), valor_antes)
        self.assertEqual(_foto(self.doc, self.obj), foto_antes)
        self.assertNotIn("Invalid", self.obj.State)


if __name__ == "__main__":
    unittest.main()
