"""IDs estables de celda (vano) en la matriz del COCO. Corre en modo puro.

Una puerta se liga a su vano por el id de la celda, no por su posición (col,row): reordenar las
pistas cambia qué celda cae en una posición, pero no el id. El texto "(col,row)" queda solo como
etiqueta visible; los enlaces legados se migran una vez, por posición, en migrar_vano_ids_legados.
"""

import hashlib
import json
import re
import unittest

from freecad.vdo.core import layout_matriz as lm
from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.core.layout_modelo import AXIS_X, AXIS_Y, Track
from freecad.vdo.core.layout_resolucion import resolve_layout

FORMATO_ID = re.compile(r"^v[0-9a-f]{6}$")


def _matriz_2x2():
    return Layout(
        columns=[Track("x1"), Track("x2")],
        rows=[Track("y1"), Track("y2")],
    )


def _todas_las_celdas(layout):
    return list(layout.iter_all())


def _legado_sin_ids():
    """Documento de antes de los ids: celdas indexadas por track, sin campo 'id'."""
    return {
        "version": 2,
        "columns": [{"id": "x1", "fixed": None}, {"id": "x2", "fixed": None}],
        "rows": [{"id": "y1", "fixed": None}],
        "cells": {
            "x1|y1": {"px": "1", "py": "1", "fixed": None},
            "x2|y1": {
                "px": "2", "py": "1", "fixed": None, "axis": "X",
                "children": [
                    {"px": "2.1", "py": "1", "fixed": None},
                    {"px": "2.2", "py": "1", "fixed": None},
                ],
            },
        },
    }


def _ids_del_json(data):
    """Todos los campos 'id' de celda, recorriendo los hijos."""
    pendientes = list(data["cells"].values())
    ids = []
    while pendientes:
        celda = pendientes.pop()
        ids.append(celda.get("id"))
        pendientes.extend(celda.get("children", []))
    return ids


class IdsDeCeldaTests(unittest.TestCase):

    def test_celdas_nuevas_tienen_id_unico_con_formato(self):
        layout = _matriz_2x2()
        layout.set_split(layout.get_cell(0, 0), AXIS_X, 3)
        layout.add_column()
        ids = [c.id for c in _todas_las_celdas(layout)]
        self.assertEqual(len(ids), len(set(ids)), "hay ids repetidos")
        for cell_id in ids:
            self.assertRegex(cell_id, FORMATO_ID)

    def test_id_sobrevive_a_dumps_y_loads(self):
        layout = _matriz_2x2()
        layout.set_split(layout.get_cell(1, 1), AXIS_Y, 2)
        antes = {c.label: c.id for c in _todas_las_celdas(layout)}

        recargado = Layout.loads(layout.dumps())

        despues = {c.label: c.id for c in _todas_las_celdas(recargado)}
        self.assertEqual(antes, despues)
        datos = json.loads(layout.dumps())
        self.assertTrue(all(i for i in _ids_del_json(datos)))

    def test_reordenar_pistas_no_cambia_id_ni_celda_buscada(self):
        layout = _matriz_2x2()
        celda_x2_y1 = layout.get_cell(1, 0)
        id_original = celda_x2_y1.id

        layout.columns.reverse()

        # La posición (1,0) ya apunta a otra celda: el enlace posicional se habría movido.
        self.assertIsNot(layout.get_cell(1, 0), celda_x2_y1)
        self.assertEqual(celda_x2_y1.id, id_original)
        encontrada = lm.buscar_celda_por_id(layout, id_original)
        self.assertIs(encontrada, celda_x2_y1)
        recargado = Layout.loads(layout.dumps())
        self.assertEqual(lm.buscar_celda_por_id(recargado, id_original).label,
                         celda_x2_y1.label)

    def test_buscar_encuentra_hijos_y_nietos(self):
        layout = Layout()
        layout.set_split(layout.get_cell(0, 0), AXIS_X, 3)
        hijo = layout.get_cell(0, 0).children[1]
        layout.set_split(hijo, AXIS_Y, 2)
        nieto = hijo.children[0]

        self.assertIs(lm.buscar_celda_por_id(layout, hijo.id), hijo)
        self.assertIs(lm.buscar_celda_por_id(layout, nieto.id), nieto)

    def test_buscar_id_inexistente_devuelve_none(self):
        self.assertIsNone(lm.buscar_celda_por_id(_matriz_2x2(), "vffffff"))
        self.assertIsNone(lm.buscar_celda_por_id(_matriz_2x2(), ""))

    def test_resolved_cell_expone_el_id_de_su_celda(self):
        layout = _matriz_2x2()
        layout.set_split(layout.get_cell(0, 0), AXIS_X, 2)
        resuelto = resolve_layout(layout, 600.0, 700.0, 18.0)
        recorridas = list(resuelto.walk_cells())
        self.assertTrue(recorridas)
        for rc in recorridas:
            self.assertEqual(rc.id, rc.cell.id)
            self.assertRegex(rc.id, FORMATO_ID)


