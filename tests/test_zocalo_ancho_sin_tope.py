"""R15-03 (ronda 16) y topes de Fondo y Alto (ronda 17): el zócalo no tiene topes escritos a mano.

Antes, la especificación del formulario (datos/formularios.py) fijaba `rango` (1, 4000) para
Ancho, (1, 2000) para Fondo y (1, 400) para Alto zócalo. Las propiedades y el núcleo no tienen esos
topes: solo exigen un valor positivo. Los tres campos usan RANGO_MEDIDA_POSITIVA.

Las pruebas leen las filas de ZOCALO_GRUPOS, las mismas que usa la UI, y no fijan el máximo.
Usan medidas por encima de los topes anteriores. Ningún número de la referencia aparece en la lógica.
"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ANCHOS_PRUEBA = (6000.0, 12000.0)
FONDO_PRUEBA = 2500.0  # por encima del antiguo tope de Fondo (2000)
ALTO_PRUEBA = 780.0  # por encima del antiguo tope de Alto zócalo (400); valor de cuerpo


def _fila(clave):
    from freecad.vdo.datos.formularios import ZOCALO_GRUPOS
    for _titulo, filas in ZOCALO_GRUPOS:
        for fila in filas:
            if fila.get("clave") == clave:
                return fila
    raise AssertionError(f"el formulario del zócalo no tiene el campo {clave}")


def _fila_ancho():
    return _fila("ancho")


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

    def test_fondo_y_alto_usan_el_rango_de_la_medida_positiva(self):
        from freecad.vdo.core.zocalo_core import RANGO_MEDIDA_POSITIVA
        for clave in ("fondo", "alto"):
            with self.subTest(campo=clave):
                self.assertEqual(tuple(_fila(clave)["rango"]), RANGO_MEDIDA_POSITIVA)

    def test_fondo_y_alto_zocalo_aceptan_medidas_por_encima_del_antiguo_tope(self):
        from freecad.vdo.qt_compat import QtWidgets
        from freecad.vdo.ui.form_builder import FormBuilder
        from freecad.vdo.datos.formularios import ZOCALO_GRUPOS

        contenedor = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(contenedor)
        fb = FormBuilder(contenedor)
        titulo, filas = ZOCALO_GRUPOS[0]
        fb.construir_grupo(layout, titulo, filas)
        for clave, medida in (("fondo", FONDO_PRUEBA), ("alto", ALTO_PRUEBA)):
            with self.subTest(campo=clave):
                spin = fb.widget(clave)
                spin.setValue(medida)
                self.assertEqual(spin.value(), medida)

    def test_alto_de_cuerpo_de_780_no_tiene_tope_en_su_formulario(self):
        # El alto de cuerpo (COCO_MEDIDAS) ya admitía 780; se comprueba que su rango lo incluye.
        from freecad.vdo.datos.formularios import COCO_MEDIDAS
        filas = COCO_MEDIDAS[1]
        rango = next(f["rango"] for f in filas if f.get("clave") == "alto")
        self.assertLessEqual(rango[0], ALTO_PRUEBA)
        self.assertGreaterEqual(rango[1], ALTO_PRUEBA)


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

    def test_un_zocalo_con_fondo_580_y_alto_100_se_crea(self):
        from freecad.vdo.cad import zocalo as ZC
        obj = ZC.make_zocalo(self.doc, {
            "nombre": "Zocalo_fondo_alto",
            "ancho": 6000,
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
        self.assertAlmostEqual(float(obj.Fondo), 580, places=6)
        self.assertAlmostEqual(float(obj.AltoZocalo), 100, places=6)
        self.assertTrue(obj.Shape.isValid())


if __name__ == "__main__":
    unittest.main()
