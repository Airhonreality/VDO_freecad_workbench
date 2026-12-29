"""R15-05 (ronda 16): al borrar el objeto que muestra, el inspector queda vacío.

Antes, el inspector solo reaccionaba a selecciones y cambios de medida. Tras borrar el COCO
mostrado seguían la cabecera (600 × 720 × 580 o las medidas del COCO), el árbol y las medidas
del chasis hasta que se seleccionaba otro objeto.

La prueba borra el objeto mostrado (un COCO de cada ancho y un panel) y comprueba que el
inspector queda sin objeto, sin medidas, sin árbol y con la cabecera deshabilitada. El caso de
control borra otro objeto y comprueba que el inspector sigue mostrando el suyo. Ningún número de
la referencia aparece en la lógica.
"""

from __future__ import annotations

import contextlib
import unittest

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

_DOC = "TestInspectorVacioAlBorrar"
ANCHOS_COCO = (1770.0, 2115.0)


@requiere_freecad
@requiere_qt
class InspectorVacioAlBorrarTests(unittest.TestCase):

    def setUp(self):
        import FreeCAD as App
        self.App = App
        qapplication()
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget
        self.inspector = VDOUniversalInspectorWidget()

    def tearDown(self):
        with contextlib.suppress(Exception):
            self.inspector.cerrar_inspector()
        self.inspector = None
        with contextlib.suppress(Exception):
            self.App.closeDocument(self.doc.Name)

    def _coco(self, nombre, ancho):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre, "ancho": ancho})
        self.doc.recompute()
        return coco

    def _panel(self, nombre):
        from freecad.vdo.creacion import crear_modulo_interactivo
        panel = crear_modulo_interactivo("panel_estandar", {"nombre": nombre})
        self.doc.recompute()
        return panel

    def _comprobar_vacio(self):
        from freecad.vdo.ui.inspector_paginas import PAGE_CHASIS
        from freecad.vdo.ui.selection_bridge import VDOSelectionBridge
        insp = self.inspector
        self.assertIsNone(insp._obj_actual)
        self.assertEqual(insp.tipo_actual(), VDOSelectionBridge.TARGET_UNKNOWN)
        self.assertEqual(insp.pagina_actual(), PAGE_CHASIS)
        self.assertEqual(insp.master_tree.topLevelItemCount(), 0)
        for spin in (insp.micro_header.spin_w, insp.micro_header.spin_h,
                     insp.micro_header.spin_d, insp.micro_header.spin_e):
            self.assertFalse(spin.isEnabled())
            self.assertEqual(spin.value(), spin.minimum())
        self.assertEqual(insp.pagina_chasis.lbl_ancho.text(), "—")
        if insp.preview is not None:
            self.assertIsNone(insp.preview._resolved)

    def test_borrar_el_coco_mostrado_vacia_el_inspector(self):
        for i, ancho in enumerate(ANCHOS_COCO):
            with self.subTest(ancho=ancho):
                coco = self._coco(f"COCO_mostrado_{i}", ancho)
                self.inspector.mostrar_objeto(coco)
                self.assertEqual(self.inspector._obj_actual.Name, coco.Name)
                self.assertEqual(self.inspector.micro_header.spin_w.value(), ancho)
                self.doc.removeObject(coco.Name)
                self.doc.recompute()
                self._comprobar_vacio()

    def test_borrar_el_panel_mostrado_vacia_el_inspector(self):
        panel = self._panel("Panel_mostrado")
        self.inspector.mostrar_objeto(panel)
        self.assertEqual(self.inspector._obj_actual.Name, panel.Name)
        self.doc.removeObject(panel.Name)
        self.doc.recompute()
        self._comprobar_vacio()

    def test_borrar_otro_objeto_no_vacia_el_inspector(self):
        mostrado = self._coco("COCO_control_mostrado", ANCHOS_COCO[0])
        otro = self._coco("COCO_control_borrado", ANCHOS_COCO[1])
        self.inspector.mostrar_objeto(mostrado)
        self.doc.removeObject(otro.Name)
        self.doc.recompute()
        self.assertIsNotNone(self.inspector._obj_actual)
        self.assertEqual(self.inspector._obj_actual.Name, mostrado.Name)
        self.assertEqual(self.inspector.micro_header.spin_w.value(), ANCHOS_COCO[0])


if __name__ == "__main__":
    unittest.main()