class MigracionVanoIdsTests(unittest.TestCase):

    def test_enlace_posicional_se_traduce_al_id_de_esa_posicion(self):
        layout = _matriz_2x2()
        esperado = layout.get_cell(1, 0).id

        mapa, huerfanos = lm.migrar_vano_ids_legados(layout, {"(1,0)": "Puerta_(1,0)"})

        self.assertEqual(mapa, {"(1,0)": esperado})
        self.assertEqual(huerfanos, [])

    def test_clave_de_contenido_sin_parentesis_tambien_se_traduce(self):
        layout = _matriz_2x2()
        esperado = layout.get_cell(0, 1).id

        mapa, huerfanos = lm.migrar_vano_ids_legados(layout, {"0,1": "cajon"})

        self.assertEqual(mapa, {"0,1": esperado})
        self.assertEqual(huerfanos, [])

    def test_migracion_es_idempotente(self):
        layout = _matriz_2x2()
        enlaces = {"(1,0)": "a", "0,1": "b"}

        mapa1, huerfanos1 = lm.migrar_vano_ids_legados(layout, enlaces)
        volcado1 = layout.dumps()
        mapa2, huerfanos2 = lm.migrar_vano_ids_legados(layout, enlaces)

        self.assertEqual(mapa1, mapa2)
        self.assertEqual(huerfanos1, huerfanos2)
        self.assertEqual(layout.dumps(), volcado1)

        # Pasar de nuevo los ids ya migrados no los trata como huérfanos ni los cambia.
        ids_migrados = {v: "" for v in mapa1.values()}
        mapa3, huerfanos3 = lm.migrar_vano_ids_legados(layout, ids_migrados)
        self.assertEqual(mapa3, {v: v for v in mapa1.values()})
        self.assertEqual(huerfanos3, [])
        self.assertEqual(layout.dumps(), volcado1)

    def test_posicion_inexistente_queda_huerfana_y_no_se_reasigna(self):
        layout = _matriz_2x2()
        id_00 = layout.get_cell(0, 0).id
        numero_celdas = len(_todas_las_celdas(layout))

        mapa, huerfanos = lm.migrar_vano_ids_legados(
            layout, {"(5,0)": "perdida", "(0,0)": "ok", "vabcdef": "ruta"})

        self.assertEqual(mapa, {"(0,0)": id_00})
        self.assertEqual(sorted(huerfanos), sorted(["(5,0)", "vabcdef"]))
        self.assertEqual(len(_todas_las_celdas(layout)), numero_celdas)

    def test_documento_viejo_sin_ids_recibe_id_en_todas_las_celdas(self):
        texto = json.dumps(_legado_sin_ids())
        self.assertNotIn('"id"', json.dumps(_legado_sin_ids()["cells"]))

        layout = Layout.loads(texto)
        mapa, huerfanos = lm.migrar_vano_ids_legados(layout, {"(1,0)": "puerta"})

        self.assertEqual(huerfanos, [])
        self.assertEqual(mapa, {"(1,0)": layout.get_cell(1, 0).id})
        datos = json.loads(layout.dumps())
        ids = _ids_del_json(datos)
        self.assertEqual(len(ids), 4)  # 2 celdas raíz con la división + 2 hijos
        for cell_id in ids:
            self.assertRegex(cell_id, FORMATO_ID)
        self.assertEqual(len(set(ids)), len(ids))


