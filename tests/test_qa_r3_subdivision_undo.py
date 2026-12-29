"""QA R3 (DF-07, H-17): subdividir se deshace en un paso (DP-09).

- Pulsar la pestaña "Subdividir" del dock solo prepara el panel: no escribe geometría ni abre
  transacción de deshacer.
- "Aplicar Subdivisión" escribe una vez, en una sola transacción. Un doc.undo() devuelve el vano
  al estado original (una hoja), no a un estado intermedio.
- "Restaurar Vacío" (quitar) también deshace en un paso; este caso no tenía defecto (REFUTADO).

Semántica igual que /tmp/vdo_qa/run-20261228/REV_F0F1/h17/h17_una_accion.py: se cuentan las
entradas que crea cada acción (doc.UndoCount) y se aplica un solo doc.undo().
"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


def _hojas(texto):
    from freecad.vdo.core.layout_matriz import Layout
    return sorted(c.label for c in Layout.loads(texto or "").iter_all() if not c.children)


@requiere_freecad
@requiere_qt
class SubdivisionUndoTests(unittest.TestCase):
    """Una acción de la GUI sobre el vano raíz = una entrada de deshacer."""

    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget
        self.doc = App.newDocument("TestR3Subdivision")
        self.obj = make_coco(self.doc, {"nombre": "COCO_R3", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()
        self.original = getattr(self.obj, "VDO_Divisiones", "") or ""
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

    def _divisiones(self):
        return getattr(self.obj, "VDO_Divisiones", "") or ""

    def test_pulsar_subdividir_no_escribe_ni_abre_transaccion(self):
        pv = self.insp.pagina_vano
        self._seleccionar_raiz()
        base = self.doc.UndoCount
        pv.btn_dock["subdividir"].click()
        self.doc.recompute()
        self.assertEqual(self.doc.UndoCount, base)
        self.assertEqual(self._divisiones(), self.original)
        self.assertEqual(_hojas(self._divisiones()), ["(x1, y1)"])

    def test_aplicar_subdivision_una_entrada_y_un_deshacer_restaura_original(self):
        pv = self.insp.pagina_vano
        self._seleccionar_raiz()
        base = self.doc.UndoCount
        pv.btn_dock["subdividir"].click()
        pv.combo_eje.setCurrentIndex(1)  # eje X (Vertical)
        pv.spin_n_partes.setValue(2)
        self._boton("Aplicar Subdivisión").click()
        self.doc.recompute()
        self.assertEqual(self.doc.UndoCount - base, 1)
        self.assertEqual(_hojas(self._divisiones()), ["(x1.1, y1)", "(x1.2, y1)"])

        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(self.doc.UndoCount, base)
        self.assertEqual(self._divisiones(), self.original)
        self.assertEqual(_hojas(self._divisiones()), ["(x1, y1)"])

    def test_restaurar_vacio_tras_subdividir_deshace_en_un_paso(self):
        pv = self.insp.pagina_vano
        self._seleccionar_raiz()
        pv.btn_dock["subdividir"].click()
        pv.combo_eje.setCurrentIndex(1)
        pv.spin_n_partes.setValue(2)
        self._boton("Aplicar Subdivisión").click()
        self.doc.recompute()
        subdividido = self._divisiones()

        self._seleccionar_raiz()
        base = self.doc.UndoCount
        self._boton("Restaurar Vacío").click()
        self.doc.recompute()
        self.assertEqual(self.doc.UndoCount - base, 1)
        self.assertEqual(_hojas(self._divisiones()), ["(x1, y1)"])

        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(self._divisiones(), subdividido)
        self.assertEqual(_hojas(self._divisiones()), ["(x1.1, y1)", "(x1.2, y1)"])


if __name__ == "__main__":
    unittest.main()
