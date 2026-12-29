"""R12-A / D-09 (ronda 14): la pertenencia se guarda una sola vez, en el hijo (ParentCOCO).

Antes, COCO.Hijos (enlace guardado) y hijo.ParentCOCO formaban un ciclo en el grafo de dependencias:
FreeCAD imprimía "The graph must be a DAG" y los objetos quedaban Touched tras recalcular.

Se usan dos COCO con un cajón cada uno, en posiciones distintas. Cambiar el Ancho de uno no debe
crear arista COCO -> hijo, no debe dejar nada Touched y no debe borrar ni mover ningún inserto.
Un archivo antiguo con `Hijos` guardado se abre sin el enlace y sin ciclo.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "DocCicloCocoR14"


@requiere_freecad
class CicloCocoInsertosTests(unittest.TestCase):
    def setUp(self):
        from freecad.vdo.cad.cajon import make_cajon
        from freecad.vdo.cad.coco import make_coco
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.coco_a = make_coco(self.doc, {"nombre": "COCO_Ciclo_A", "ancho": 600.0,
                                           "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        self.coco_b = make_coco(self.doc, {"nombre": "COCO_Ciclo_B", "ancho": 500.0,
                                           "alto": 700.0, "fondo_modulo": 560.0, "espesor": 16})
        self.caj_a = make_cajon(self.doc, {
            "nombre": "Cajon_Ciclo_A", "parent_coco": self.coco_a,
            "local_placement": App.Placement(App.Vector(30.0, 0.0, 40.0), App.Rotation())})
        self.caj_b = make_cajon(self.doc, {
            "nombre": "Cajon_Ciclo_B", "parent_coco": self.coco_b,
            "local_placement": App.Placement(App.Vector(120.0, 0.0, 90.0), App.Rotation())})
        self.doc.recompute()
        self.temporal = tempfile.mkdtemp(prefix="vdo_r14_ciclo_")

    def tearDown(self):
        if self.nombre_doc in App.listDocuments():
            App.closeDocument(self.nombre_doc)
        shutil.rmtree(self.temporal, ignore_errors=True)

    def _nombres(self, objs):
        return sorted(o.Name for o in objs if o is not None)

    def test_el_coco_no_tiene_arista_hacia_sus_insertos(self):
        self.assertNotIn(self.caj_a.Name, self._nombres(self.coco_a.OutList))
        self.assertNotIn(self.caj_b.Name, self._nombres(self.coco_b.OutList))

    def test_el_hijo_apunta_a_su_coco_por_parentcoco(self):
        self.assertEqual(self.caj_a.ParentCOCO.Name, self.coco_a.Name)
        self.assertEqual(self.caj_b.ParentCOCO.Name, self.coco_b.Name)

    def test_cambiar_ancho_no_crea_ciclo_ni_deja_nada_touched(self):
        from freecad.vdo.cad.coco import asignar_dimensiones_coco
        asignar_dimensiones_coco(self.coco_a, {"ancho": 900.0})
        self.doc.recompute()
        for obj in self.doc.Objects:
            self.assertEqual(list(obj.State), ["Up-to-date"], obj.Name)

    def test_cambiar_ancho_no_borra_ni_cambia_la_pertenencia(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        from freecad.vdo.cad.coco import asignar_dimensiones_coco
        asignar_dimensiones_coco(self.coco_a, {"ancho": 900.0})
        self.doc.recompute()
        self.assertIsNotNone(self.doc.getObject(self.caj_a.Name))
        self.assertIsNotNone(self.doc.getObject(self.caj_b.Name))
        self.assertEqual(self._nombres(insertos_propios(self.coco_a)), [self.caj_a.Name])
        self.assertEqual(self._nombres(insertos_propios(self.coco_b)), [self.caj_b.Name])

    def test_archivo_con_hijos_guardado_se_abre_sin_ciclo(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        # Archivo antiguo: COCO.Hijos guardado como propiedad de enlace.
        if "Hijos" not in self.coco_a.PropertiesList:
            self.coco_a.addProperty("App::PropertyLinkList", "Hijos", "VDO")
        self.coco_a.Hijos = [self.caj_a]
        self.doc.recompute()
        ruta = os.path.join(self.temporal, "legado.FCStd")
        nombre_coco, nombre_caj = self.coco_a.Name, self.caj_a.Name
        self.doc.saveAs(ruta)
        App.closeDocument(self.nombre_doc)
        abierto = App.openDocument(ruta)
        try:
            abierto.recompute()
            coco = abierto.getObject(nombre_coco)
            caj = abierto.getObject(nombre_caj)
            self.assertNotIn("Hijos", coco.PropertiesList)
            self.assertNotIn(nombre_caj, self._nombres(coco.OutList))
            for obj in abierto.Objects:
                self.assertEqual(list(obj.State), ["Up-to-date"], obj.Name)
            self.assertEqual(self._nombres(insertos_propios(coco)), [nombre_caj])
        finally:
            App.closeDocument(abierto.Name)
            self.nombre_doc = None


if __name__ == "__main__":
    unittest.main()
