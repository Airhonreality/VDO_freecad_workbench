#!/usr/bin/env python3
"""vdo_verify.py - Arnés de verificación de carga del workbench VDO (línea minimalismo).

Comprueba en niveles crecientes que el workbench REALMENTE carga y hace su trabajo,
no solo que los archivos existen. Cada comprobación termina en OK, FALLO, AVISO o
NO APLICA (con el motivo). Si hay algún FALLO, el código de salida es 1.

  N1 ESTATICO   estructura, invariantes de Init/InitGui, reglas de capas (MN-03),
                contratos entre datos/, commands.py e ui/interfaz.py. Sin FreeCAD.
  N2 CONSOLA    freecadcmd: Init.py carga el repo verificado y todo módulo importa.
  N3 GUI        FreeCAD con interfaz offscreen: workbench activo, comandos e icono.
  N4 E2E        GUI: un comando de barra cancelado no deja restos; cada módulo de
                datos/modulos.json produce geometría; guardar y reabrir.
  N5 INSERTOS   GUI: cajones dentro del COCO: volumen, pose, lista de corte y retirada.

Uso (desde la raíz del repo):
    python3 tools/vdo_verify.py                  # N1 + N2
    python3 tools/vdo_verify.py --solo-estatico  # solo N1, sin FreeCAD
    python3 tools/vdo_verify.py --gui            # N1 + N2 + N3
    python3 tools/vdo_verify.py --e2e            # N1 a N5

Opciones:
    --home DIR        HOME aislado para FreeCAD. Por defecto temporal (se borra al
                      terminar). Nunca el HOME real: se rechaza.
    --artefactos DIR  informe.json, capturas y demo guardada. Por defecto .verif/.
    --ventana         abre la ventana de FreeCAD. Por defecto es offscreen.

Documentación de uso y de límites: docs/VERIFICACION.md.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PAQUETE = RAIZ / "freecad" / "vdo"
DATOS = PAQUETE / "datos"
ICONOS = RAIZ / "Resources" / "icons"
CAPAS = ("core", "cad", "ui", "datos")
NS = "{https://wiki.freecad.org/Package_Metadata}"
TOL = 1.0  # mm: tolerancia para considerar un cajón dentro del mueble
TIMEOUT_CONSOLA = 240
TIMEOUT_GUI = 300
DEMO = "VDO_demo_mueble.FCStd"

# MN-03 (docs/PLAN_MINIMALISMO_VDO.md §2): prefijos que cada capa no puede importar.
PROHIBIDOS_POR_CAPA = {
    "core": ("freecad.vdo.cad", "freecad.vdo.ui", "freecad.vdo.commands",
             "freecad.vdo.creacion"),
    "cad": ("freecad.vdo.ui", "freecad.vdo.commands", "freecad.vdo.creacion"),
    "ui": ("freecad.vdo.commands", "freecad.vdo.creacion"),
}
# P4: core no conoce FreeCAD ni Qt a nivel de módulo (la importación perezosa sí vale).
HOSTS = {"FreeCAD", "FreeCADGui", "Part", "Arch", "Draft", "PySide", "PySide2", "PySide6",
         "PyQt5", "PyQt6"}
# Módulos con addon opcional (README, "Requisitos"): sin el addon su fallo es NO APLICA.
OPCIONALES = {"freecad.vdo.ui.nesting_workflow": "Nesting Workbench"}
# Excepciones de la carpintería que no existen en minimalismo, con su motivo.
NO_APLICA = [
    ("N1", "VDO/shared/ presente (capa compartida)",
     "minimalismo no tiene capa shared: MN-02 fija core, cad, ui y datos"),
    ("N1", "VDO/vdo_manifest.json presente",
     "el manifiesto es datos/manifest.json; se valida como JSON en datos/"),
    ("N1", "despliegue Macro/ -> Mod/ (--deploy)",
     "el repo es el propio módulo; la instalación de prueba es un enlace en un HOME aislado"),
    ("N4", "muro BIM de Arch en el E2E",
     "no es un módulo VDO de minimalismo; el E2E usa COCO, paneles y todos los módulos"),
    ("N5", "carcasa del COCO como hijos reales (T4/T6 de carpintería)",
     "en minimalismo la carcasa es geometría del propio COCO; Hijos guarda solo insertos"),
]


# ---------------------------------------------------------------------------
# Registro de resultados
# ---------------------------------------------------------------------------

class Informe:
    """Registro de comprobaciones. Cada una termina en OK, FALLO, AVISO o NO APLICA."""

    ESTADOS = ("OK", "FALLO", "AVISO", "NO APLICA")

    def __init__(self) -> None:
        self.filas: list[dict[str, str]] = []

    def anotar(self, estado: str, nivel: str, nombre: str, detalle: str = "") -> None:
        self.filas.append({"nivel": nivel, "estado": estado, "nombre": nombre,
                           "detalle": detalle})
        linea = f"  {estado:<9} {nombre}"
        if detalle:
            linea += f"\n            {detalle}"
        print(linea)

    def cuenta(self) -> dict[str, int]:
        return {e: sum(1 for f in self.filas if f["estado"] == e) for e in self.ESTADOS}

    def fallos(self) -> list[dict[str, str]]:
        return [f for f in self.filas if f["estado"] == "FALLO"]


INFORME = Informe()


def ok(nivel: str, nombre: str, detalle: str = "") -> None:
    INFORME.anotar("OK", nivel, nombre, detalle)


def fallo(nivel: str, nombre: str, detalle: str = "") -> None:
    INFORME.anotar("FALLO", nivel, nombre, detalle)


def aviso(nivel: str, nombre: str, detalle: str = "") -> None:
    INFORME.anotar("AVISO", nivel, nombre, detalle)


def no_aplica(nivel: str, nombre: str, motivo: str) -> None:
    INFORME.anotar("NO APLICA", nivel, nombre, motivo)


def veredicto(nivel: str, nombre: str, problemas: list[str], bueno: str = "") -> bool:
    """OK si no hay problemas; FALLO con los primeros problemas si los hay."""
    if not problemas:
        ok(nivel, nombre, bueno)
        return True
    resto = f" (+{len(problemas) - 8} más)" if len(problemas) > 8 else ""
    fallo(nivel, nombre, "; ".join(problemas[:8]) + resto)
    return False


def titulo(texto: str) -> None:
    print(f"\n== {texto} ==")


def ultima_linea(texto: str) -> str:
    lineas = [ln.strip() for ln in texto.strip().splitlines() if ln.strip()]
    return lineas[-1][:300] if lineas else ""


# ---------------------------------------------------------------------------
# Utilidades de AST y de archivos
# ---------------------------------------------------------------------------

def leer_ast(ruta: Path) -> ast.Module:
    return ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))


def py_archivos(carpeta: Path) -> list[Path]:
    return sorted(p for p in carpeta.rglob("*.py") if "__pycache__" not in p.parts)


def definiciones_top(ruta: Path) -> set[str]:
    return {n.name for n in leer_ast(ruta).body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


def ruta_de_modulo(nombre: str) -> Path:
    """freecad.vdo.cad.coco -> <raíz>/freecad/vdo/cad/coco.py"""
    return RAIZ.joinpath(*nombre.split(".")).with_suffix(".py")


def imports_de(ruta: Path) -> list[tuple[str, int]]:
    """Módulos importados por un archivo, en absoluto, con su línea.

    Resuelve los imports relativos según la posición del archivo en el paquete.
    """
    paquete = list(ruta.relative_to(RAIZ).with_suffix("").parts[:-1])
    salida: list[tuple[str, int]] = []
    for nodo in ast.walk(leer_ast(ruta)):
        if isinstance(nodo, ast.Import):
            salida += [(a.name, nodo.lineno) for a in nodo.names]
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level == 0:
                base = nodo.module or ""
            else:
                raiz = paquete[: len(paquete) - (nodo.level - 1)]
                base = ".".join(raiz + ([nodo.module] if nodo.module else []))
            salida.append((base, nodo.lineno))
            salida += [(f"{base}.{a.name}", nodo.lineno)
                       for a in nodo.names if a.name != "*"]
    return salida


def _nombres_asignados(objetivo: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(objetivo)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}


def globales_del_modulo(arbol: ast.Module) -> set[str]:
    """Nombres que quedan ligados en el espacio global del módulo."""
    nombres: set[str] = set()
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.ClassDef)):
            nombres.add(nodo.name)
        elif isinstance(nodo, (ast.Import, ast.ImportFrom)):
            nombres |= {(a.asname or a.name).split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.Assign):
            for objetivo in nodo.targets:
                nombres |= _nombres_asignados(objetivo)
        elif isinstance(nodo, ast.AnnAssign):
            nombres |= _nombres_asignados(nodo.target)
    return nombres


def _nombres_locales(metodo: ast.FunctionDef) -> set[str]:
    locales = {a.arg for a in ast.walk(metodo.args) if isinstance(a, ast.arg)}
    for nodo in ast.walk(metodo):
        if isinstance(nodo, ast.Name) and isinstance(nodo.ctx, ast.Store):
            locales.add(nodo.id)
        elif isinstance(nodo, (ast.Import, ast.ImportFrom)):
            locales |= {(a.asname or a.name).split(".")[0] for a in nodo.names}
        elif isinstance(nodo, (ast.FunctionDef, ast.ClassDef)) and nodo is not metodo:
            locales.add(nodo.name)
        elif isinstance(nodo, ast.ExceptHandler) and nodo.name:
            locales.add(nodo.name)
    return locales


def nombres_libres_en_metodo(metodo: ast.FunctionDef) -> set[str]:
    cargas = {n.id for n in ast.walk(metodo)
              if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    return cargas - _nombres_locales(metodo)


_CAPTURAN_NAMEERROR = {"NameError", "Exception", "BaseException"}


def _captura_name_error(manejador: ast.ExceptHandler) -> bool:
    tipo = manejador.type
    if tipo is None:
        return True
    candidatos = tipo.elts if isinstance(tipo, ast.Tuple) else [tipo]
    return any(isinstance(t, ast.Name) and t.id in _CAPTURAN_NAMEERROR for t in candidatos)


def usos_de_file_sin_proteccion(arbol: ast.Module) -> list[int]:
    """Líneas donde se usa __file__ fuera de un try que captura NameError.

    FreeCAD no define __file__ al ejecutar Init.py/InitGui.py; el uso válido es el
    que tiene su fallback dentro de try/except NameError.
    """
    protegidos: set[int] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Try) and any(_captura_name_error(h) for h in nodo.handlers):
            for sentencia in nodo.body:
                protegidos.update(id(x) for x in ast.walk(sentencia))
    return sorted(n.lineno for n in ast.walk(arbol)
                  if isinstance(n, ast.Name) and n.id == "__file__"
                  and id(n) not in protegidos)


# ---------------------------------------------------------------------------
# N1 - ESTATICO
# ---------------------------------------------------------------------------

@dataclass
class Meta:
    """Datos que N1 descubre y que los niveles de FreeCAD necesitan."""
    nombre: str        # nombre del paquete (package.xml) = carpeta bajo Mod/
    clase: str         # clase del workbench (package.xml classname)
    comandos: list[str]
    modulos: list[str]
    creacion: dict[str, str]  # id de comando de creación -> clave de módulo


def n1_estructura() -> None:
    faltan = [r for r in ("Init.py", "InitGui.py", "package.xml", "freecad/vdo/__init__.py",
                          "freecad/vdo/commands.py", "freecad/vdo/creacion.py",
                          "Resources/icons/vdo_workbench.svg") if not (RAIZ / r).is_file()]
    faltan += [f"freecad/vdo/{c}/__init__.py" for c in CAPAS
               if not (PAQUETE / c / "__init__.py").is_file()]
    veredicto("N1", "estructura base y capas con __init__.py", [f"falta {f}" for f in faltan],
              "Init, InitGui, package.xml, commands, creacion, core, cad, ui, datos")
    veredicto("N1", "MN-01: app/ eliminado",
              ["existe freecad/vdo/app/ (la capa app se eliminó)"]
              if (PAQUETE / "app").exists() else [], "no existe freecad/vdo/app/")
    veredicto("N1", "freecad/ sin __init__.py (espacio de nombres compartido)",
              ["existe freecad/__init__.py: rompe los addons que comparten el espacio"]
              if (RAIZ / "freecad" / "__init__.py").exists() else [],
              "freecad/ es espacio de nombres")


def n1_init_gui() -> None:
    for nombre in ("Init.py", "InitGui.py"):
        ruta = RAIZ / nombre
        if not ruta.is_file():
            continue
        lineas = usos_de_file_sin_proteccion(leer_ast(ruta))
        veredicto("N1", f"{nombre}: __file__ solo dentro de try/except NameError",
                  [f"{nombre}:{n} usa __file__ sin protección (FreeCAD no lo define)"
                   for n in lineas],
                  "el único uso tiene su fallback en except NameError")


def n1_initgui_clases(clases: set[str], arbol: ast.Module) -> None:
    """Trampa de namespace: los métodos de una clase en InitGui.py no ven sus globales."""
    globales = globales_del_modulo(arbol)
    problemas = []
    for clase in (n for n in arbol.body if isinstance(n, ast.ClassDef)):
        for metodo in (m for m in clase.body if isinstance(m, ast.FunctionDef)):
            for nombre in sorted(nombres_libres_en_metodo(metodo) & globales):
                problemas.append(f"{clase.name}.{metodo.name} usa el global '{nombre}' "
                                 f"de InitGui.py (FreeCAD ejecuta el archivo con dos "
                                 f"espacios de nombres)")
    veredicto("N1", "InitGui.py: métodos sin globales del módulo", problemas,
              f"clases {sorted(clases)} sin globales en sus métodos")


def n1_package_xml() -> tuple[str, str] | None:
    ruta = RAIZ / "package.xml"
    try:
        raiz = ET.parse(ruta).getroot()
    except (OSError, ET.ParseError) as exc:
        fallo("N1", "package.xml legible", str(exc))
        return None
    nombre = _texto(raiz.find(f"{NS}name"))
    classname = _texto(raiz.find(f".//{NS}classname"))
    problemas = []
    if not nombre:
        problemas.append("package.xml sin <name>")
    if not classname:
        problemas.append("package.xml sin <classname>")
    clases_gui = definiciones_top(RAIZ / "InitGui.py") if (RAIZ / "InitGui.py").is_file() else set()
    if classname and classname not in clases_gui:
        problemas.append(f"classname {classname} no está definida en InitGui.py")
    for icono in (i.text.strip() for i in raiz.iter(f"{NS}icon") if i.text):
        if not (RAIZ / icono).is_file():
            problemas.append(f"icono de package.xml inexistente: {icono}")
    veredicto("N1", "package.xml: name, classname e iconos", problemas,
              f"name={nombre} classname={classname}")
    return (nombre, classname) if nombre and classname and not problemas else None


def _texto(elemento: ET.Element | None) -> str:
    return elemento.text.strip() if elemento is not None and elemento.text else ""


def n1_paths() -> None:
    """Carga core/paths.py por su ruta: importar freecad.vdo mezclaría los Mod/ del usuario."""
    fichero = RAIZ / "freecad" / "vdo" / "core" / "paths.py"
    codigo = ("import importlib.util; "
              f"spec = importlib.util.spec_from_file_location('paths_vdo', {str(fichero)!r}); "
              "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); "
              "print(m.ruta_icono('vdo_workbench.svg').is_file())")
    try:
        r = subprocess.run([sys.executable, "-I", "-c", codigo], capture_output=True,
                           text=True, timeout=60)
    except subprocess.TimeoutExpired:
        fallo("N1", "core/paths.py resuelve el icono", "tiempo excedido")
        return
    res = (r.stdout.strip().splitlines() or [""])[-1]
    veredicto("N1", "core/paths.py resuelve el icono del workbench",
              [] if r.returncode == 0 and res == "True" else [ultima_linea(r.stderr or r.stdout)],
              "ruta_icono apunta a un SVG existente")


def n1_capas() -> None:
    for capa, prohibidos in PROHIBIDOS_POR_CAPA.items():
        problemas = []
        for ruta in py_archivos(PAQUETE / capa):
            for modulo, linea in imports_de(ruta):
                if any(modulo == p or modulo.startswith(p + ".") for p in prohibidos):
                    problemas.append(f"{ruta.relative_to(RAIZ)}:{linea} importa {modulo}")
        veredicto("N1", f"MN-03: {capa}/ no importa capas superiores", problemas,
                  f"{capa}/ no importa {', '.join(p.split('.')[-1] for p in prohibidos)}")
    problemas = []
    for ruta in py_archivos(PAQUETE / "core"):
        problemas += _host_a_nivel_modulo(ruta)
    veredicto("N1", "P4: core/ sin FreeCAD ni Qt a nivel de módulo", problemas,
              "las importaciones de FreeCAD/Qt en core/ son perezosas")


def _host_a_nivel_modulo(ruta: Path) -> list[str]:
    problemas = []
    for nodo in leer_ast(ruta).body:
        if isinstance(nodo, ast.Import):
            nombres = [a.name for a in nodo.names]
        elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0:
            nombres = [nodo.module or ""]
        else:
            continue
        for nombre in nombres:
            if nombre.split(".")[0] in HOSTS:
                problemas.append(f"{ruta.relative_to(RAIZ)}:{nodo.lineno} importa {nombre}")
    return problemas


def n1_datos() -> dict:
    """Valida JSON de datos/ y devuelve modulos.json (vacío si no se puede leer)."""
    problemas = []
    modulos: dict = {}
    for ruta in sorted(DATOS.glob("*.json")):
        try:
            contenido = json.loads(ruta.read_text(encoding="utf-8"))
            if ruta.name == "modulos.json":
                modulos = contenido
        except (OSError, json.JSONDecodeError) as exc:
            problemas.append(f"{ruta.name}: {exc}")
    veredicto("N1", f"JSON de datos/ válidos ({len(list(DATOS.glob('*.json')))})", problemas,
              "todos parsean")
    return modulos


def _paneles_registrados() -> dict[str, tuple[str, str]]:
    """Lee el diccionario _PANELES de ui/interfaz.py sin importarlo."""
    for nodo in leer_ast(PAQUETE / "ui" / "interfaz.py").body:
        if (isinstance(nodo, ast.Assign) and isinstance(nodo.value, ast.Dict)
                and any(isinstance(t, ast.Name) and t.id == "_PANELES" for t in nodo.targets)):
            return {k.value: (v.elts[0].value, v.elts[1].value)
                    for k, v in zip(nodo.value.keys, nodo.value.values, strict=True)
                    if isinstance(k, ast.Constant) and isinstance(v, ast.Tuple)}
    return {}


def n1_modulos(modulos: dict) -> list[str]:
    """Contrato de datos/modulos.json: fábrica, panel e icono de cada módulo."""
    paneles = _paneles_registrados()
    problemas: dict[str, list[str]] = {"fabrica": [], "panel": [], "icono": []}
    for clave, spec in modulos.items():
        fabrica = spec.get("factory") or []
        if len(fabrica) != 2:
            problemas["fabrica"].append(f"{clave}: factory mal formada")
        elif not ruta_de_modulo(fabrica[0]).is_file():
            problemas["fabrica"].append(f"{clave}: no existe {fabrica[0]}")
        elif fabrica[1] not in definiciones_top(ruta_de_modulo(fabrica[0])):
            problemas["fabrica"].append(f"{clave}: {fabrica[1]} no está en {fabrica[0]}")
        ref = spec.get("panel")
        if ref is not None:
            if ref not in paneles:
                problemas["panel"].append(f"{clave}: panel {ref} no está en ui/interfaz.py")
            else:
                modulo, clase = paneles[ref]
                if clase not in definiciones_top(ruta_de_modulo(modulo)):
                    problemas["panel"].append(f"{clave}: {clase} no está en {modulo}")
        if not (ICONOS / spec.get("icon", "")).is_file():
            problemas["icono"].append(f"{clave}: icono {spec.get('icon')} inexistente")
    veredicto("N1", f"modulos.json: factory resuelve ({len(modulos)} módulos)",
              problemas["fabrica"], "cada factory es función de su módulo")
    veredicto("N1", "modulos.json: panel registrado en ui/interfaz.py",
              problemas["panel"], "cada panel tiene clase TaskPanel")
    veredicto("N1", "modulos.json: iconos existen", problemas["icono"], "todos existen")
    return list(modulos)


def _dict_literal(arbol: ast.Module, nombre: str) -> ast.Dict | None:
    for nodo in arbol.body:
        if (isinstance(nodo, ast.Assign) and isinstance(nodo.value, ast.Dict)
                and any(isinstance(t, ast.Name) and t.id == nombre for t in nodo.targets)):
            return nodo.value
    return None


def n1_comandos(modulos: list[str]) -> tuple[list[str], dict[str, str]]:
    ruta = PAQUETE / "commands.py"
    arbol = leer_ast(ruta)
    comandos = _dict_literal(arbol, "COMANDOS")
    barras = _dict_literal(arbol, "BARRAS")
    if comandos is None or barras is None:
        fallo("N1", "commands.py declara COMANDOS y BARRAS", "falta un diccionario literal")
        return [], {}
    ids = {k.value: v.id for k, v in zip(comandos.keys, comandos.values, strict=True)
           if isinstance(k, ast.Constant) and isinstance(v, ast.Name)}
    clases = {n.name for n in arbol.body if isinstance(n, ast.ClassDef)}
    en_barras = {e.value for lista in barras.values for e in lista.elts
                 if isinstance(e, ast.Constant)}
    veredicto("N1", f"COMANDOS: cada id tiene su clase ({len(ids)})",
              [f"{i} -> {c} no es una clase de commands.py"
               for i, c in ids.items() if c not in clases], "todas definidas")
    veredicto("N1", "BARRAS solo referencia comandos de COMANDOS",
              [f"{c} en BARRAS no está en COMANDOS" for c in sorted(en_barras - set(ids))],
              "consistente")
    veredicto("N1", "todo comando es alcanzable (barra o menú)",
              [f"{c} no aparece en ninguna barra ni en un menú"
               for c in ids if c not in en_barras and not _citado_fuera(c, ruta)],
              "cada comando tiene barra o entrada de menú")
    veredicto("N1", "comandos: iconos y MODULE_KEY válidos",
              _problemas_de_clases(arbol, set(modulos)), "iconos existen; claves en modulos.json")
    return list(ids), _creacion_por_comando(arbol, ids)


def _creacion_por_comando(arbol: ast.Module, ids: dict[str, str]) -> dict[str, str]:
    """Comandos de creación: los de clase con MODULE_KEY, con su clave de módulo."""
    clase_a_id = {clase: comando for comando, clase in ids.items()}
    creacion = {}
    for clase in (n for n in arbol.body if isinstance(n, ast.ClassDef)):
        if clase.name not in clase_a_id:
            continue
        for sentencia in clase.body:
            if (isinstance(sentencia, ast.Assign) and len(sentencia.targets) == 1
                    and isinstance(sentencia.targets[0], ast.Name)
                    and sentencia.targets[0].id == "MODULE_KEY"
                    and isinstance(sentencia.value, ast.Constant)
                    and sentencia.value.value):
                creacion[clase_a_id[clase.name]] = sentencia.value.value
    return creacion


def _citado_fuera(comando: str, comandos_py: Path) -> bool:
    return any(f'"{comando}"' in p.read_text(encoding="utf-8")
               for p in py_archivos(PAQUETE) if p != comandos_py)


def _problemas_de_clases(arbol: ast.Module, modulos: set[str]) -> list[str]:
    problemas = []
    for clase in (n for n in arbol.body if isinstance(n, ast.ClassDef)):
        for sentencia in clase.body:
            if not (isinstance(sentencia, ast.Assign) and len(sentencia.targets) == 1
                    and isinstance(sentencia.targets[0], ast.Name)
                    and isinstance(sentencia.value, ast.Constant)):
                continue
            nombre, valor = sentencia.targets[0].id, sentencia.value.value
            if nombre == "ICONO" and not (ICONOS / str(valor)).is_file():
                problemas.append(f"{clase.name}.ICONO {valor} inexistente")
            if nombre == "MODULE_KEY" and valor is not None and valor not in modulos:
                problemas.append(f"{clase.name}.MODULE_KEY {valor} no está en modulos.json")
    return problemas


def n1_goldens() -> None:
    archivos = sorted((RAIZ / "tests" / "golden").glob("*.json"))
    problemas = []
    for archivo in archivos:
        error = _error_json(archivo)
        if error:
            problemas.append(f"{archivo.name}: {error}")
    if not archivos:
        problemas.append("no hay goldens en tests/golden/")
    veredicto("N1", f"goldens JSON válidos ({len(archivos)})", problemas,
              "tests/test_goldens.py los lee con glob")


def _error_json(ruta: Path) -> str | None:
    try:
        json.loads(ruta.read_text(encoding="utf-8"))
        return None
    except (OSError, json.JSONDecodeError) as exc:
        return str(exc)


def n1_instalaciones_duplicadas() -> None:
    bases = [Path("/usr/share/freecad/Mod"), Path("/usr/lib/freecad/Mod"),
             Path.home() / ".local/share/FreeCAD/Mod", Path.home() / ".FreeCAD/Mod"]
    encontrados = [d for base in bases if base.is_dir() for d in base.glob("VDO*")
                   if d.resolve() != RAIZ.resolve()]
    if encontrados:
        for d in encontrados:
            aviso("N1", f"copia VDO distinta de este repo: {d}",
                  "no bloquea; FreeCAD podría cargar esa copia en lugar de la verificada")
    else:
        ok("N1", "sin copias VDO distintas en Mod/ del sistema o del usuario")


def n1_no_aplica() -> None:
    for nivel, nombre, motivo in NO_APLICA:
        no_aplica(nivel, f"[carpintería] {nombre}", motivo)


def n1_todo() -> Meta | None:
    titulo("N1 ESTATICO - invariantes, capas y contratos (sin FreeCAD)")
    n1_estructura()
    n1_init_gui()
    arbol_gui = leer_ast(RAIZ / "InitGui.py") if (RAIZ / "InitGui.py").is_file() else None
    xml = n1_package_xml()
    if arbol_gui is not None:
        clases = {n.name for n in arbol_gui.body if isinstance(n, ast.ClassDef)}
        n1_initgui_clases(clases, arbol_gui)
    n1_paths()
    n1_capas()
    _imports_legados()
    modulos_json = n1_datos()
    modulos = n1_modulos(modulos_json)
    comandos, creacion = n1_comandos(modulos)
    n1_goldens()
    n1_instalaciones_duplicadas()
    n1_no_aplica()
    if xml is None:
        return None
    return Meta(nombre=xml[0], clase=xml[1], comandos=comandos, modulos=modulos,
                creacion=creacion)


def _imports_legados() -> None:
    """Sin módulos vdo_* de nivel superior (nombre anterior al renombrado, ADR-MN09)."""
    patron = re.compile(r"^\s*(?:import|from)\s+(vdo_[a-z_0-9]+)", re.MULTILINE)
    problemas = []
    for ruta in py_archivos(PAQUETE):
        for modulo in sorted(set(patron.findall(ruta.read_text(encoding="utf-8")))):
            problemas.append(f"{ruta.relative_to(RAIZ)} importa {modulo}")
    veredicto("N1", "sin imports de módulos vdo_* (nombre anterior a ADR-MN09)", problemas,
              "ningún módulo con prefijo vdo_")


# ---------------------------------------------------------------------------
# Contexto de ejecución de FreeCAD (HOME aislado, offscreen)
# ---------------------------------------------------------------------------

class Contexto:
    def __init__(self, home: Path, artefactos: Path, ventana: bool) -> None:
        self.home = home
        self.artefactos = artefactos
        self.ventana = ventana

    def entorno(self) -> dict[str, str]:
        env = dict(os.environ)
        for var in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"):
            env.pop(var, None)
        env["HOME"] = str(self.home)
        env["QT_STYLE_OVERRIDE"] = "Fusion"
        if not self.ventana:
            env.pop("DISPLAY", None)
            env.pop("WAYLAND_DISPLAY", None)
            env["QT_QPA_PLATFORM"] = "offscreen"
        return env


def preparar_home(home: Path, ctx_nombre: str) -> None:
    """Enlaza Mod/<nombre> del HOME aislado al repo. Nunca toca el HOME real."""
    if home.resolve() == Path.home().resolve():
        raise SystemExit("--home apunta al HOME real; usa un directorio temporal")
    enlace = home / ".local" / "share" / "FreeCAD" / "Mod" / ctx_nombre
    enlace.parent.mkdir(parents=True, exist_ok=True)
    if enlace.is_symlink() or enlace.exists():
        if enlace.resolve() != RAIZ.resolve():
            raise SystemExit(f"{enlace} ya existe y no apunta a {RAIZ}; usa otro --home")
        return
    enlace.symlink_to(RAIZ, target_is_directory=True)


def _ejecutar(ctx: Contexto, cmd: list[str], timeout: int) -> tuple[str, bool]:
    """Devuelve (salida, excedido). Lanza FileNotFoundError si falta el binario."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           env=ctx.entorno())
        return r.stdout + r.stderr, False
    except subprocess.TimeoutExpired:
        return "", True


