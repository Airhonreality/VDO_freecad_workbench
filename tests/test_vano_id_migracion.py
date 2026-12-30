"""Migración de enlaces legados al cargar un COCO (VDO_Divisiones sin ids de celda).

Al abrir el documento (CocoFeature.onDocumentRestored) se traducen:
  - VDO_Vano_ID de los insertos (puertas, cajones): "(c,r)" -> id de la celda de esa posición.
  - Claves de VDO_Contenido_JSON: "c,r" -> id de la celda de esa posición.
Un enlace sin celda (posición o etiqueta que ya no existe) queda marcado "huerfano:<enlace>":
aviso, y nunca se reasigna a otra celda.
"""

import json
import os
import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt
from tests.soporte.vano_ids_coco import (
    borrar_carpeta,
    carpeta_temporal,
    crear_coco,
    editor_para,
    geometria,
    guardar_y_reabrir,
    layout_dos_columnas,
    panel_falso,
    preparar_coco_legado,
    puerta_de,
    texto_sin_ids_de_celda,
)

_DOC = "DocVanoIdMigracion"


class _DocLegadoBase(unittest.TestCase):
    """Documento con COCO legado y una puerta; cada test decide el enlace de la puerta."""

    vano_puerta = "(1,0)"
    clave_contenido = "1,0"

    def setUp(self):
        qapplication()
        self.carpeta = carpeta_temporal()
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        coco = crear_coco(self.doc, "COCO_Migra")
        self.puerta = preparar_coco_legado(
            self.doc, coco, vano_puerta=self.vano_puerta,
            clave_contenido=self.clave_contenido)
        self.geometria_previa = geometria(self.puerta)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        if App.getDocument(self.nombre_doc) is not None:
            App.closeDocument(self.nombre_doc)
        borrar_carpeta(self.carpeta)

    def _cargar(self):
        self.doc = guardar_y_reabrir(self.doc, self.carpeta)
        self.nombre_doc = self.doc.Name
        return self.doc.getObject("COCO_Migra")

    def _id_celda_posicion(self, col, row):
        from freecad.vdo.core.layout_matriz import Layout
        return Layout.loads(texto_sin_ids_de_celda(layout_dos_columnas())).get_cell(col, row).id


@requiere_freecad
@requiere_qt
class MigracionDePuertaAlCargarTests(_DocLegadoBase):

    def test_puerta_legada_queda_con_el_id_de_su_celda_y_geometria_intacta(self):
        coco = self._cargar()

        puerta = puerta_de(coco)
        self.assertEqual(puerta.VDO_Vano_ID, self._id_celda_posicion(1, 0))
        self.assertEqual(geometria(puerta), self.geometria_previa)

    def test_dos_cargas_dan_los_mismos_ids(self):
        coco = self._cargar()
        primera = puerta_de(coco).VDO_Vano_ID
        claves_primera = list(json.loads(coco.VDO_Contenido_JSON))
        # Se cierra sin guardar: el fichero sigue siendo el legado y la segunda carga migra igual.
        ruta = os.path.join(self.carpeta, self.nombre_doc + ".FCStd")
        App.closeDocument(self.nombre_doc)

        self.doc = App.openDocument(ruta)
        self.nombre_doc = self.doc.Name
        coco = self.doc.getObject("COCO_Migra")
        segunda = puerta_de(coco).VDO_Vano_ID
        claves_segunda = list(json.loads(coco.VDO_Contenido_JSON))

        self.assertEqual(primera, segunda)
        self.assertEqual(claves_primera, claves_segunda)
        self.assertEqual(primera, self._id_celda_posicion(1, 0))


@requiere_freecad
@requiere_qt
class ContenidoLegadoSeReclavaTests(_DocLegadoBase):

    def test_clave_posicional_del_contenido_pasa_a_id_de_celda(self):
        coco = self._cargar()

        contenido = json.loads(coco.VDO_Contenido_JSON)
        self.assertEqual(list(contenido), [self._id_celda_posicion(1, 0)])

    def test_tras_reordenar_el_contenido_sigue_a_su_celda(self):
        from freecad.vdo.core.layout_matriz import Layout, buscar_celda_por_id
        coco = self._cargar()
        clave, = json.loads(coco.VDO_Contenido_JSON)
        etiqueta_original = buscar_celda_por_id(Layout.loads(coco.VDO_Divisiones), clave).label

        layout = Layout.loads(coco.VDO_Divisiones)
        layout.columns.reverse()
        coco.VDO_Divisiones = layout.dumps()

        celda = buscar_celda_por_id(layout, clave)
        self.assertEqual(celda.label, etiqueta_original)
        self.assertNotEqual(layout.get_cell(1, 0).label, etiqueta_original)


@requiere_freecad
@requiere_qt
class EnlaceHuerfanoTests(_DocLegadoBase):
    vano_puerta = "(5,0)"  # no existe: el layout solo tiene dos columnas
    clave_contenido = "5,0"

    def test_huerfano_avisa_y_no_se_reasigna_ni_mueve_la_puerta(self):
        with mock.patch.object(App.Console, "PrintWarning") as aviso:
            coco = self._cargar()

        puerta = puerta_de(coco)
        self.assertEqual(puerta.VDO_Vano_ID, "huerfano:(5,0)")
        self.assertIn("huerfano:5,0", json.loads(coco.VDO_Contenido_JSON))
        self.assertEqual(geometria(puerta), self.geometria_previa)
        self.assertNotIn(self._id_celda_posicion(1, 0), json.loads(coco.VDO_Contenido_JSON))
        mensajes = " ".join(str(c.args[0]) for c in aviso.call_args_list)
        self.assertIn("(5,0)", mensajes)

    def test_huerfano_no_se_liga_a_la_celda_nueva_que_ocupe_su_posicion(self):
        from freecad.vdo.core.layout_matriz import Layout
        coco = self._cargar()
        layout = Layout.loads(coco.VDO_Divisiones)
        for _ in range(4):
            layout.add_column()  # ahora existe la posición (5,0)
        nueva = layout.get_cell(5, 0)
        coco.VDO_Divisiones = layout.dumps()

        coco = self._cargar()

        puerta = puerta_de(coco)
        self.assertEqual(puerta.VDO_Vano_ID, "huerfano:(5,0)")
        self.assertNotEqual(puerta.VDO_Vano_ID, nueva.id)
        self.assertNotIn(nueva.id, json.loads(coco.VDO_Contenido_JSON))


@requiere_freecad
@requiere_qt
class EtiquetaLegadaTests(_DocLegadoBase):
    """Claves escritas por el inspector antes del id: la etiqueta visible "(x2, y1)"."""
    vano_puerta = "(x2, y1)"
    clave_contenido = "(x2, y1)"

    def test_etiqueta_se_migra_a_la_celda_con_esa_etiqueta(self):
        coco = self._cargar()

        puerta = puerta_de(coco)
        self.assertEqual(puerta.VDO_Vano_ID, self._id_celda_posicion(1, 0))
        self.assertEqual(list(json.loads(coco.VDO_Contenido_JSON)),
                         [self._id_celda_posicion(1, 0)])


if __name__ == "__main__":
    unittest.main()
