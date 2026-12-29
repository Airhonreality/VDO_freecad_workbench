"""R36-02 (ronda 39): el botón Subdiv del vano abre su panel en la interfaz real.

Recorrido: el COCO en el inspector universal, el vano hoja en el árbol, el botón Subdiv del dock.
Se pulsa con su señal (click()). Se comprueba que el sub-panel queda visible, que el clic cae en el
botón (widgetAt en su centro, a la anchura de dock de ~360 px) y que el número de hojas no cambia
(D-45: Subdiv solo abre el panel; la división se aplica con Aplicar).
"""

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ANCHO_DOCK = 360
ALTO_DOCK = 700


@requiere_freecad
@requiere_qt
class SubdivBotonInterfazTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestSubdivBotonInterfaz")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.insp.resize(ANCHO_DOCK, ALTO_DOCK)
        self.insp.show()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _vano_hoja_seleccionado(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout
        from freecad.vdo.qt_compat import QtCore

        self.coco = make_coco(self.doc, {"nombre": "COCO_Subdiv_Ifaz", "alto": 1000.0,
                                         "ancho": 600.0, "fondo_modulo": 580.0})
        self.coco.VDO_Divisiones = Layout().dumps()
        self.doc.recompute()
        self.insp.mostrar_objeto(self.coco)
        self._qapp.processEvents()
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
        self.fail("el árbol no tiene vano hoja")

    def test_pulsar_subdiv_muestra_el_panel_y_no_cambia_las_hojas(self):
        self._vano_hoja_seleccionado()
        pagina = self.insp.pagina_vano
        boton = pagina.btn_dock["subdividir"]
        hojas_antes = self.coco.VDO_Divisiones

        boton.click()
        self._qapp.processEvents()

        panel = pagina.stack_dock.widget(0)
        self.assertEqual(pagina.stack_dock.currentIndex(), 0)
        self.assertTrue(panel.isVisible(), "el sub-panel Subdiv no se muestra")
        self.assertEqual(self.coco.VDO_Divisiones, hojas_antes)

    def test_el_clic_en_el_boton_subdiv_llega_al_boton(self):
        # Hit-test a la anchura de dock: el punto central del botón lo devuelve el propio botón.
        from freecad.vdo.qt_compat import QtWidgets

        self._vano_hoja_seleccionado()
        boton = self.insp.pagina_vano.btn_dock["subdividir"]
        self.assertTrue(boton.isVisible(), "el botón Subdiv no está visible")
        centro = boton.mapToGlobal(boton.rect().center())

        self.assertIs(QtWidgets.QApplication.widgetAt(centro), boton)


if __name__ == "__main__":
    unittest.main()
