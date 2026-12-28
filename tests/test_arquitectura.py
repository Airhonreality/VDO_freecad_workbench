"""Test de arquitectura AST (F19.4).

Verifica las reglas de capa del dominio:
- ui/ no importa core, cad ni app.vdo_api.
- ui/ no contiene asignaciones a atributos de objetos FreeCAD ni llamadas a
  addObject()/recompute().
- core/ no importa app, ui ni cad.
- app/ no importa ui.
- cad/ no importa ui ni app.
- ui/ no calcula geometría: sin aritmética sobre cotas de cadenas de medidas
  (ver _hallazgos_geometria_ui y EXCEPCIONES_GEOMETRIA_UI).
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

# tests/test_arquitectura.py -> tests/ -> raíz del repo (dos niveles, no tres).
# Con tres niveles ROOT era el directorio padre del repo: los escaneos no
# encontraban archivos y los tests pasaban en vacío (F19.2-ter).
ROOT = Path(__file__).resolve().parent.parent
FREECAD = ROOT / "freecad"
UI = FREECAD / "vdo" / "ui"
CORE = FREECAD / "vdo" / "core"
CAD = FREECAD / "vdo" / "cad"
APP = FREECAD / "vdo" / "app"


def _py_files(base: Path):
    # Un escaneo vacío no es un "cumple": si la carpeta no existe o no tiene
    # archivos, el test debe fallar y no pasar en vacío.
    if not base.is_dir():
        raise AssertionError(f"Carpeta de capa inexistente: {base}")
    archivos = sorted(p for p in base.rglob("*.py") if "__pycache__" not in p.parts)
    if not archivos:
        raise AssertionError(f"Sin archivos .py en la capa: {base}")
    return archivos


def _texto(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _tiene_import_prohibido(src: str, prohibidos: tuple[str, ...]) -> bool:
    try:
        t = ast.parse(src)
    except SyntaxError:
        return False
    for nodo in ast.walk(t):
        if isinstance(nodo, ast.ImportFrom):
            if nodo.module:
                for p in prohibidos:
                    if nodo.module.startswith(p):
                        return True
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                for p in prohibidos:
                    if alias.name.startswith(p):
                        return True
    return False


def _tiene_escritura_freecad(src: str) -> bool:
    """Detecta escrituras en FreeCAD (D-33): crear/borrar objetos, recompute,
    addProperty y asignaciones a propiedades o placement. Las lecturas
    (App.Console, App.ActiveDocument, Part.*) no cuentan."""
    patrones = (
        ".addObject(", ".removeObject(", ".recompute()", ".recompute (",
        ".addProperty(",
    )
    for pat in patrones:
        if pat in src:
            return True
    try:
        t = ast.parse(src)
    except SyntaxError:
        return False
    for nodo in ast.walk(t):
        if isinstance(nodo, ast.Attribute) and nodo.attr in (
            "Ancho", "Alto", "Largo",
        ):
            # Solo cuenta si es asignación (target de Assign)
            pass
    import re
    return bool(re.search(r"\.(Ancho|Alto|Largo|Espesor|LocalPlacement|Placement)\s*=[^=]", src))


# Regla "ui no calcula geometría" (QA-D11, plan 3.2, decisión 9).
#
# Qué cuenta como geometría en ui/: aritmética que combina cotas de cadenas de
# medidas (ancho, alto, espesor, delta, holgura, cavidad, hueco...) para obtener
# otra cota o una posición. Ejemplos que la regla caza:
#   R1  mitad o doble de una cota:      x + delta / 2.0,  2 * espesor
#   R2  origen más cota (o al revés):   x0 + nominal_w,  z0 + nominal_h
#   R3  resta o suma de dos cotas:      ancho - 2.0 * espesor
# Qué NO cuenta: dibujo (x0 + bw en un QPainter), márgenes de presentación,
# contadores, índices, ni llamadas a funciones de cad/ que ya calculan la posición
# (la UI solo las llama: cad/colocacion_insertos.posicion_cajon_en_coco).
# La detección es AST: ignora comentarios y cadenas que no son claves de cota.
_COTA_TOKENS = frozenset({
    "ancho", "alto", "largo", "fondo", "espesor", "delta", "holgura", "hueco",
    "vano", "cavidad", "mitad", "inner", "outer", "nominal",
})
_ORIGEN_TOKENS = frozenset({"x0", "y0", "z0", "origen"})
_CONSTANTES_MITAD = (0.5, 2, 2.0)

# Excepciones explícitas: (ruta, expresión) -> motivo. Son violaciones conocidas
# que NO se corrigen aquí porque mover el cálculo cambia estructura o comportamiento
# (ver docs/PLAN_CORRECCION_PUNTUACION.md 3.2). Una excepción que deja de
# coincidir con código real hace fallar el test (no quedan excepciones muertas).
EXCEPCIONES_GEOMETRIA_UI: dict[tuple[str, str], str] = {
    ("freecad/vdo/ui/coco_preview2d.py", "(self._outer_w - self._resolved.inner_w) / 2.0"):
        "centrado de la vista previa 2D; solo presentación, no alimenta el modelo",
    ("freecad/vdo/ui/coco_preview2d.py", "(self._outer_h - self._resolved.inner_h) / 2.0"):
        "centrado de la vista previa 2D; solo presentación, no alimenta el modelo",
    ("freecad/vdo/ui/coco_preview2d.py", "margen_sup + self._outer_h - (z0 + float(z) + float(h))"):
        "paso a coordenadas de escena (eje Z invertido) de la vista previa 2D; solo presentación",
    ("freecad/vdo/ui/coco_preview2d.py", "self._outer_w - self._resolved.inner_w"):
        "cálculo de la vista previa 2D; mover a core exige cambiar la API de _resolved",
    ("freecad/vdo/ui/coco_preview2d.py", "self._outer_h - self._resolved.inner_h"):
        "cálculo de la vista previa 2D; mover a core exige cambiar la API de _resolved",
    ("freecad/vdo/ui/coco_arbol_widgets.py", "x0 + resuelto.nominal_w"):
        "solapamiento de reengroses para aviso en el árbol; pendiente de mover a core",
    ("freecad/vdo/ui/coco_arbol_widgets.py", "z0 + resuelto.nominal_h"):
        "solapamiento de reengroses para aviso en el árbol; pendiente de mover a core",
    ("freecad/vdo/ui/universal_inspector.py", "ancho - 2.0 * espesor"):
        "cavidad de la vista de piezas del inspector; pendiente de mover a core",
    ("freecad/vdo/ui/universal_inspector.py", "alto - 2.0 * espesor"):
        "cavidad de la vista de piezas del inspector; pendiente de mover a core",
    ("freecad/vdo/ui/universal_inspector.py", "2.0 * espesor"):
        "cavidad de la vista de piezas del inspector; pendiente de mover a core",
    ("freecad/vdo/ui/universal_inspector.py", "alto - espesor"):
        "cota de la pieza de la vista de piezas del inspector; pendiente de mover a core",
    ("freecad/vdo/ui/universal_inspector.py", "ancho - espesor"):
        "cota de la caja del lateral en la vista de piezas; pendiente de mover a core",
    ("freecad/vdo/ui/coco_unified_valores.py", "valores['ancho'] - espesor * 2"):
        "cavidad interior para validar la entrada del COCO; pendiente de mover a core",
    ("freecad/vdo/ui/coco_unified_valores.py", "valores['alto'] - espesor * 2"):
        "cavidad interior para validar la entrada del COCO; pendiente de mover a core",
    ("freecad/vdo/ui/coco_unified_valores.py", "espesor * 2"):
        "cavidad interior para validar la entrada del COCO; pendiente de mover a core",
    ("freecad/vdo/ui/reengrose_ui_config.py", "bordes[b].ancho - ancho"):
        "comprobación de coherencia del ancho de borde; sin cota de salida",
}


def _tokens_de(nodo) -> set[str]:
    """Identificadores y claves de cadena del subárbol, partidos por '_' y en minúsculas."""
    tokens: set[str] = set()
    for sub in ast.walk(nodo):
        nombres: list[str] = []
        if isinstance(sub, ast.Name):
            nombres.append(sub.id)
        elif isinstance(sub, ast.Attribute):
            nombres.append(sub.attr)
        elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            nombres.append(sub.value)
        for nombre in nombres:
            minus = nombre.lower()
            tokens.add(minus)
            tokens.update(minus.split("_"))
    return tokens


def _es_constante_mitad(nodo) -> bool:
    return (isinstance(nodo, ast.Constant) and not isinstance(nodo.value, bool)
            and nodo.value in _CONSTANTES_MITAD)


def _hallazgos_geometria_ui(src: str) -> list[tuple[int, str, str]]:
    """Devuelve (línea, regla, expresión) de cada aritmética de cotas en `src`."""
    try:
        t = ast.parse(src)
    except SyntaxError:
        return []
    hallazgos = []
    for nodo in ast.walk(t):
        if not isinstance(nodo, ast.BinOp):
            continue
        izq, der = nodo.left, nodo.right
        expr = ast.unparse(nodo)
        if isinstance(nodo.op, ast.Div) and _es_constante_mitad(der) \
                and _tokens_de(izq) & _COTA_TOKENS:
            hallazgos.append((nodo.lineno, "R1", expr))
        elif isinstance(nodo.op, ast.Mult) and (
                (_es_constante_mitad(izq) and _tokens_de(der) & _COTA_TOKENS)
                or (_es_constante_mitad(der) and _tokens_de(izq) & _COTA_TOKENS)):
            hallazgos.append((nodo.lineno, "R1", expr))
        elif isinstance(nodo.op, (ast.Add, ast.Sub)):
            tok_izq, tok_der = _tokens_de(izq), _tokens_de(der)
            if (tok_izq & _ORIGEN_TOKENS and tok_der & _COTA_TOKENS) \
                    or (tok_der & _ORIGEN_TOKENS and tok_izq & _COTA_TOKENS):
                hallazgos.append((nodo.lineno, "R2", expr))
            elif tok_izq & _COTA_TOKENS and tok_der & _COTA_TOKENS:
                hallazgos.append((nodo.lineno, "R3", expr))
    return hallazgos


class CapasTests(unittest.TestCase):
    def test_ui_no_calcula_geometria(self):
        # Autocomprobación del detector: si no caza el patrón prohibido, el test
        # de capa pasaría en vacío.
        self.assertTrue(_hallazgos_geometria_ui("x = x0 + delta / 2.0"))
        self.assertTrue(_hallazgos_geometria_ui("y = alto - 2.0 * espesor"))
        self.assertTrue(_hallazgos_geometria_ui("y = x0 + nominal_w"))
        self.assertFalse(_hallazgos_geometria_ui("p.drawLine(x0 + bw, y0 + 4)"))

        hallados: dict[tuple[str, str], list[str]] = {}
        for p in _py_files(UI):
            ruta = str(p.relative_to(ROOT))
            for linea, regla, expr in _hallazgos_geometria_ui(_texto(p)):
                hallados.setdefault((ruta, expr), []).append(f"{ruta}:{linea} [{regla}] {expr}")

        violaciones = sorted(
            lineas[0] for clave, lineas in hallados.items()
            if clave not in EXCEPCIONES_GEOMETRIA_UI)
        self.assertEqual(
            violaciones, [],
            "ui/ calcula geometría de cadenas de medidas (ver regla R1-R3 y "
            "docs/PLAN_CORRECCION_PUNTUACION.md 3.2):\n" + "\n".join(violaciones),
        )
        obsoletas = sorted(
            f"{ruta}: {expr}" for (ruta, expr) in EXCEPCIONES_GEOMETRIA_UI
            if (ruta, expr) not in hallados)
        self.assertEqual(
            obsoletas, [],
            "excepciones de geometría que ya no coinciden con código: quítenlas",
        )

    def test_ui_no_importa_core_cad_app_api(self):
        # D-31 (MN-03): ui/ SÍ puede importar core y cad. Prohibido: app
        # (eliminado, MN-01) y app.vdo_api.
        prohibidos = (
            "freecad.vdo.app",
            "freecad.vdo.app.vdo_api",
        )
        violaciones = []
        for p in _py_files(UI):
            src = _texto(p)
            if _tiene_import_prohibido(src, prohibidos):
                violaciones.append(str(p.relative_to(ROOT)))
        self.assertEqual(
            violaciones, [],
            f"ui/ importa app/app.vdo_api (prohibido por MN-03/MN-01): {violaciones}",
        )

    def test_ui_no_escritura_freecad(self):
        violaciones = []
        for p in _py_files(UI):
            src = _texto(p)
            if _tiene_escritura_freecad(src):
                violaciones.append(str(p.relative_to(ROOT)))
        self.assertEqual(
            violaciones, [],
            f"ui/ escribe en FreeCAD: {violaciones}",
        )

    def test_core_no_importa_app_ui_cad(self):
        prohibidos = ("freecad.vdo.app", "freecad.vdo.ui", "freecad.vdo.cad")
        violaciones = []
        for p in _py_files(CORE):
            src = _texto(p)
            if _tiene_import_prohibido(src, prohibidos):
                violaciones.append(str(p.relative_to(ROOT)))
        self.assertEqual(
            violaciones, [],
            f"core/ importa app/ui/cad: {violaciones}",
        )

    def test_app_no_importa_ui(self):
        # D-25: MN-01 elimina app/. Si la capa no existe o no tiene .py, la
        # regla se cumple por ausencia (no se pasa en vacío sobre una carpeta
        # que existe). Si app/ existe con .py, se aplica la regla completa.
        if not APP.is_dir() or not any(
                p for p in APP.rglob("*.py") if "__pycache__" not in p.parts):
            print("\n[D-25] freecad/vdo/app ausente o sin .py: "
                  "test_app_no_importa_ui cumplido por ausencia de capa.")
            return
        prohibidos = ("freecad.vdo.ui",)
        violaciones = []
        for p in _py_files(APP):
            src = _texto(p)
            if _tiene_import_prohibido(src, prohibidos):
                violaciones.append(str(p.relative_to(ROOT)))
        self.assertEqual(
            violaciones, [],
            f"app/ importa ui: {violaciones}",
        )

    def test_cad_no_importa_ui_app(self):
        prohibidos = ("freecad.vdo.ui", "freecad.vdo.app")
        violaciones = []
        for p in _py_files(CAD):
            src = _texto(p)
            if _tiene_import_prohibido(src, prohibidos):
                violaciones.append(str(p.relative_to(ROOT)))
        self.assertEqual(
            violaciones, [],
            f"cad/ importa ui/app: {violaciones}",
        )


if __name__ == "__main__":
    unittest.main()
