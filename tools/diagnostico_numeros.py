#!/usr/bin/env python3
"""Coincidencias de valor con los defaults de core/defaults.py, por archivo. Solo lectura.

Métrica única: por archivo de freecad/vdo/ (sin tests ni tools), cuántos literales numéricos
tienen un valor igual al segundo argumento de algún get_param de core/defaults.py. No cuentan:
  - los literales de core/defaults.py y datos/valores.py;
  - los literales asignados directamente a una constante con nombre en MAYÚSCULAS (ALTO = 720).
El signo no cuenta: -18 coincide con 18.

Es un indicador de repetición, no un veredicto: un literal que coincide puede ser legítimo.

Uso:
  python3 tools/diagnostico_numeros.py
  python3 tools/diagnostico_numeros.py --csv RUTA
"""
from __future__ import annotations

import argparse
import ast
import collections
import csv
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODIGO = os.path.join(RAIZ, "freecad", "vdo")
DEFAULTS = os.path.join(CODIGO, "core", "defaults.py")
VALORES = os.path.join(CODIGO, "datos", "valores.py")
EXCLUIR_DIRS = {"tests", "tools", "__pycache__"}
ARCHIVOS_EXCLUIDOS = {os.path.abspath(DEFAULTS), os.path.abspath(VALORES)}


def _nombre_llamada(llamada: ast.Call) -> str:
    f = llamada.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def _es_numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def cargar_defaults() -> set:
    """Segundo argumento numérico de cada get_param de core/defaults.py."""
    with open(DEFAULTS, encoding="utf-8") as f:
        arbol = ast.parse(f.read(), filename=DEFAULTS)
    valores = set()
    for nodo in ast.walk(arbol):
        if (isinstance(nodo, ast.Call) and _nombre_llamada(nodo) == "get_param"
                and len(nodo.args) >= 2 and isinstance(nodo.args[1], ast.Constant)
                and _es_numero(nodo.args[1].value)):
            valores.add(nodo.args[1].value)
    return valores


def _asignada_a_constante(padre) -> bool:
    """True si el padre es una asignación cuyos destinos son todos nombres en MAYÚSCULAS."""
    if isinstance(padre, ast.Assign):
        return all(isinstance(t, ast.Name) and t.id.isupper() for t in padre.targets)
    if isinstance(padre, ast.AnnAssign):
        return isinstance(padre.target, ast.Name) and padre.target.id.isupper()
    return False


def escanear(defaults: set):
    """Devuelve filas (archivo, cuenta, {valor: veces}) con cuenta > 0."""
    filas = []
    for base_dir, dirs, ficheros in os.walk(CODIGO):
        dirs[:] = [d for d in dirs if d not in EXCLUIR_DIRS]
        for fichero in sorted(ficheros):
            if not fichero.endswith(".py"):
                continue
            ruta = os.path.join(base_dir, fichero)
            if os.path.abspath(ruta) in ARCHIVOS_EXCLUIDOS:
                continue
            rel = os.path.relpath(ruta, RAIZ).replace("\\", "/")
            try:
                with open(ruta, encoding="utf-8") as f:
                    arbol = ast.parse(f.read(), filename=rel)
            except (SyntaxError, UnicodeDecodeError) as exc:
                print(f"[aviso] no se puede analizar {rel}: {exc}", file=sys.stderr)
                continue
            padres = {hijo: nodo for nodo in ast.walk(arbol) for hijo in ast.iter_child_nodes(nodo)}
            por_valor = collections.Counter()
            for nodo in ast.walk(arbol):
                if not (isinstance(nodo, ast.Constant) and _es_numero(nodo.value)):
                    continue
                # Enteros pequeños (0, 1, 2) son índices, cuentas o cantos: coinciden con defaults
                # por azar y dominan la cifra. Una medida de mueble no baja de 3 mm.
                if abs(nodo.value) < 3 or nodo.value not in defaults:
                    continue
                padre = padres.get(nodo)
                dueno = padre if isinstance(padre, ast.UnaryOp) and isinstance(padre.op, ast.USub) else nodo
                if _asignada_a_constante(padres.get(dueno)):
                    continue
                por_valor[nodo.value] += 1
            if por_valor:
                filas.append((rel, sum(por_valor.values()), dict(por_valor)))
    filas.sort(key=lambda f: (-f[1], f[0]))
    return filas


def _etiqueta(v) -> str:
    """Muestra 8.0 como 8 y 11.5 como 11.5."""
    return str(int(v)) if float(v).is_integer() else str(v)


def _texto_valores(por_valor: dict) -> str:
    return ", ".join(f"{_etiqueta(v)} ({n})" for v, n in sorted(por_valor.items()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", help="escribe la tabla a este CSV (archivo, cuenta, valores)")
    args = ap.parse_args()

    defaults = cargar_defaults()
    filas = escanear(defaults)
    total = sum(n for _, n, _ in filas)

    print("Defaults de referencia (get_param en core/defaults.py): "
          + ", ".join(_etiqueta(v) for v in sorted(defaults)))
    print()
    anchura = max((len(a) for a, _, _ in filas), default=len("Archivo"))
    print(f"{'Archivo':<{anchura}}  {'Cuenta':>6}  Valores (veces)")
    for archivo, n, por_valor in filas:
        print(f"{archivo:<{anchura}}  {n:>6}  {_texto_valores(por_valor)}")
    print(f"\nTotal: {total}")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            escritor = csv.writer(fh)
            escritor.writerow(["archivo", "cuenta", "valores"])
            for archivo, n, por_valor in filas:
                escritor.writerow([archivo, n, _texto_valores(por_valor)])
        print(f"CSV escrito: {args.csv} ({len(filas)} archivos)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
