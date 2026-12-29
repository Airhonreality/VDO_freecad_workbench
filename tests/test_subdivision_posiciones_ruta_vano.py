"""Ronda 35 (R34-04, D-23): la ruta real hasta el modo Posiciones desde un COCO.

Recorrido de usuario, sin atajos: el COCO seleccionado en el inspector universal, el vano en la
rama "Vanos y Cavidades", el botón "Subdiv" del panel del vano, el modo Posiciones, el texto y el
botón "Aplicar Subdivisión". Las hojas resultantes son las del visor del inspector.

Esta prueba es de control: la ruta ya funciona en HEAD. Fija la ruta única (vano) para que no
vuelva a faltar. La pestaña Divisiones del COCO no es una ruta a Posiciones; no se prueba aquí.

Dos conjuntos distintos. Medidas desde arriba, convertidas a la posición del formulario
(H - d - espesor). Sin constantes de la referencia en el código.
"""

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ESPESOR = 18.0
ANCHO_COCO = 600.0


def _alturas_hojas_esperadas(alto_vano, distancias_desde_arriba):
    """Alturas de los vanos hoja que dejan las baldas medidas desde arriba.

    Cada balda ocupa [p, p + espesor] desde la cara inferior del vano (p = H - d - espesor). Los
    tramos van de un borde al siguiente: el primero empieza en 0 y cada uno posterior en la cara
    superior de la balda anterior (p + espesor). El último termina en H.
    """
    ps = sorted(alto_vano - d - ESPESOR for d in distancias_desde_arriba)
    inicios = [0.0] + [p + ESPESOR for p in ps]
    finales = ps + [alto_vano]
    return sorted(round(fin - ini, 3) for ini, fin in zip(inicios, finales))


@requiere_freecad
@requiere_qt
class SubdivisionPosicionesRutaVanoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestSubdivisionRutaVano")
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

        coco = make_coco(self.doc, {"nombre": f"COCO_Ruta_{alto_vano:g}",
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

    def _recorrido_usuario(self, texto):
        """Árbol -> Subdiv -> modo Posiciones -> texto -> Aplicar Subdivisión."""
        from freecad.vdo.qt_compat import QtWidgets

        pagina = self.insp.pagina_vano
        self._clic_en_vano_hoja()
        pagina.btn_dock["subdividir"].click()
        self._qapp.processEvents()
        indice = next((i for i in range(pagina.combo_dist.count())
                       if "Posiciones" in pagina.combo_dist.itemText(i)), None)
        self.assertIsNotNone(indice, "el panel del vano no ofrece el modo Posiciones")
        self.assertFalse(pagina.edit_posiciones.isHidden(), "falta el campo Posiciones")
        pagina.combo_dist.setCurrentIndex(indice)
        pagina.edit_posiciones.setText(texto)
        boton = next(b for b in pagina.findChildren(QtWidgets.QPushButton)
                     if "Aplicar Subdivisión" in b.text())
        boton.click()
        self._qapp.processEvents()

    def _alturas_hojas_visor(self):
        """Alturas de los vanos hoja que muestra el inspector tras aplicar."""
        return sorted(round(c.h, 3) for c in self.insp._resolved_layout.walk_cells()
                      if not c.children)

    def test_una_balda_desde_arriba_en_vano_de_2250(self):
        alto_vano = 2250.0
        distancias = [590.0]
        self._coco(alto_vano)
        self._recorrido_usuario(
            "; ".join(f"{alto_vano - d - ESPESOR:.1f}" for d in distancias))
        self.assertEqual(self._alturas_hojas_visor(),
                         _alturas_hojas_esperadas(alto_vano, distancias))

    def test_dos_baldas_desde_arriba_en_vano_de_1500(self):
        alto_vano = 1500.0
        distancias = [300.0, 1200.0]
        self._coco(alto_vano)
        self._recorrido_usuario(
            "; ".join(f"{alto_vano - d - ESPESOR:.1f}" for d in distancias))
        self.assertEqual(self._alturas_hojas_visor(),
                         _alturas_hojas_esperadas(alto_vano, distancias))


if __name__ == "__main__":
    unittest.main()