# ---------------------------------------------------------------------------
# N2 - CONSOLA (freecadcmd)
# ---------------------------------------------------------------------------

GUION_CONSOLA = '''
import importlib
import json
import pathlib
import sys

RAIZ = pathlib.Path(CONFIG["raiz"])
resultado = {}
for ruta in sorted((RAIZ / "freecad" / "vdo").rglob("*.py")):
    if "__pycache__" in ruta.parts:
        continue
    partes = list(ruta.relative_to(RAIZ).with_suffix("").parts)
    if partes[-1] == "__init__":
        partes = partes[:-1]
    nombre = ".".join(partes)
    try:
        importlib.import_module(nombre)
        resultado[nombre] = "OK"
    except BaseException as exc:
        resultado[nombre] = f"{type(exc).__name__}: {exc}"
resultado["__origen__"] = str(pathlib.Path(sys.modules["freecad.vdo"].__file__).resolve())
pathlib.Path(CONFIG["salida"]).write_text(
    json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
'''


def n2_consola(ctx: Contexto) -> None:
    titulo("N2 CONSOLA - freecadcmd ejecuta Init.py e importa el paquete")
    guion = ctx.home / "_sonda_consola.py"
    salida_json = ctx.artefactos / "n2_imports.json"
    salida_json.unlink(missing_ok=True)
    guion.write_text("CONFIG = " + repr({"raiz": str(RAIZ), "salida": str(salida_json)})
                     + "\n" + GUION_CONSOLA, encoding="utf-8")
    try:
        salida, excedido = _ejecutar(ctx, ["freecadcmd", str(guion)], TIMEOUT_CONSOLA)
    except FileNotFoundError:
        fallo("N2", "freecadcmd disponible", "no está en el PATH")
        return
    if excedido:
        fallo("N2", "freecadcmd termina", f"excedió {TIMEOUT_CONSOLA} s")
        return
    graves = [ln.strip()[:160] for ln in salida.splitlines()
              if "During initialization the error" in ln or "Traceback" in ln]
    veredicto("N2", "Init.py arranca sin errores de inicialización", graves[:6],
              "freecadcmd no reporta errores de inicialización")
    _verificar_origen(salida)
    _verificar_importaciones(salida_json)


