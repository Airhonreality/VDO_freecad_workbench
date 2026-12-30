"""Pruebas de tools/construir_er01.py: el script construye ER-01 por el mismo camino que la GUI.

Dos grupos:
  - AST (puro, sin FreeCAD): el código no escribe coordenadas de inserto a mano, usa el adaptador
    único de cad/insertos_celda para puertas, cajones y fachadas dentro de COCO, y declara sus
    piezas fuera de COCO y sus diferencias intencionadas en tablas literales.
  - FreeCAD (@requiere_freecad): la función solapes() del script cuenta también los pares
    COCO-hijo (una puerta que cruza el lateral del COCO da 1 par).

Los tests de FreeCAD importan el script como módulo. El script solo ejecuta su construcción
cuando se lanza como __main__, así que importarlo es seguro.
"""

from __future__ import annotations

import ast
import importlib.util
import os
import unittest

from tests.soporte.requisitos import requiere_freecad

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_SCRIPT = os.path.join(RAIZ, "tools", "construir_er01.py")

# Funciones del script donde se permite colocar() y crear insertos de pieza fuera de COCO.
FUNCIONES_COLOCACION = {"coco", "pieza_fuera"}
# Clases de inserto que solo pueden crearse fuera del adaptador en la tabla de piezas fuera.
CLASES_INSERTO = {"puerta", "cajon_oculta", "panel_fachada"}
# Funciones del adaptador único (cad/insertos_celda) que el script debe usar dentro de COCO.
ADAPTADOR = {"construir_puerta_en_celda", "construir_cajones_en_celda",
             "construir_fachada_panel_en_celda"}


def _arbol():
    with open(RUTA_SCRIPT, encoding="utf-8") as fichero:
        return ast.parse(fichero.read(), RUTA_SCRIPT)


def _llamadas_con_funcion(arbol):
    """(nombre_de_la_funcion_envolvente, nodo_Call) de cada llamada del script."""
    salida = []

    class Visitante(ast.NodeVisitor):
        def __init__(self):
            self.pila = []

        def visit_FunctionDef(self, nodo):
            self.pila.append(nodo.name)
            self.generic_visit(nodo)
            self.pila.pop()

        def visit_Call(self, nodo):
            salida.append((self.pila[-1] if self.pila else "<modulo>", nodo))
            self.generic_visit(nodo)

    Visitante().visit(arbol)
    return salida


def _nombre_llamada(nodo):
    if isinstance(nodo.func, ast.Name):
        return nodo.func.id
    if isinstance(nodo.func, ast.Attribute):
        return nodo.func.attr
    return ""


def _asignacion_literal(nombre):
    """Valor literal (ast.literal_eval) de la asignación de nivel de módulo `nombre`, o None."""
    for nodo in _arbol().body:
        if isinstance(nodo, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == nombre for t in nodo.targets):
            return ast.literal_eval(nodo.value)
    return None


class ScriptSinCoordenadasDeInsertoTests(unittest.TestCase):
    """El script no fija a mano la posición de puertas, cajones ni fachadas de COCO."""

    def test_colocar_solo_para_cocos_y_piezas_fuera(self):
        infractores = [
            (funcion, nodo.lineno)
            for funcion, nodo in _llamadas_con_funcion(_arbol())
            if _nombre_llamada(nodo) == "colocar" and funcion not in FUNCIONES_COLOCACION
        ]
        self.assertEqual(infractores, [],
                         "colocar() solo puede usarse para COCO y piezas fuera de COCO; "
                         "los insertos de COCO van por el adaptador")

    def test_insertos_de_coco_van_por_el_adaptador(self):
        arbol = _arbol()
        importados = set()
        for nodo in ast.walk(arbol):  # los imports van dentro del try de cabecera
            if isinstance(nodo, ast.ImportFrom) and nodo.module == "freecad.vdo.cad.insertos_celda":
                importados |= {alias.name for alias in nodo.names}
        usados = {_nombre_llamada(n) for _, n in _llamadas_con_funcion(arbol)}
        self.assertTrue(ADAPTADOR <= importados,
                        f"faltan importaciones del adaptador: {sorted(ADAPTADOR - importados)}")
        self.assertTrue(ADAPTADOR <= usados,
                        f"el script no llama al adaptador: {sorted(ADAPTADOR - usados)}")

    def test_insertos_se_crean_solo_fuera_de_coco_o_en_el_adaptador(self):
        infractores = []
        for funcion, nodo in _llamadas_con_funcion(_arbol()):
            if _nombre_llamada(nodo) != "crear_modulo_interactivo" or not nodo.args:
                continue
            clase = nodo.args[0]
            if (isinstance(clase, ast.Constant) and clase.value in CLASES_INSERTO
                    and funcion != "pieza_fuera"):
                infractores.append((funcion, clase.value, nodo.lineno))
        self.assertEqual(infractores, [],
                         "puertas, cajones y fachadas dentro de COCO no se crean a mano")

    def test_sin_placement_escrito_a_mano(self):
        for nodo in ast.walk(_arbol()):
            if isinstance(nodo, ast.Attribute) and nodo.attr in ("Placement", "LocalPlacement"):
                self.fail(f"línea {nodo.lineno}: el script no escribe Placement a mano")
            if isinstance(nodo, ast.Call) and _nombre_llamada(nodo) == "asignar_placement_local":
                self.fail(f"línea {nodo.lineno}: asignar_placement_local no se usa en el script")


