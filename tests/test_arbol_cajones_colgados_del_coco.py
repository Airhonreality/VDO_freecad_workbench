"""D-02 (ronda 8, OBS-02): los cajones cuelgan del COCO que los contiene en el árbol.

Antes, ui/view_provider_base.VDOViewProviderBase.claimChildren devolvía [] para todos los
módulos, así que FreeCAD dejaba cada cajón en la raíz del árbol aunque el modelo lo tuviera
en el COCO. La pertenencia es ParentCOCO == COCO (cad/cascada_borrado.insertos_propios, que
calcula la lista al leerla; el COCO no guarda enlace a sus hijos, D-09).

Se prueban dos COCO distintos con cajones distintos, un COCO sin cajones (no cambia) y un
cajón ajeno (no lo reclama ningún COCO).
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad


class _VistaFalsa:
    """Sustituto mínimo del ViewObject: el proxy solo necesita Object y Proxy."""

    def __init__(self, obj):
        self.Object = obj
        self.Proxy = None


@requiere_freecad
class CajonesColgadosDelCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestCajonesColgados")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco_con_cajones(self, nombre, n):
        from freecad.vdo.cad.cajon import make_cajon
        from freecad.vdo.cad.coco import make_coco
        coco = make_coco(self.doc, {"nombre": nombre, "alto": 720.0,
                                    "ancho": 600.0, "fondo_modulo": 580.0})
        cajones = [make_cajon(self.doc, {"nombre": f"{nombre}_Caj_{i:02d}",
                                         "parent_coco": coco})
                   for i in range(1, n + 1)]
        self.doc.recompute()
        return coco, cajones

    def _reclamados(self, obj):
        from freecad.vdo.ui.view_providers import ViewProviderCoco
        proxy = ViewProviderCoco(_VistaFalsa(obj))
        return [hijo.Name for hijo in proxy.claimChildren()]

    def test_cada_coco_reclama_sus_cajones_y_no_los_del_otro(self):
        coco_a, cajones_a = self._coco_con_cajones("COCO_Uno", 2)
        coco_b, cajones_b = self._coco_con_cajones("COCO_Dos", 1)

        self.assertEqual(sorted(self._reclamados(coco_a)),
                         sorted(c.Name for c in cajones_a))
        self.assertEqual(sorted(self._reclamados(coco_b)),
                         sorted(c.Name for c in cajones_b))

    def test_el_cajon_esta_entre_los_hijos_del_coco_del_modelo(self):
        coco, cajones = self._coco_con_cajones("COCO_Modelo", 2)
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        hijos_modelo = {h.Name for h in insertos_propios(coco)}
        for caj in cajones:
            self.assertIn(caj.Name, hijos_modelo)
            self.assertIn(caj.Name, self._reclamados(coco))

    def test_coco_sin_cajones_no_reclama_nada(self):
        from freecad.vdo.cad.coco import make_coco
        vacio = make_coco(self.doc, {"nombre": "COCO_Vacio", "alto": 720.0,
                                     "ancho": 600.0, "fondo_modulo": 580.0})
        self.doc.recompute()
        self.assertEqual(self._reclamados(vacio), [])

    def test_cajon_ajeno_no_lo_reclama_ningun_coco(self):
        from freecad.vdo.cad.cajon import make_cajon
        coco, _cajones = self._coco_con_cajones("COCO_Tres", 1)
        ajeno = make_cajon(self.doc, {"nombre": "Cajon_Ajeno"})  # sin ParentCOCO
        self.doc.recompute()
        self.assertNotIn(ajeno.Name, self._reclamados(coco))

    def test_cajon_no_reclama_hijos(self):
        from freecad.vdo.ui.view_provider_base import ViewProviderCajon
        _coco, cajones = self._coco_con_cajones("COCO_Cuatro", 1)
        proxy = ViewProviderCajon(_VistaFalsa(cajones[0]))
        self.assertEqual(proxy.claimChildren(), [])


if __name__ == "__main__":
    unittest.main()