def _verificar_origen(salida: str) -> None:
    """Init.py debe cargarse desde el repo verificado, no desde otra copia."""
    m = re.search(r"\[VDO\] Módulo cargado desde: (.+)", salida)
    if not m:
        fallo("N2", "Init.py carga el repo verificado", "no aparece el mensaje de carga")
        return
    origen = Path(m.group(1).strip()).resolve()
    veredicto("N2", "Init.py carga el repo verificado", [] if origen == RAIZ.resolve()
              else [f"cargado desde {origen}, se esperaba {RAIZ}"],
              f"cargado desde {origen}")


def _verificar_importaciones(salida_json: Path) -> None:
    if not salida_json.is_file():
        fallo("N2", "importación de todos los módulos del paquete",
              "la sonda no generó resultados")
        return
    resultado = json.loads(salida_json.read_text(encoding="utf-8"))
    origen = Path(resultado.pop("__origen__", "")).resolve()
    veredicto("N2", "el paquete freecad.vdo se importa desde el repo verificado",
              [] if origen.is_relative_to(RAIZ.resolve()) else [f"importado desde {origen}"],
              "sin copias mezcladas")
    problemas, opcionales = [], []
    for modulo, estado in sorted(resultado.items()):
        if estado == "OK":
            continue
        addon = OPCIONALES.get(modulo)
        if addon and addon in estado:
            opcionales.append(f"{modulo} requiere el addon {addon}")
        else:
            problemas.append(f"{modulo}: {estado[:140]}")
    total, buenos = len(resultado), sum(1 for e in resultado.values() if e == "OK")
    veredicto("N2", f"importación de todos los módulos ({buenos}/{total} OK)", problemas,
              "ningún módulo falla al importar")
    for texto in opcionales:
        no_aplica("N2", f"importación opcional: {texto.split(' requiere')[0]}",
                  texto.split(" requiere ")[1] + " (addon opcional, README 'Requisitos')")