def _id_derivado_esperado(ruta: str) -> str:
    return "v" + hashlib.sha1(ruta.encode("utf-8"), usedforsecurity=False).hexdigest()[:6]


class IdsDeterministasDocumentoViejoTests(unittest.TestCase):
    """Documentos sin ids: el id sale de la posición estructural, no del azar."""

    def test_cargar_dos_veces_la_misma_matriz_vieja_da_los_mismos_ids(self):
        texto = json.dumps(_legado_sin_ids())

        primera = [c.id for c in Layout.loads(texto).iter_all()]
        segunda = [c.id for c in Layout.loads(texto).iter_all()]

        self.assertEqual(primera, segunda)
        for cell_id in primera:
            self.assertRegex(cell_id, FORMATO_ID)

    def test_hija_derivada_de_su_padre_tiene_id_determinista(self):
        texto = json.dumps(_legado_sin_ids())

        layout = Layout.loads(texto)
        hija = layout.get_cell(1, 0).children[1]  # ruta "x2|y1/1"
        self.assertEqual(hija.id, _id_derivado_esperado("x2|y1/1"))

        otra_carga = Layout.loads(texto).get_cell(1, 0).children[1]
        self.assertEqual(hija.id, otra_carga.id)

    def test_celdas_no_comparten_id_tras_la_migracion(self):
        layout = Layout.loads(json.dumps(_legado_sin_ids()))
        lm.migrar_vano_ids_legados(layout, {"(1,0)": "puerta"})

        ids = [c.id for c in layout.iter_all()]
        self.assertEqual(len(ids), len(set(ids)), "hay ids repetidos")

    def test_id_existente_no_cambia_al_recargar(self):
        datos = _legado_sin_ids()
        datos["cells"]["x1|y1"]["id"] = "vabc123"

        primera = Layout.loads(json.dumps(datos))
        self.assertEqual(primera.get_cell(0, 0).id, "vabc123")
        segunda = Layout.loads(primera.dumps())

        self.assertEqual(segunda.get_cell(0, 0).id, "vabc123")
        self.assertEqual([c.id for c in primera.iter_all()],
                         [c.id for c in segunda.iter_all()])

    def test_colision_con_id_existente_se_resuelve_con_sufijo_determinista(self):
        datos = _legado_sin_ids()
        # Un id existente ocupa justo el id que derivaría la celda raíz "x1|y1".
        datos["cells"]["x2|y1"]["id"] = _id_derivado_esperado("x1|y1")

        layout = Layout.loads(json.dumps(datos))

        self.assertEqual(layout.get_cell(1, 0).id, _id_derivado_esperado("x1|y1"))
        self.assertEqual(layout.get_cell(0, 0).id, _id_derivado_esperado("x1|y1") + ".2")
        ids = [c.id for c in layout.iter_all()]
        self.assertEqual(len(ids), len(set(ids)))
        recargado = Layout.loads(layout.dumps())
        self.assertEqual(recargado.get_cell(0, 0).id, _id_derivado_esperado("x1|y1") + ".2")


