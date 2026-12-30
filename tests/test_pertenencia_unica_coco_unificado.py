"""D-08 (ronda 11): el panel unificado del COCO usa el único escritor de la pertenencia.

Antes, ui/coco_unified_task.py escribía `Hijos` (lista completa) y `ParentCOCO` por su cuenta, sin
pasar por cad/cascada_borrado.asociar_inserto. Ahora cada inserto se asocia con asociar_inserto.

Se recorre el camino real del panel (_construir_insertos: contenido de celdas -> hijos -> huérfanos)
sobre dos COCO, con un cajón en uno y una puerta en el otro. No se fija `Hijos` ni `ParentCOCO` a
mano. Ningún nombre ni medida de la referencia aparece en la lógica.
"""

from __future__ import annotations

import json
import types
import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

_DOC = "DocPertenenciaUnicaD11"


def _panel_falso():
    """Clase sustituta del panel: presta solo los métodos de construcción de insertos."""
    from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel as P

    class _PanelFalso:
        _construir_insertos = P._construir_insertos
        _leer_contenido_tuplas = P._leer_contenido_tuplas
        _insertar_hijos_vanos = P._insertar_hijos_vanos
        _eliminar_huerfanos = P._eliminar_huerfanos
        _construir_cajones = P._construir_cajones
        _construir_puerta = P._construir_puerta
        _asignar_propiedades_cajon = P._asignar_propiedades_cajon

    return _PanelFalso


def _asegurar_contenido(coco):
    if not hasattr(coco, "VDO_Contenido_JSON"):
        coco.addProperty("App::PropertyString", "VDO_Contenido_JSON", "VDO")


@requiere_freecad
@requiere_qt
class PertenenciaUnicaCocoUnificadoTests(unittest.TestCase):
    def setUp(self):
        qapplication()
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout
        from freecad.vdo.core.layout_resolucion import resolve_layout
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.coco_a = make_coco(self.doc, {"nombre": "COCO_Pert_A", "ancho": 600.0,
                                           "alto": 720.0, "fondo_modulo": 580.0,
                                           "espesor": 18})
        self.coco_b = make_coco(self.doc, {"nombre": "COCO_Pert_B", "ancho": 600.0,
                                           "alto": 720.0, "fondo_modulo": 580.0,
                                           "espesor": 18})
        _asegurar_contenido(self.coco_a)
        _asegurar_contenido(self.coco_b)
        layout = Layout()
        resolved = resolve_layout(layout, 564.0, 684.0, 18.0)
        self.editor = types.SimpleNamespace(
            layout=layout, _resolved_map={c.label: c for c in resolved.walk_cells()})

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _panel(self):
        panel = _panel_falso()()
        panel.editor_divisiones = self.editor
        return panel

    def _id_00(self):
        return self.editor.layout.get_cell(0, 0).id

    def _contenido(self, tipo, cfg):
        return json.dumps({self._id_00(): {"tipo": tipo, "config": cfg}})

    def _cfg_cajon(self, nombre):
        return {"nombre": nombre, "cantidad": 1, "corredera": "Oculta", "apertura": "Tirador",
                "vdo_vano_id": "(0,0)"}

    def _cfg_puerta(self, nombre):
        return {"nombre": nombre, "ancho": 0.0, "alto": 0.0, "espesor": 18, "pos_x": 0.0,
                "pos_y": 0.0, "pos_z": 0.0, "tipo_montaje": "Parche",
                "tipo_sistema": "Batiente Vertical", "vdo_vano_id": "(0,0)"}

    def _construir(self, coco, tipo, cfg):
        coco.VDO_Contenido_JSON = self._contenido(tipo, cfg)
        self._panel()._construir_insertos(coco)
        self.doc.recompute()

    def _nombres(self, objs):
        return sorted(o.Name for o in objs)

    def test_cada_coco_conserva_solo_su_inserto(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self._construir(self.coco_a, "cajon", self._cfg_cajon("Cajon_Pert_A"))
        self._construir(self.coco_b, "puerta", self._cfg_puerta("Puerta_Pert_B"))

        hijos_a = insertos_propios(self.coco_a)
        hijos_b = insertos_propios(self.coco_b)
        self.assertEqual(len(hijos_a), 1)
        self.assertEqual(len(hijos_b), 1)
        self.assertTrue(hijos_a[0].Name.startswith("Cajon_Pert_A"))
        self.assertTrue(hijos_b[0].Name.startswith("Puerta_Pert_B"))
        self.assertEqual(hijos_a[0].ParentCOCO.Name, self.coco_a.Name)
        self.assertEqual(hijos_b[0].ParentCOCO.Name, self.coco_b.Name)

    def test_reconstruir_no_duplica_ni_cruza_insertos(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self._construir(self.coco_a, "cajon", self._cfg_cajon("Cajon_Pert_A"))
        self._construir(self.coco_b, "puerta", self._cfg_puerta("Puerta_Pert_B"))
        antes_a = self._nombres(insertos_propios(self.coco_a))
        antes_b = self._nombres(insertos_propios(self.coco_b))

        self._construir(self.coco_a, "cajon", self._cfg_cajon("Cajon_Pert_A"))
        self._construir(self.coco_b, "puerta", self._cfg_puerta("Puerta_Pert_B"))

        self.assertEqual(self._nombres(insertos_propios(self.coco_a)), antes_a)
        self.assertEqual(self._nombres(insertos_propios(self.coco_b)), antes_b)
        self.assertEqual(self._nombres(insertos_propios(self.coco_a)), antes_a)
        self.assertEqual(self._nombres(insertos_propios(self.coco_b)), antes_b)

    def test_el_panel_usa_el_escritor_unico_de_la_pertenencia(self):
        from freecad.vdo.cad import cascada_borrado
        from freecad.vdo.ui import coco_unified_task as modulo
        self.assertIs(modulo.asociar_inserto, cascada_borrado.asociar_inserto)

        with mock.patch.object(modulo, "asociar_inserto",
                               wraps=cascada_borrado.asociar_inserto) as espia:
            self._construir(self.coco_a, "cajon", self._cfg_cajon("Cajon_Espia_A"))
            self._construir(self.coco_b, "puerta", self._cfg_puerta("Puerta_Espia_B"))

        llamadas = {(c.args[0].Name, c.args[1].Name) for c in espia.call_args_list}
        self.assertEqual(len(espia.call_args_list), 2)
        self.assertTrue(any(p == self.coco_a.Name and h.startswith("Cajon_Espia_A")
                            for p, h in llamadas))
        self.assertTrue(any(p == self.coco_b.Name and h.startswith("Puerta_Espia_B")
                            for p, h in llamadas))

    def test_quitar_el_inserto_del_contenido_lo_retira_del_coco(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self._construir(self.coco_a, "cajon", self._cfg_cajon("Cajon_Quitar_A"))
        self._construir(self.coco_b, "puerta", self._cfg_puerta("Puerta_Quitar_B"))
        nombre_cajon = insertos_propios(self.coco_a)[0].Name

        self.coco_a.VDO_Contenido_JSON = "{}"
        self._panel()._construir_insertos(self.coco_a)
        self.doc.recompute()

        self.assertEqual(insertos_propios(self.coco_a), [])
        self.assertIsNone(self.doc.getObject(nombre_cajon))
        self.assertEqual(len(insertos_propios(self.coco_b)), 1)


if __name__ == "__main__":
    unittest.main()