# ---------------------------------------------------------------------------
# N3-N5 - sondas en FreeCAD con interfaz (offscreen)
# ---------------------------------------------------------------------------

CABECERA_GUI = '''
import json
import os
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtWidgets

r = {"pasos": {}, "valores": {}, "errores": [], "omitidos": {}, "en_curso": None}


def volcar():
    with open(CONFIG["reporte"], "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1, default=str)


def paso(nombre, fn):
    """Ejecuta un paso y vuelca el informe: si FreeCAD se cuelga, queda el paso en curso."""
    r["en_curso"] = nombre
    volcar()
    try:
        valor = fn()
        r["pasos"][nombre] = True
        r["valores"][nombre] = valor
        return valor
    except Exception:
        r["pasos"][nombre] = False
        r["errores"].append(nombre + ": " + traceback.format_exc())
        return None
    finally:
        r["en_curso"] = None
        volcar()


def pump():
    for _ in range(3):
        QtWidgets.QApplication.processEvents()
        Gui.updateGui()


def esperar(condicion, segundos=5.0):
    """Procesa eventos hasta que se cumpla la condición o pasen los segundos."""
    limite = time.time() + segundos
    while time.time() < limite:
        QtWidgets.QApplication.processEvents()
        if condicion():
            return True
        time.sleep(0.05)
    return condicion()


def volumen_propio(obj):
    try:
        if obj.Shape and not obj.Shape.isNull():
            return round(obj.Shape.Volume, 1)
    except Exception:
        pass
    return 0.0


def volumen(obj):
    """Volumen propio más el de los insertos (Hijos), en mm3."""
    total = volumen_propio(obj)
    for hijo in getattr(obj, "Hijos", None) or []:
        total += volumen_propio(hijo)
    return round(total, 1)


def captura():
    vista = Gui.activeDocument().activeView()
    vista.viewIsometric()
    vista.fitAll()
    pump()
    vista.saveImage(CONFIG["png"], 1400, 900, "White")
    assert os.path.isfile(CONFIG["png"]), "no se escribio la captura"
    return CONFIG["png"]


def responder_modal(intentos=20):
    """Contesta Sí al diálogo modal de FreeCAD (p. ej. 'Dependencias de objetos').

    Se reprograma hasta que aparezca un diálogo o se agoten los intentos, para que
    una confirmación que no llega no deje la sonda colgada.
    """
    w = QtWidgets.QApplication.activeModalWidget()
    if w is None:
        if intentos > 0:
            QtCore.QTimer.singleShot(250, lambda: responder_modal(intentos - 1))
        return
    textos = [t.text() for t in w.findChildren(QtWidgets.QLabel) if t.text()]
    texto = " ".join(" ".join(textos).split())[:400]
    # FreeCAD traduce los botones (p. ej. "&Sí"/"&No"): se busca por rol Qt, no por texto.
    rol_si = getattr(getattr(QtWidgets.QMessageBox, "ButtonRole", QtWidgets.QMessageBox),
                     "YesRole", None)
    botones = w.findChildren(QtWidgets.QPushButton)
    for boton in botones:
        es_si = (isinstance(w, QtWidgets.QMessageBox) and rol_si is not None
                 and w.buttonRole(boton) == rol_si)
        if es_si:
            r.setdefault("dialogos", []).append(texto + " [respondido: " + boton.text() + "]")
            boton.click()
            return
    r.setdefault("dialogos", []).append(texto + " [sin boton Sí; se rechaza]")
    w.reject()


def capturar():
    """Captura del canvas. Offscreen no tiene contexto OpenGL y saveImage se cuelga."""
    if not CONFIG["captura"]:
        r["omitidos"]["captura_canvas"] = (
            "sin ventana no hay contexto OpenGL (saveImage se cuelga offscreen); con "
            "xvfb-run -a y --ventana se hace; la revisión visual sigue pendiente")
        return None
    return paso("captura_canvas", captura)


def fin():
    volcar()
    for nombre in list(App.listDocuments()):
        try:
            App.closeDocument(nombre)
        except Exception:
            pass
    try:
        Gui.getMainWindow().close()
    except Exception:
        pass


try:
    exec(CONFIG["codigo"], globals())
except BaseException:
    r["errores"].append("sonda: " + traceback.format_exc())
finally:
    fin()
'''

