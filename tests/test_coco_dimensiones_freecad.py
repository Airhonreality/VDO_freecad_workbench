"""Pruebas FreeCAD del objeto COCO frente a medidas no válidas (D-05).

Comprueban que ninguna entrada deja el objeto en estado Invalid: la creación
rechaza antes de crear nada, la guarda de propiedades revierte la edición
directa, el lote escribe las cuatro medidas juntas y deshacer/reabrir
conservan las medidas.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest

import FreeCAD as App

from freecad.vdo.cad.coco import asignar_dimensiones_coco, make_coco
from freecad.vdo.core.errores import ParametroInvalido
from tests.soporte.requisitos import requiere_freecad


def _cfg(**cambios):
    cfg = {"nombre": "COCO_T", "alto": 720.0, "ancho": 600.0,
           "fondo_modulo": 580.0, "espesor": 18}
    cfg.update(cambios)
    return cfg


@requiere_freecad
class CocoDimensionesCreacionTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestCocoDimensionesCreacion")

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _coco(self, **cambios):
        obj = make_coco(self.doc, _cfg(**cambios))
        self.doc.recompute()
        return obj

    def test_configuracion_por_defecto_no_queda_invalida(self):
        obj = self._coco()
        self.assertNotIn("Invalid", obj.State)
        self.assertGreater(obj.Shape.Volume, 0)

    def test_medidas_no_validas_no_crean_objeto(self):
        casos = ({"ancho": -100.0}, {"ancho": 0.0}, {"ancho": 1.0},
                 {"alto": 0.0}, {"alto": -5.0}, {"fondo_modulo": -1.0},
                 {"espesor": 0}, {"espesor": -18}, {"ancho": float("nan")},
                 {"ancho": "abc"})
        for cambios in casos:
            with self.subTest(cambios=cambios):
                antes = len(self.doc.Objects)
                with self.assertRaises(ParametroInvalido):
                    make_coco(self.doc, _cfg(**cambios))
                self.assertEqual(len(self.doc.Objects), antes)

    def test_limites_validos_no_quedan_invalidos(self):
        casos = ({"ancho": 36.5}, {"alto": 18.1}, {"fondo_modulo": 0.01},
                 {"espesor": 1}, {"espesor": 299})
        for cambios in casos:
            with self.subTest(cambios=cambios):
                obj = self._coco(**cambios)
                self.assertNotIn("Invalid", obj.State)
                self.assertGreater(obj.Shape.Volume, 0)

    def test_crear_con_medida_invalida_no_deja_transaccion_abierta(self):
        from freecad.vdo.cad.guardian import vdo_guard
        from freecad.vdo.creacion import crear_modulo_interactivo
        App.setActiveDocument(self.doc.Name)
        vdo_guard(self.doc)  # crea las hojas Params: no son parte de la creación
        antes = len(self.doc.Objects)
        with self.assertRaises(ParametroInvalido):
            crear_modulo_interactivo("coco_4c", {"ancho": -100.0})
        self.assertFalse(self.doc.HasPendingTransaction)
        self.assertEqual(len(self.doc.Objects), antes)


@requiere_freecad
class CocoDimensionesGuardaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestCocoDimensionesGuarda")
        self.obj = make_coco(self.doc, _cfg())
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_edicion_directa_invalida_se_revierte(self):
        self.obj.Ancho = -100.0
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 600.0)
        self.assertNotIn("Invalid", self.obj.State)

    def test_edicion_directa_de_espesor_que_no_cabe_se_revierte(self):
        self.obj.Espesor = 300
        self.doc.recompute()
        self.assertEqual(int(self.obj.Espesor), 18)
        self.assertNotIn("Invalid", self.obj.State)

    def test_edicion_directa_valida_se_acepta(self):
        self.obj.Ancho = 550.0
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 550.0)
        self.assertNotIn("Invalid", self.obj.State)

    def test_asignacion_invalida_no_toca_el_objeto(self):
        with self.assertRaises(ParametroInvalido):
            asignar_dimensiones_coco(self.obj, {"ancho": -100.0})
        self.assertEqual(float(self.obj.Ancho), 600.0)

    def test_lote_acepta_combinacion_valida_aunque_un_paso_intermedio_no_lo_sea(self):
        # Con espesor 18, ancho 30 no cabe; con espesor 10 sí. El lote solo valida el final.
        asignar_dimensiones_coco(self.obj, {"ancho": 30.0, "espesor": 10})
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 30.0)
        self.assertEqual(int(self.obj.Espesor), 10)
        self.assertNotIn("Invalid", self.obj.State)

    def test_deshacer_tras_asignacion_por_lote_vuelve_a_la_medida_anterior(self):
        self.doc.openTransaction("Editar dimensiones COCO")
        asignar_dimensiones_coco(self.obj, {"ancho": 550.0})
        self.doc.commitTransaction()
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 550.0)
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 600.0)
        self.assertNotIn("Invalid", self.obj.State)

    def test_guardar_y_reabrir_conserva_medidas(self):
        carpeta = tempfile.mkdtemp(prefix="vdo_d05_")
        self.addCleanup(shutil.rmtree, carpeta, True)
        ruta = os.path.join(carpeta, "coco_d05.FCStd")
        self.doc.saveAs(ruta)
        nombre = self.doc.Name
        App.closeDocument(nombre)
        self.doc = App.openDocument(ruta)
        self.doc.recompute()
        obj = self.doc.getObject("COCO_T")
        self.assertEqual(float(obj.Ancho), 600.0)
        self.assertEqual(float(obj.Alto), 720.0)
        self.assertEqual(int(obj.Espesor), 18)
        self.assertNotIn("Invalid", obj.State)


if __name__ == "__main__":
    unittest.main()
