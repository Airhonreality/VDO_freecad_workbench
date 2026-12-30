"""Reordenar pistas no mueve la puerta de su vano: la identidad es el id de celda.

Antes, la puerta se reconstruía por su posición (col,row): al reordenar las columnas, la posición
(1,0) pasaba a ser otra celda y la puerta cambiaba de medida en silencio. Ahora la puerta y su
contenido van por id. El documento se guarda y se vuelve a abrir (ruta real de carga) antes de
reordenar; en la carga se migran los enlaces legados (ver test_vano_id_migracion).
"""

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt
from tests.soporte.vano_ids_coco import (
    ALTO_COCO,
    ANCHO_COCO,
    ESPESOR_COCO,
    borrar_carpeta,
    carpeta_temporal,
    crear_coco,
    editor_para,
    geometria,
    guardar_y_reabrir,
    panel_falso,
    preparar_coco_legado,
    puerta_de,
)

_DOC = "DocVanoIdReordenar"


@requiere_freecad
@requiere_qt
class PuertaSigueSuCeldaTrasReordenarTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        self.carpeta = carpeta_temporal()
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.coco = crear_coco(self.doc, "COCO_Reordenar")
        preparar_coco_legado(self.doc, self.coco, vano_puerta="(1,0)")
        self.doc = guardar_y_reabrir(self.doc, self.carpeta)
        self.coco = self.doc.getObject("COCO_Reordenar")

    def tearDown(self):
        App.closeDocument(self.doc.Name)
        borrar_carpeta(self.carpeta)

    def test_puerta_conserva_medida_y_posicion_tras_reordenar_columnas(self):
        from freecad.vdo.cad.colocacion_insertos import posicion_insertos_en_coco
        from freecad.vdo.core.layout_matriz import Layout, buscar_celda_por_id

        puerta = puerta_de(self.coco)
        antes = geometria(puerta)
        layout_antes = Layout.loads(self.coco.VDO_Divisiones)
        id_celda_derecha = layout_antes.get_cell(1, 0).id

        layout = Layout.loads(self.coco.VDO_Divisiones)
        layout.columns.reverse()  # la celda derecha pasa a la posición (0,0)
        self.assertNotEqual(layout.get_cell(1, 0).id, id_celda_derecha)
        self.coco.VDO_Divisiones = layout.dumps()

        panel = panel_falso(editor_para(layout))
        panel._construir_insertos(self.coco)
        self.doc.recompute()

        # La celda derecha ocupa ahora la primera posición: la puerta sigue a SU celda (mismo ancho
        # y la posición nominal de la celda reordenada). Antes se movía a la celda que ocupara (1,0).
        celda = buscar_celda_por_id(layout, id_celda_derecha)
        rc = editor_para(layout)._resolved_map[celda.label]
        x, z = posicion_insertos_en_coco(ALTO_COCO, ANCHO_COCO, ESPESOR_COCO,
                                         rc.nominal_x, rc.nominal_z)
        puerta = puerta_de(self.coco)
        self.assertAlmostEqual(float(puerta.Ancho), rc.w, places=6)
        self.assertAlmostEqual(float(puerta.Alto), rc.h, places=6)
        self.assertAlmostEqual(puerta.Placement.Base.x, x, places=6)
        self.assertAlmostEqual(puerta.Placement.Base.z, z, places=6)
        self.assertEqual(puerta.VDO_Vano_ID, id_celda_derecha)
        self.assertNotEqual(antes, geometria(puerta))  # la celda cambió de sitio: X sí cambia


if __name__ == "__main__":
    unittest.main()