CUERPO_GUI = '''
clase = CONFIG["clase"]
import freecad.vdo as paquete_vdo
r["origen_paquete"] = os.path.realpath(paquete_vdo.__file__)
r["vdo_presente"] = clase in Gui.listWorkbenches()
paso("activar_workbench", lambda: Gui.activateWorkbench(clase))
r["activo"] = Gui.activeWorkbench().name()
registrados = set(Gui.listCommands())
r["faltantes"] = [c for c in CONFIG["comandos"] if c not in registrados]
r["icono"] = getattr(Gui.getWorkbench(clase), "Icon", "") or ""
'''

CUERPO_CREAR = '''
from freecad.vdo.cad.coco import make_coco
from freecad.vdo.cad.panel import crear_pieza
from freecad.vdo.creacion import crear_modulo_interactivo

doc = App.newDocument("VDO_Verif")
paso("activar_workbench", lambda: Gui.activateWorkbench(CONFIG["clase"]))


def comando_crea(comando):
    """Pulsa el comando de barra: abre el panel, crea el módulo y se cancela con Escape."""
    antes = {o.Name for o in doc.Objects}
    Gui.runCommand(comando)
    pump()
    assert Gui.Control.activeDialog(), comando + " no abrio su panel (ver consola de FreeCAD)"
    creados = sorted(o.Name for o in doc.Objects
                     if o.Name not in antes and o.TypeId != "Spreadsheet::Sheet")
    # Escape/Cancelar del usuario: TaskDialog.reject() llega al panel y a su on_cancel.
    Gui.Control.activeTaskDialog().reject()
    pump()
    restos = sorted(o.Name for o in doc.Objects
                    if o.Name not in antes and o.TypeId != "Spreadsheet::Sheet")
    assert creados, comando + " no creo ningun objeto"
    assert not restos, "cancelar dejo objetos: " + ", ".join(restos)
    return creados


# Las hojas Params/Params_Melamina (Spreadsheet::Sheet) son infraestructura que crea el
# primer comando de creación de cualquier documento; no cuentan como restos.
for comando in sorted(CONFIG["creacion"]):
    paso("comando " + comando, lambda c=comando: comando_crea(c))


def modulos_con_geometria():
    """Cada módulo se crea por su fábrica; un fallo no oculta los demás."""
    detalle, problemas = {}, []
    for clave in CONFIG["modulos"]:
        try:
            obj = crear_modulo_interactivo(clave, {"nombre": "Chk_" + clave})
            assert obj is not None, "no creo objeto"
            detalle[clave] = volumen(obj)
        except Exception as exc:
            problemas.append(clave + ": " + str(exc)[:160])
    sin = sorted(k for k, v in detalle.items() if v <= 0)
    if sin:
        problemas.append("sin geometria: " + ", ".join(sin))
    assert not problemas, "; ".join(problemas)
    return detalle


paso("modulos_con_geometria", modulos_con_geometria)


def api_y_guardado():
    coco = make_coco(doc, {"nombre": "COCO_Demo", "alto": 720.0, "ancho": 600.0,
                           "fondo_modulo": 580.0})
    pieza = crear_pieza(doc, {"nombre": "Panel_Demo", "orientacion": "horizontal",
                              "largo": 600, "ancho": 580, "espesor": 18,
                              "cantos": {"norte": "FX", "sur": "FX", "este": "FX",
                                         "oeste": "FX"}})
    assert pieza is not None, "crear_pieza devolvio None"
    doc.recompute()
    assert volumen(coco) > 0 and volumen(pieza) > 0, "COCO o panel sin volumen"
    doc.saveAs(CONFIG["demo"])
    return {"COCO_Demo": volumen(coco), "Panel_Demo": volumen(pieza)}


paso("api_y_guardado", api_y_guardado)
capturar()
'''

