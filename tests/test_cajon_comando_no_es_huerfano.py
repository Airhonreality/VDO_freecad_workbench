"""R12-A (ronda 14, tarea 1b): el panel del COCO solo retira los insertos que él creó.

Antes, ui/coco_unified_task._eliminar_huerfanos borraba todo hijo del COCO que no estuviera en la
cuadrícula. Un cajón creado con el comando (con su COCO seleccionado) cuelga del COCO pero no está
en la cuadrícula, así que cada Aceptar del COCO lo borraba, con o sin cambio de Ancho.

Ahora un inserto solo es de la cuadrícula si lleva su vano (VDO_Vano_ID, como la puerta). Los
insertos del comando no lo llevan y no se tocan. Se usan dos COCO y dos anchos (600 y 900).
Ningún nombre ni medida de la referencia aparece en la lógica.
"""

from __future__ import annotations

import json
import types
import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

_DOC = "DocCajonNoHuerfanoR14"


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


def _layout_estable():
    """Cuadrícula con ids de celda deterministas: como el documento guardado, sobrevive entre aceptaciones."""
    from freecad.vdo.core.layout_matriz import Layout
    from tests.soporte.vano_ids_coco import texto_sin_ids_de_celda
    return Layout.loads(texto_sin_ids_de_celda(Layout()))


def _editor(ancho, alto):
    """Cuadrícula de un COCO de medidas dadas (la cavidad interior descuenta 2 espesores de 18)."""
    from freecad.vdo.core.layout_resolucion import resolve_layout
    layout = _layout_estable()
    resolved = resolve_layout(layout, ancho - 36.0, alto - 36.0, 18.0)
    return types.SimpleNamespace(
        layout=layout, _resolved_map={c.label: c for c in resolved.walk_cells()})


@requiere_freecad
@requiere_qt
class CajonComandoNoHuerfanoTests(unittest.TestCase):
    def setUp(self):
        qapplication()
        from freecad.vdo.cad.coco import make_coco
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.coco_a = make_coco(self.doc, {"nombre": "COCO_Huerfano_A", "ancho": 600.0,
                                           "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        self.coco_b = make_coco(self.doc, {"nombre": "COCO_Huerfano_B", "ancho": 600.0,
                                           "alto": 720.0, "fondo_modulo": 580.0, "espesor": 18})
        for coco in (self.coco_a, self.coco_b):
            if not hasattr(coco, "VDO_Contenido_JSON"):
                coco.addProperty("App::PropertyString", "VDO_Contenido_JSON", "VDO")
            coco.VDO_Contenido_JSON = "{}"

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _aceptar(self, coco, ancho, contenido="{}"):
        """Camino de Aceptar del panel COCO: escribe medidas, cuadrícula y huérfanos."""
        from freecad.vdo.cad.coco import asignar_dimensiones_coco
        asignar_dimensiones_coco(coco, {"ancho": ancho})
        coco.VDO_Contenido_JSON = contenido
        panel = _panel_falso()()
        panel.editor_divisiones = _editor(ancho, float(coco.Alto))
        panel._construir_insertos(coco)
        self.doc.recompute()

    def _cajon_de_comando(self, coco, nombre):
        from freecad.vdo.cad.cajon import make_cajon
        return make_cajon(self.doc, {"nombre": nombre, "parent_coco": coco})

    def _nombres(self, coco):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        return sorted(o.Name for o in insertos_propios(coco))

    def test_cajon_de_comando_sobrevive_a_aceptar_sin_cambiar_ancho(self):
        caj = self._cajon_de_comando(self.coco_a, "Cajon_Cmd_A")
        self.doc.recompute()
        nombre = caj.Name
        self._aceptar(self.coco_a, 600.0)
        self.assertIsNotNone(self.doc.getObject(nombre))
        self.assertEqual(self._nombres(self.coco_a), [nombre])

    def test_cajon_de_comando_sobrevive_a_cambiar_ancho(self):
        caj_a = self._cajon_de_comando(self.coco_a, "Cajon_Cmd_A")
        caj_b = self._cajon_de_comando(self.coco_b, "Cajon_Cmd_B")
        self.doc.recompute()
        nombre_a, nombre_b = caj_a.Name, caj_b.Name
        self._aceptar(self.coco_a, 900.0)
        self.assertIsNotNone(self.doc.getObject(nombre_a))
        self.assertIsNotNone(self.doc.getObject(nombre_b))
        self.assertEqual(self._nombres(self.coco_a), [nombre_a])
        self.assertEqual(self._nombres(self.coco_b), [nombre_b])

    def test_cajon_de_cuadricula_se_mantiene_y_se_borra_al_vaciar_su_celda(self):
        id_00 = _layout_estable().get_cell(0, 0).id
        contenido = json.dumps({id_00: {"tipo": "cajon", "config": {
            "nombre": "Cajon_Cuad_A", "cantidad": 1, "corredera": "Oculta",
            "apertura": "Tirador", "vdo_vano_id": id_00}}})
        self._aceptar(self.coco_a, 600.0, contenido)
        self.assertEqual(len(self._nombres(self.coco_a)), 1)
        self._aceptar(self.coco_a, 900.0, contenido)
        self.assertEqual(len(self._nombres(self.coco_a)), 1)
        self._aceptar(self.coco_a, 900.0, "{}")
        self.assertEqual(self._nombres(self.coco_a), [])

    def test_aceptar_un_coco_no_toca_los_insertos_de_otro(self):
        caj_b = self._cajon_de_comando(self.coco_b, "Cajon_Ajeno_B")
        self.doc.recompute()
        nombre_b = caj_b.Name
        self._aceptar(self.coco_a, 900.0)
        self.assertIsNotNone(self.doc.getObject(nombre_b))
        self.assertEqual(self._nombres(self.coco_b), [nombre_b])


if __name__ == "__main__":
    unittest.main()