class TablasDeDeclaracionTests(unittest.TestCase):
    """Las piezas fuera de COCO y las diferencias con r37 están declaradas en tablas."""

    def test_piezas_fuera_de_coco_declaran_motivo(self):
        tabla = _asignacion_literal("PIEZAS_FUERA")
        self.assertIsNotNone(tabla, "falta la tabla PIEZAS_FUERA al inicio del script")
        sin_motivo = [p.get("nombre") for p in tabla if not str(p.get("motivo", "")).strip()]
        self.assertEqual(sin_motivo, [], "cada pieza fuera de COCO declara su motivo")

    def test_intencionadas_declaran_motivo(self):
        tabla = _asignacion_literal("INTENCIONADAS")
        self.assertIsNotNone(tabla, "falta la tabla INTENCIONADAS")
        sin_motivo = [k for k, v in tabla.items() if not str(v).strip()]
        self.assertEqual(sin_motivo, [], "cada diferencia intencionada declara su motivo")

    def test_basculantes_con_ancho_1035(self):
        tabla = _asignacion_literal("PIEZAS_FUERA")
        self.assertIsNotNone(tabla, "falta la tabla PIEZAS_FUERA al inicio del script")
        anchos = {p["nombre"]: p["cfg"].get("ancho") for p in tabla
                  if p.get("nombre") in ("Puerta_004", "Puerta_005")}
        self.assertEqual(anchos, {"Puerta_004": 1035.0, "Puerta_005": 1035.0},
                         "basculantes a 1035: Puerta_005 solapaba 1 mm COCO_4C_007 con 1036")

    def test_parametros_de_cajon_explicitos(self):
        cfg = _asignacion_literal("CAJON_CFG")
        self.assertEqual(cfg, {"prof_libre": 560.0, "alto_frente": 225.0, "alto_caja": 120.0},
                         "ProfLibre, AltoFrente y AltoCaja de los cajones van explícitos (r37)")


@requiere_freecad
class SolapesIncluyenCocoHijoTests(unittest.TestCase):
    """solapes() del script compara todos los pares, también COCO-hijo."""

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("construir_er01_test", RUTA_SCRIPT)
        cls.script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.script)

    def setUp(self):
        import FreeCAD as App
        self.App = App
        self.doc = App.newDocument("TEST_ER01_SOLAPES")

    def tearDown(self):
        self.App.closeDocument(self.doc.Name)

    def _coco_con_puerta(self, nominal_x):
        from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
        from freecad.vdo.cad.insertos_celda import construir_puerta_en_celda
        from freecad.vdo.creacion import crear_modulo_interactivo

        coco = crear_modulo_interactivo("coco_4c", {
            "nombre": "COCO_Prueba", "ancho": 1070.0, "alto": 780.0,
            "fondo_modulo": 580.0, "espesor": 18, "divisiones": "",
        })
        plan = preparar_colocacion(coco)
        aplicar_colocacion(coco, self.App.Vector(0.0, 0.0, 100.0), plan)
        self.doc.recompute()
        puerta = construir_puerta_en_celda(
            coco, {"nombre": "Puerta_Prueba", "tipo_montaje": "Embebida", "espesor": 18},
            nominal_x, 0.0, 535.0, 744.0)
        self.doc.recompute()
        return coco, puerta

    def test_puerta_que_cruza_el_lateral_da_un_par(self):
        # Nominal -28 sobre la cavidad (origen X 18): la hoja queda en X -10..525, cruza el lateral.
        coco, puerta = self._coco_con_puerta(-28.0)
        pares = self.script.solapes(self.doc)
        self.assertEqual(len(pares), 1, f"pares hallados: {pares}")
        self.assertEqual({pares[0][0], pares[0][1]}, {coco.Name, puerta.Name})
        self.assertGreater(pares[0][2], 1.0)

    def test_puerta_dentro_del_vano_no_da_pares(self):
        self._coco_con_puerta(0.0)
        self.assertEqual(self.script.solapes(self.doc), [])


if __name__ == "__main__":
    unittest.main()