CUERPO_ABRIR = '''
Gui.activateWorkbench(CONFIG["clase"])
doc = paso("abrir_demo", lambda: App.openDocument(CONFIG["demo"]))
r["wb_activo"] = Gui.activeWorkbench().name()
if doc is not None:
    paso("recompute", lambda: doc.recompute())
    objetos = {o.Name: o for o in doc.Objects}
    r["objetos"] = sorted(objetos)
    ESPERADOS = ("COCO_Demo", "Panel_Demo")

    def contenido():
        faltan = [n for n in ESPERADOS if n not in objetos]
        assert not faltan, "al reabrir faltan: " + ", ".join(faltan)
        sin = [n for n in ESPERADOS if volumen(objetos[n]) <= 0]
        assert not sin, "al reabrir sin volumen: " + ", ".join(sin)
        return {n: volumen(objetos[n]) for n in ESPERADOS}

    paso("contenido_al_reabrir", contenido)
    capturar()
'''

CUERPO_INSERTOS = '''
import json as js

from freecad.vdo.cad.coco import make_coco
from freecad.vdo.cad.lista_corte import extraer_piezas_del_documento
from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel

N = 3
ALTO, ANCHO, FONDO, TOL = 720.0, 600.0, 580.0, 1.0
doc = App.newDocument("VDO_Insertos")
paso("activar_workbench", lambda: Gui.activateWorkbench(CONFIG["clase"]))


def aplicar(coco, contenido):
    """Pulsa Aceptar en el panel del COCO con ese contenido de vano."""
    panel = CocoUnifiedTaskPanel(coco)
    coco.VDO_Contenido_JSON = js.dumps(contenido, ensure_ascii=False)
    panel.editor_divisiones.cargar_desde_objeto(coco)
    assert panel.accept(), "accept() del panel del COCO devolvio False"
    pump()
    doc.recompute()


def cajones():
    return [o for o in doc.Objects if o.Name.startswith("Cj_")]


coco = make_coco(doc, {"nombre": "COCO_Ins", "alto": ALTO, "ancho": ANCHO,
                       "fondo_modulo": FONDO})
doc.recompute()
paso("insertos_creados", lambda: aplicar(
    coco, {"0,0": {"tipo": "cajon", "config": {"cantidad": N, "nombre": "Cj"}}}))


def _materializados():
    hallados = cajones()
    assert len(hallados) == N, "se esperaban %d cajones, hay %d" % (N, len(hallados))
    en_hijos = {h.Name for h in coco.Hijos}
    fuera = sorted(o.Name for o in hallados if o.Name not in en_hijos)
    assert not fuera, "cajones que no son Hijos del COCO: " + ", ".join(fuera)
    vacios = sorted(o.Name for o in hallados if volumen_propio(o) <= 0)
    assert not vacios, "cajones sin volumen: " + ", ".join(vacios)
    return len(hallados)


paso("cajones_materializados", _materializados)


def _escalonada():
    zs = [round(o.Placement.Base.z, 3) for o in cajones()]
    assert len(set(zs)) == N, "los cajones comparten altura: %s" % zs
    return sorted(zs)


paso("torre_escalonada", _escalonada)


def _dentro():
    fuera = []
    for o in cajones():
        bb = o.Shape.BoundBox
        if not (-TOL <= bb.XMin and bb.XMax <= ANCHO + TOL):
            fuera.append("%s X %.1f..%.1f (mueble 0..%.0f)" % (o.Name, bb.XMin, bb.XMax, ANCHO))
        if not (-TOL <= bb.ZMin and bb.ZMax <= ALTO + TOL):
            fuera.append("%s Z %.1f..%.1f (mueble 0..%.0f)" % (o.Name, bb.ZMin, bb.ZMax, ALTO))
        if bb.YMax > FONDO + TOL:
            fuera.append("%s Y max %.1f (fondo %.0f)" % (o.Name, bb.YMax, FONDO))
    assert not fuera, "; ".join(fuera)
    return True


paso("dentro_del_mueble", _dentro)


def _lista_corte():
    piezas = extraer_piezas_del_documento("todo")
    nombres = [p.get("nombre", "?") for p in piezas]
    repetidos = sorted({n for n in nombres if nombres.count(n) > 1})
    assert not repetidos, "la lista de corte duplica: " + ", ".join(repetidos[:6])
    minimo = 5 + 6 * N  # 5 tableros de la carcasa + 6 piezas por cajón
    assert len(piezas) >= minimo, "lista de corte con %d piezas, se esperaban %d" % (
        len(piezas), minimo)
    return len(piezas)


paso("lista_corte_sin_duplicados", _lista_corte)


def _retirada():
    antes = {o.Name for o in doc.Objects}
    cajas = {o.Name for o in cajones()}
    aplicar(coco, {})
    esperados = antes - cajas
    actuales = {o.Name for o in doc.Objects}
    sobran, faltan = sorted(actuales - esperados), sorted(esperados - actuales)
    assert not sobran and not faltan, "tras vaciar el vano sobran %s y faltan %s" % (
        sobran, faltan)
    assert not coco.Hijos, "COCO.Hijos no vacio tras vaciar el vano"
    return True


paso("retirar_insertos_sin_huerfanos", _retirada)


def _cascada():
    c2 = make_coco(doc, {"nombre": "COCO_Borrar", "alto": ALTO, "ancho": ANCHO,
                         "fondo_modulo": FONDO})
    doc.recompute()
    aplicar(c2, {"0,0": {"tipo": "cajon", "config": {"cantidad": 2, "nombre": "Bj"}}})
    hijos, nombre_coco = [h.Name for h in c2.Hijos], c2.Name
    assert hijos, "el COCO de prueba no recibio insertos"
    Gui.Selection.clearSelection()
    Gui.Selection.addSelection(doc.Name, nombre_coco)
    QtCore.QTimer.singleShot(250, responder_modal)
    Gui.runCommand("Std_Delete")  # FreeCAD pregunta por las dependencias: se confirma
    esperar(lambda: doc.getObject(nombre_coco) is None)
    pump()
    dialogos = " ; ".join(r.get("dialogos", []))
    assert doc.getObject(nombre_coco) is None, "el COCO no se borro (" + dialogos + ")"
    restos = [n for n in hijos if doc.getObject(n) is not None]
    assert not restos, ("al borrar el COCO quedan insertos huerfanos: " + ", ".join(restos)
                        + " (dialogo: " + dialogos + ")")
    return True


paso("borrar_coco_arrastra_insertos", _cascada)
'''


