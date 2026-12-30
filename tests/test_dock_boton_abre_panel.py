"""Ronda 37 (D-46): los botones Cajón, Puerta y Vacío del dock del vano solo abren su panel.

La acción sobre el vano la aplica el botón "Aplicar" del panel. Recorrido de usuario: el COCO
seleccionado en el inspector universal, el vano hoja de la rama "Vanos y Cavidades", el botón
del dock, el panel y, si procede, "Insertar Cajón".

(a) Cajón sobre vano vacío: pulsar no añade cajón (control: 0 antes del clic, 0 después).
(b) Puerta sobre vano vacío: pulsar no añade puerta (control: 0 antes, 0 después).
(c) Vacío sobre vano con cajón: pulsar no borra el cajón (control: el cajón existe antes).
(d) Insertar Cajón con las medidas por defecto del panel sí añade el cajón (control de que
    Aplicar sigue funcionando).

Cada caso usa un COCO de altura distinta. Los valores de la referencia no aparecen en el
código del producto; las alturas solo son entradas de prueba.
"""

import json
import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ESPESOR = 18.0
ANCHO_COCO = 600.0


@requiere_freecad
@requiere_qt
class DockBotonAbrePanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestDockBotonAbrePanel")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.insp.show()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco_y_vano(self, alto_vano):
        """COCO de un solo vano seleccionado en el inspector. Devuelve el id de celda del vano."""
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout

        self.coco = make_coco(self.doc, {"nombre": f"COCO_Dock_{alto_vano:g}",
                                         "alto": alto_vano + 2 * ESPESOR,
                                         "ancho": ANCHO_COCO, "fondo_modulo": 580.0})
        self.coco.VDO_Divisiones = Layout().dumps()
        self.doc.recompute()
        self.insp.mostrar_objeto(self.coco)
        self._qapp.processEvents()
        return self._clic_en_vano_hoja()

    def _clic_en_vano_hoja(self, indice=0):
        """Clic en el vano hoja número `indice` de "Vanos y Cavidades". Devuelve su id de celda.

        El contenido de celdas se persiste por id (no por etiqueta), así que el test lo usa igual.
        """
        from freecad.vdo.qt_compat import QtCore

        raiz = self.insp.master_tree.topLevelItem(0)
        rama = next(raiz.child(i) for i in range(raiz.childCount())
                    if "Vanos" in raiz.child(i).text(0))
        hojas = []
        for i in range(rama.childCount()):
            item = rama.child(i)
            datos = item.data(0, QtCore.Qt.UserRole)
            if datos and datos.get("tipo") == "vano" and not datos["cell"].children:
                hojas.append(item)
        if indice >= len(hojas):
            self.fail(f"el árbol tiene {len(hojas)} vanos hoja, no hay el {indice}")
        item = hojas[indice]
        self.insp.master_tree.itemClicked.emit(item, 0)
        self._qapp.processEvents()
        return item.data(0, QtCore.Qt.UserRole)["cell"].id

    def _dividir_en_dos_desde_el_panel(self):
        """Subdiv, modo Equitativo, N = 2 y Aplicar Subdivisión (el recorrido de D-45)."""
        pagina = self.insp.pagina_vano
        self._pulsar_dock("subdividir")
        pagina.combo_eje.setCurrentIndex(0)
        pagina.spin_n_partes.setValue(2)
        pagina.combo_dist.setCurrentIndex(next(i for i in range(pagina.combo_dist.count())
                                               if "Equitativo" in pagina.combo_dist.itemText(i)))
        self._boton_con_texto("Aplicar Subdivisión").click()
        self._qapp.processEvents()

    def _contenido(self):
        return json.loads(getattr(self.coco, "VDO_Contenido_JSON", "") or "{}")

    def _tipo_en(self, celda):
        return self._contenido().get(celda, {}).get("tipo")

    def _pulsar_dock(self, clave):
        self.insp.pagina_vano.btn_dock[clave].click()
        self._qapp.processEvents()

    def _boton_con_texto(self, fragmento):
        from freecad.vdo.qt_compat import QtWidgets

        return next(b for b in self.insp.pagina_vano.findChildren(QtWidgets.QPushButton)
                    if fragmento in b.text())

    def test_cajon_no_inserta_en_vano_vacio(self):
        celda = self._coco_y_vano(1800.0)
        self.assertIsNone(self._tipo_en(celda))  # control: el vano está vacío

        self._pulsar_dock("cajon")

        self.assertEqual(self.insp.pagina_vano.stack_dock.currentIndex(), 1)
        self.assertIsNone(self._tipo_en(celda))

    def test_puerta_no_inserta_en_vano_vacio(self):
        celda = self._coco_y_vano(2100.0)
        self.assertIsNone(self._tipo_en(celda))  # control: el vano está vacío

        self._pulsar_dock("puerta")

        self.assertEqual(self.insp.pagina_vano.stack_dock.currentIndex(), 2)
        self.assertIsNone(self._tipo_en(celda))

    def test_vacio_no_borra_el_cajon(self):
        celda = self._coco_y_vano(1500.0)
        self._pulsar_dock("cajon")
        self._boton_con_texto("Insertar Cajón").click()
        self._qapp.processEvents()
        self.assertEqual(self._tipo_en(celda), "cajon")  # control: el cajón existe

        self._pulsar_dock("vacio")

        self.assertEqual(self.insp.pagina_vano.stack_dock.currentIndex(), 3)
        self.assertEqual(self._tipo_en(celda), "cajon")

    def test_insertar_cajon_con_medidas_por_defecto_inserta(self):
        celda = self._coco_y_vano(2100.0)
        self._pulsar_dock("cajon")
        pagina = self.insp.pagina_vano

        self._boton_con_texto("Insertar Cajón").click()
        self._qapp.processEvents()

        self.assertEqual(self._tipo_en(celda), "cajon")
        self.assertEqual(self._contenido()[celda]["n_cajones"], pagina.spin_cajones.value())

    def test_insertar_cajon_no_depende_del_boton_marcado(self):
        # Independencia (D-46): Insertar Cajón emite "cajon" aunque otro botón del dock esté
        # marcado. Es el mismo contrato que Aplicar Subdivisión (D-45).
        celda = self._coco_y_vano(1500.0)
        self._pulsar_dock("cajon")
        self.insp.pagina_vano.btn_dock["cajon"].setChecked(False)
        self.insp.pagina_vano.btn_dock["vacio"].setChecked(True)

        self._boton_con_texto("Insertar Cajón").click()
        self._qapp.processEvents()

        self.assertEqual(self._tipo_en(celda), "cajon")

    def test_insertar_puerta_no_depende_del_boton_marcado(self):
        celda = self._coco_y_vano(1500.0)
        self._pulsar_dock("puerta")
        self.insp.pagina_vano.btn_dock["puerta"].setChecked(False)
        self.insp.pagina_vano.btn_dock["vacio"].setChecked(True)

        self._boton_con_texto("Insertar Puerta").click()
        self._qapp.processEvents()

        self.assertEqual(self._tipo_en(celda), "puerta")

    def test_restaurar_vacio_borra_solo_el_vano_mostrado(self):
        # Hallazgo de la ronda 37: "Restaurar Vacío" no llevaba la celda y actuaba sobre la raíz.
        self._coco_y_vano(1800.0)
        self._dividir_en_dos_desde_el_panel()
        celda_a = self._clic_en_vano_hoja(indice=0)
        celda_b = self._clic_en_vano_hoja(indice=1)
        self.assertNotEqual(celda_a, celda_b)

        self._clic_en_vano_hoja(indice=0)
        self._pulsar_dock("cajon")
        self._boton_con_texto("Insertar Cajón").click()
        self._clic_en_vano_hoja(indice=1)
        self._pulsar_dock("cajon")
        self._boton_con_texto("Insertar Cajón").click()
        self.assertEqual(self._tipo_en(celda_a), "cajon")  # control: los dos vanos tienen cajón
        self.assertEqual(self._tipo_en(celda_b), "cajon")

        self._pulsar_dock("vacio")
        self._boton_con_texto("Restaurar Vacío").click()
        self._qapp.processEvents()

        self.assertEqual(self._tipo_en(celda_a), "cajon")  # el otro vano no se toca
        self.assertIsNone(self._tipo_en(celda_b))


if __name__ == "__main__":
    unittest.main()