class ReclaveContenidoLegadoTests(unittest.TestCase):
    """VDO_Contenido_JSON: las claves "c,r" pasan a id de celda; las huérfanas no se reasignan."""

    def test_claves_posicionales_se_reclavan_al_id_de_su_posicion(self):
        layout = _matriz_2x2()
        id_10 = layout.get_cell(1, 0).id
        id_01 = layout.get_cell(0, 1).id
        contenido = {"1,0": {"tipo": "puerta"}, "0,1": {"tipo": "cajon"}}

        mapa, huerfanos = lm.migrar_vano_ids_legados(layout, contenido)
        nuevo = lm.reclavar_contenido(contenido, mapa)

        self.assertEqual(nuevo, {id_10: {"tipo": "puerta"}, id_01: {"tipo": "cajon"}})
        self.assertEqual(huerfanos, [])

    def test_contenido_reclavado_sigue_a_su_celda_tras_reordenar(self):
        layout = _matriz_2x2()
        celda = layout.get_cell(1, 0)
        contenido = {"1,0": {"tipo": "puerta"}}
        mapa, _ = lm.migrar_vano_ids_legados(layout, contenido)
        nuevo = lm.reclavar_contenido(contenido, mapa)

        layout.columns.reverse()

        clave, = nuevo.keys()
        self.assertIs(lm.buscar_celda_por_id(layout, clave), celda)
        self.assertNotEqual(layout.get_cell(1, 0), celda)

    def test_clave_huerfana_se_marca_y_no_se_reasigna(self):
        layout = _matriz_2x2()
        contenido = {"5,0": {"tipo": "cajon"}, "1,0": {"tipo": "puerta"}}

        mapa, huerfanos = lm.migrar_vano_ids_legados(layout, contenido)
        nuevo = lm.reclavar_contenido(contenido, mapa)

        self.assertEqual(huerfanos, ["5,0"])
        self.assertEqual(nuevo["huerfano:5,0"], {"tipo": "cajon"})
        self.assertNotIn("5,0", nuevo)
        self.assertIn(layout.get_cell(1, 0).id, nuevo)

    def test_huerfano_no_se_liga_a_la_celda_que_ocupe_luego_su_posicion(self):
        layout = Layout()  # una columna: la posición (1,0) no existe todavía
        contenido = {"1,0": {"tipo": "puerta"}}
        mapa, huerfanos = lm.migrar_vano_ids_legados(layout, contenido)
        marcado = lm.reclavar_contenido(contenido, mapa)
        self.assertEqual(huerfanos, ["1,0"])
        self.assertEqual(list(marcado), ["huerfano:1,0"])

        layout.add_column()  # aparece una celda en la posición (1,0)
        nueva = layout.get_cell(1, 0)
        recargado = Layout.loads(layout.dumps())
        mapa2, huerfanos2 = lm.migrar_vano_ids_legados(recargado, marcado)
        nuevo = lm.reclavar_contenido(marcado, mapa2)

        self.assertEqual(huerfanos2, [])
        self.assertEqual(list(nuevo), ["huerfano:1,0"])
        self.assertNotIn(nueva.id, nuevo)
        self.assertIsNone(lm.celda_de_contenido(recargado, "huerfano:1,0"))

    def test_clave_por_etiqueta_se_migra_a_la_celda_de_esa_etiqueta(self):
        layout = _matriz_2x2()
        esperado = layout.find_label("(x2, y1)").id

        mapa, huerfanos = lm.migrar_vano_ids_legados(layout, {"(x2, y1)": "a", "(x9, y1)": "b"})
        nuevo = lm.reclavar_contenido({"(x2, y1)": {"tipo": "puerta"},
                                       "(x9, y1)": {"tipo": "cajon"}}, mapa)

        self.assertEqual(mapa, {"(x2, y1)": esperado})
        self.assertEqual(huerfanos, ["(x9, y1)"])
        self.assertEqual(nuevo, {esperado: {"tipo": "puerta"},
                                 "huerfano:(x9, y1)": {"tipo": "cajon"}})

    def test_reclavar_vano_id_nunca_devuelve_una_posicion_sin_marcar(self):
        layout = _matriz_2x2()
        mapa, _ = lm.migrar_vano_ids_legados(layout, {"(1,0)": None})

        self.assertEqual(lm.reclavar_vano_id(mapa, "(1,0)"), layout.get_cell(1, 0).id)
        self.assertEqual(lm.reclavar_vano_id(mapa, "(9,9)"), "huerfano:(9,9)")
        self.assertEqual(lm.reclavar_vano_id(mapa, "huerfano:(9,9)"), "huerfano:(9,9)")
        self.assertEqual(lm.reclavar_vano_id(mapa, ""), "")

    def test_reclavar_ya_migrado_es_idempotente(self):
        layout = _matriz_2x2()
        contenido = {"1,0": {"tipo": "puerta"}}
        mapa, _ = lm.migrar_vano_ids_legados(layout, contenido)
        una_vez = lm.reclavar_contenido(contenido, mapa)

        mapa2, huerfanos2 = lm.migrar_vano_ids_legados(layout, una_vez)
        dos_veces = lm.reclavar_contenido(una_vez, mapa2)

        self.assertEqual(dos_veces, una_vez)
        self.assertEqual(huerfanos2, [])



if __name__ == "__main__":
    unittest.main()