def _guion_gui(config: dict) -> str:
    return "CONFIG = " + repr(config) + "\n" + CABECERA_GUI


def _sonda(ctx: Contexto, nivel: str, nombre: str, meta: Meta, codigo: str,
           extra: dict | None = None) -> dict | None:
    """Ejecuta una sonda en FreeCAD con interfaz y devuelve su informe."""
    reporte = ctx.artefactos / f"{nombre}.json"
    reporte.unlink(missing_ok=True)
    config = {"clase": meta.clase, "comandos": meta.comandos, "modulos": meta.modulos,
              "creacion": meta.creacion,
              "reporte": str(reporte), "demo": str(ctx.artefactos / DEMO),
              "png": str(ctx.artefactos / f"{nombre}.png"), "captura": ctx.ventana,
              "codigo": textwrap.dedent(codigo)}
    config.update(extra or {})
    guion = ctx.home / f"_sonda_{nombre}.FCMacro"
    guion.write_text(_guion_gui(config), encoding="utf-8")
    try:
        salida, excedido = _ejecutar(ctx, ["freecad", str(guion)], TIMEOUT_GUI)
    except FileNotFoundError:
        fallo(nivel, f"sonda {nombre}: freecad disponible", "no está en el PATH")
        return None
    if not reporte.is_file():
        motivo = f"FreeCAD excedió {TIMEOUT_GUI} s" if excedido else ultima_linea(salida)
        fallo(nivel, f"sonda {nombre}: no generó informe", motivo)
        return None
    if excedido:
        fallo(nivel, f"sonda {nombre}", f"FreeCAD excedió {TIMEOUT_GUI} s (informe parcial)")
    return json.loads(reporte.read_text(encoding="utf-8"))


