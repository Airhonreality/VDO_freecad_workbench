"""R15-03 (ronda 16): el Ancho del zócalo no tiene un tope escrito a mano.

Antes, la especificación del formulario (datos/formularios.py) fijaba `rango` (1, 4000) para
Ancho. Al teclear 5000 o 6000 el campo quedaba en el máximo. La propiedad `Ancho` (PropertyLength)
y el núcleo (zocalo_core) no tienen ese tope: solo exigen un valor positivo.

Las pruebas leen la fila `ancho` de ZOCALO_GRUPOS, la misma que usa la UI, y no fijan el máximo.
Usan dos anchos por encima del tope anterior. Ningún número de la referencia aparece en la lógica.
"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ANCHOS_PRUEBA = (6000.0, 12000.0)


def _fila_ancho():
    from freecad.vdo.datos.formularios import ZOCALO_GRUPOS
    for _titulo, filas in ZOCALO_GRUPOS:
        for fila in filas:
            if fila.get("clave") == "ancho":
                return fila
    raise AssertionError("el formulario del zócalo no tiene el campo ancho")


@requiere_qt
class ZocaloAnchoFormularioTests(unittest.TestCase):
    def setUp(self):
        qapplication()

    def test_el_campo_ancho_acepta_medidas_por_encima_del_antiguo_tope(self):
        from freecad.vdo.qt_compat import QtWidgets
        from freecad.vdo.ui.form_builder import FormBuilder
        from freecad.vdo.datos.formularios import ZOCALO_GRUPOS

        contenedor = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(contenedor)
        fb = FormBuilder(contenedor)
        titulo, filas = ZOCALO_GRUPOS[0]
        fb.construir_grupo(layout, titulo, filas)
        spin = fb.widget("ancho")

        for ancho in ANCHOS_PRUEBA:
            with self.subTest(ancho=ancho):
                spin.setValue(ancho)
                self.assertEqual(spin.value(), ancho)

    def test_el_rango_del_campo_no_limita_la_medida_positiva_de_la_propiedad(self):
        fila = _fila_ancho()
        rango = fila.get("rango")
        # Sin tope escrito a mano: el máximo, si existe, no puede ser menor que la medida pedida.
        self.assertIsNotNone(rango)
        self.assertGreaterEqual(rango[1], max(ANCHOS_PRUEBA))


@requiere_freecad
class ZocaloAnchoCreacionTests(unittest.TestCase):
    def setUp(self):
        import FreeCAD as App
        self.doc = App.newDocument("TestZocaloAnchoSinTope")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        import FreeCAD as App
        App.closeDocument(self.nombre_doc)

    def test_un_zocalo_con_ancho_grande_se_crea_con_esa_medida(self):
        from freecad.vdo.cad import zocalo as ZC
        for ancho in ANCHOS_PRUEBA:
            with self.subTest(ancho=ancho):
                obj = ZC.make_zocalo(self.doc, {
                    "nombre": f"Zocalo_ancho_{int(ancho)}",
                    "ancho": ancho,
                    "fondo": 580,
                    "alto_zocalo": 100,
                    "espesor_tablero": 18,
                    "distancia_frente": 50,
                    "distancia_costados": 0,
                    "distancia_trasera": 20,
                    "tiene_trasera": True,
                    "amarres_intermedios": 0,
                })
                self.doc.recompute()
                self.assertAlmostEqual(float(obj.Ancho), ancho, places=6)
                self.assertTrue(obj.Shape.isValid())
                self.assertAlmostEqual(obj.Shape.BoundBox.XLength, ancho, places=3)


if __name__ == "__main__":
    unittest.main()
