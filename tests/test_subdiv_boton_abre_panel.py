"""Ronda 36 (D-45): el botón "Subdiv" del vano abre el panel de subdivisión y no divide.

La división se aplica solo con "Aplicar Subdivisión" del panel. Recorrido de usuario: el COCO
seleccionado en el inspector universal, el vano hoja de la rama "Vanos y Cavidades", el botón
"Subdiv", el panel (modo y N partes o posiciones) y "Aplicar Subdivisión".

(a) Pulsar Subdiv no cambia el número de hojas del vano (control: antes de pulsar, 1 hoja;
    después, 1 hoja) y no cambia VDO_Divisiones. Falla antes del cambio (el clic dividía).
(b) Aplicar desde el panel sí divide, en dos casos: modo Equitativo con N partes = 2, y modo
    Posiciones con una balda en 300 mm. Cada caso usa su propio COCO.

Los valores de la referencia no aparecen en el código del producto; en esta prueba solo se usan
como entradas, con dos vanos de tamaño distinto.
"""

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ESPESOR = 18.0
ANCHO_COCO = 600.0


@requiere_freecad
@requiere_qt
class SubdivBotonAbrePanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestSubdivBotonAbrePanel")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.insp.show()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, alto_vano):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout

        coco = make_coco(self.doc, {"nombre": f"COCO_Boton_{alto_vano:g}",
                                    "alto": alto_vano + 2 * ESPESOR,
                                    "ancho": ANCHO_COCO, "fondo_modulo": 580.0})
        coco.VDO_Divisiones = Layout().dumps()
        self.doc.recompute()
        self.insp.mostrar_objeto(coco)
        self._qapp.processEvents()
        return coco

    def _clic_en_vano_hoja(self):
        """Clic en el vano sin subdividir de la rama "Vanos y Cavidades" del árbol."""
        from freecad.vdo.qt_compat import QtCore

        raiz = self.insp.master_tree.topLevelItem(0)
        rama = next(raiz.child(i) for i in range(raiz.childCount())
                    if "Vanos" in raiz.child(i).text(0))
        for i in range(rama.childCount()):
            item = rama.child(i)
            datos = item.data(0, QtCore.Qt.UserRole)
            if datos and datos.get("tipo") == "vano" and not datos["cell"].children:
                self.insp.master_tree.itemClicked.emit(item, 0)
                self._qapp.processEvents()
                return
        self.fail("no hay vano hoja en el árbol")

    def _boton_aplicar(self):
        from freecad.vdo.qt_compat import QtWidgets

        pagina = self.insp.pagina_vano
        return next(b for b in pagina.findChildren(QtWidgets.QPushButton)
                    if "Aplicar Subdivisión" in b.text())

    def _indice_modo(self, fragmento):
        pagina = self.insp.pagina_vano
        indice = next((i for i in range(pagina.combo_dist.count())
                       if fragmento in pagina.combo_dist.itemText(i)), None)
        self.assertIsNotNone(indice, f"el panel no ofrece el modo «{fragmento}»")
        return indice

    def _hojas_visor(self):
        """Vanos hoja (w, h) que muestra el inspector."""
        return [(round(c.w, 3), round(c.h, 3))
                for c in self.insp._resolved_layout.walk_cells() if not c.children]

    def test_pulsar_subdiv_no_divide_el_vano(self):
        alto_vano = 1800.0
        coco = self._coco(alto_vano)
        self._clic_en_vano_hoja()
        pagina = self.insp.pagina_vano

        # Control antes de pulsar: un solo vano hoja.
        self.assertEqual(len(self._hojas_visor()), 1)
        division_antes = coco.VDO_Divisiones

        pagina.btn_dock["subdividir"].click()
        self._qapp.processEvents()
        self.doc.recompute()

        # El panel se abre, pero el vano no cambia.
        self.assertEqual(pagina.stack_dock.currentIndex(), 0)
        self.assertEqual(len(self._hojas_visor()), 1)
        self.assertEqual(coco.VDO_Divisiones, division_antes)

    def test_aplicar_desde_el_panel_con_n_partes_divide_en_dos(self):
        alto_vano = 1800.0
        self._coco(alto_vano)
        self._clic_en_vano_hoja()
        pagina = self.insp.pagina_vano
        pagina.btn_dock["subdividir"].click()
        self._qapp.processEvents()

        pagina.combo_eje.setCurrentIndex(0)
        pagina.spin_n_partes.setValue(2)
        pagina.combo_dist.setCurrentIndex(self._indice_modo("Equitativo"))
        self._boton_aplicar().click()
        self._qapp.processEvents()
        self.doc.recompute()

        alto_util = alto_vano - ESPESOR
        self.assertEqual(sorted(h for _w, h in self._hojas_visor()),
                         [alto_util / 2, alto_util / 2])

    def test_aplicar_desde_el_panel_con_posicion_divide_en_la_balda(self):
        alto_vano = 1800.0
        posicion = 300.0
        self._coco(alto_vano)
        self._clic_en_vano_hoja()
        pagina = self.insp.pagina_vano
        pagina.btn_dock["subdividir"].click()
        self._qapp.processEvents()

        pagina.combo_eje.setCurrentIndex(0)
        pagina.combo_dist.setCurrentIndex(self._indice_modo("Posiciones"))
        pagina.edit_posiciones.setText(f"{posicion:g}")
        self._boton_aplicar().click()
        self._qapp.processEvents()
        self.doc.recompute()

        # Medida desde la cara inferior del vano: una balda de espesor ESPESOR en `posicion`.
        esperadas = sorted([posicion, alto_vano - posicion - ESPESOR])
        self.assertEqual(sorted(h for _w, h in self._hojas_visor()), esperadas)


if __name__ == "__main__":
    unittest.main()