def _reportar_pasos(nivel: str, prefijo: str, reporte: dict) -> None:
    errores = reporte.get("errores", [])
    pasos = reporte.get("pasos", {})
    if reporte.get("en_curso"):
        fallo(nivel, f"{prefijo}: {reporte['en_curso']}", "FreeCAD se quedó colgado en este paso")
    for nombre, bien in pasos.items():
        etiqueta = f"{prefijo}: {nombre}"
        if bien:
            valor = reporte.get("valores", {}).get(nombre)
            ok(nivel, etiqueta, "" if valor in (None, True) else str(valor)[:160])
        else:
            ligados = [e for e in errores if e.startswith(nombre + ":")]
            fallo(nivel, etiqueta, ultima_linea(ligados[0]) if ligados else "sin detalle")
    for error in errores:
        if not any(error.startswith(n + ":") for n in pasos):
            fallo(nivel, f"{prefijo}: error de la sonda", ultima_linea(error))
    for paso_omitido, motivo in reporte.get("omitidos", {}).items():
        no_aplica(nivel, f"{prefijo}: {paso_omitido}", motivo)


def n3_gui(ctx: Contexto, meta: Meta) -> None:
    titulo("N3 GUI - FreeCAD con interfaz registra y activa el workbench")
    rep = _sonda(ctx, "N3", "gui", meta, CUERPO_GUI)
    if rep is None:
        return
    clase = meta.clase
    origen = Path(rep.get("origen_paquete", "")).resolve()
    veredicto("N3", "el paquete freecad.vdo de FreeCAD es el repo verificado",
              [] if origen.is_relative_to(RAIZ.resolve()) else [f"cargado desde {origen}"],
              "sin copias mezcladas")
    veredicto("N3", f"{clase} registrado en FreeCAD",
              [] if rep.get("vdo_presente") else [f"{clase} ausente de listWorkbenches()"],
              f"{clase} registrado")
    veredicto("N3", "workbench activo tras activarlo",
              [] if rep.get("activo") == clase else [f"activo={rep.get('activo')}"],
              "se activa")
    faltan = rep.get("faltantes", [])
    veredicto("N3", f"comandos registrados ({len(meta.comandos)})",
              [f"sin registrar: {', '.join(faltan)}"] if faltan else [],
              "todos los de commands.COMANDOS")
    icono = rep.get("icono", "")
    veredicto("N3", "icono del workbench existe",
              [] if icono and Path(icono).is_file() else [f"icono no encontrado: {icono!r}"],
              "se resuelve en disco")
    _reportar_pasos("N3", "sonda gui", rep)


def n4_e2e(ctx: Contexto, meta: Meta) -> None:
    titulo("N4 END-TO-END - comando de barra, cada módulo, guardar y reabrir")
    rep = _sonda(ctx, "N4", "crear", meta, CUERPO_CREAR)
    if rep is not None:
        _reportar_pasos("N4", "crear", rep)
    rep2 = _sonda(ctx, "N4", "abrir", meta, CUERPO_ABRIR,
                  {"png": str(ctx.artefactos / "abrir.png")})
    if rep2 is not None:
        _reportar_pasos("N4", "reabrir", rep2)
        veredicto("N4", "al reabrir el workbench VDO está activo",
                  [] if rep2.get("wb_activo") == meta.clase
                  else [f"activo={rep2.get('wb_activo')}"], "VDOWorkbench activo")


def n5_insertos(ctx: Contexto, meta: Meta) -> None:
    titulo("N5 INSERTOS - cajones del COCO: volumen, pose, lista de corte y retirada")
    rep = _sonda(ctx, "N5", "insertos", meta, CUERPO_INSERTOS)
    if rep is not None:
        _reportar_pasos("N5", "insertos", rep)


# ---------------------------------------------------------------------------
# Principal
# ---------------------------------------------------------------------------

def _commit() -> str:
    try:
        r = subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "--short", "HEAD"],
                           capture_output=True, text=True, timeout=20)
        return r.stdout.strip() or "desconocido"
    except (OSError, subprocess.TimeoutExpired):
        return "desconocido"


def _resumen(artefactos: Path) -> None:
    cuenta = INFORME.cuenta()
    titulo("RESULTADO")
    print(f"  OK {cuenta['OK']} | FALLO {cuenta['FALLO']} | AVISO {cuenta['AVISO']} "
          f"| NO APLICA {cuenta['NO APLICA']}  (commit {_commit()})")
    for f in INFORME.fallos():
        print(f"  FALLO {f['nombre']}: {f['detalle']}")
    (artefactos / "informe.json").write_text(
        json.dumps({"commit": _commit(), "cuenta": cuenta, "filas": INFORME.filas},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    if INFORME.fallos():
        print(f"  {cuenta['FALLO']} fallo(s). Código de salida 1.")
    else:
        print("  Sin fallos. Código de salida 0.")


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Verifica que el workbench VDO carga y funciona")
    ap.add_argument("--solo-estatico", action="store_true",
                    help="solo N1 (sin FreeCAD)")
    ap.add_argument("--gui", action="store_true", help="incluye N3 (abre FreeCAD offscreen)")
    ap.add_argument("--e2e", action="store_true", help="incluye N3, N4 y N5")
    ap.add_argument("--home", metavar="DIR", help="HOME aislado para FreeCAD")
    ap.add_argument("--artefactos", metavar="DIR", help="salida (por defecto .verif/)")
    ap.add_argument("--ventana", action="store_true", help="muestra la ventana de FreeCAD")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = _parser()
    args = ap.parse_args(argv)
    if args.solo_estatico and (args.gui or args.e2e):
        ap.error("--solo-estatico no se combina con --gui ni con --e2e")
    print("=" * 62 + "\n VERIFICACION DE CARGA - workbench VDO (minimalismo)\n" + "=" * 62)
    print(f"Repo: {RAIZ}  commit {_commit()}")
    artefactos = Path(args.artefactos) if args.artefactos else RAIZ / ".verif"
    artefactos.mkdir(parents=True, exist_ok=True)
    meta = n1_todo()
    if not args.solo_estatico:
        _niveles_freecad(args, meta, artefactos)
    _resumen(artefactos)
    return 1 if INFORME.fallos() else 0


def _niveles_freecad(args: argparse.Namespace, meta: Meta | None,
                     artefactos: Path) -> None:
    temporal = args.home is None
    home = Path(args.home) if args.home else Path(tempfile.mkdtemp(prefix="vdo-verify-home-"))
    try:
        if meta is None:
            fallo("N2", "niveles FreeCAD", "N1 no pudo leer package.xml; no se sigue")
            return
        preparar_home(home, meta.nombre)
        ctx = Contexto(home, artefactos, args.ventana)
        n2_consola(ctx)
        if args.gui or args.e2e:
            n3_gui(ctx, meta)
        if args.e2e:
            n4_e2e(ctx, meta)
            n5_insertos(ctx, meta)
    finally:
        if temporal:
            shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
