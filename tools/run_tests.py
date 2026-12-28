"""Runner único de la suite VDO. Sirve en modo puro y en modo FreeCAD.

Variables de entorno:
  VDO_TEST_DIR  carpeta donde buscar test_*.py (obligatoria)
  VDO_TEST_OUT  fichero de salida con una línea por test: "<estado> <id>" (obligatoria)

Modo puro:      VDO_TEST_DIR=tests VDO_TEST_OUT=out.txt python3 tools/run_tests.py
Modo FreeCAD:   VDO_TEST_DIR=tests VDO_TEST_OUT=out.txt freecadcmd tools/run_tests.py
  (con flatpak: flatpak run --command=freecadcmd org.freecad.FreeCAD tools/run_tests.py)

Códigos de salida:
  0  todos los tests OK o SKIP
  1  hay FALLO, ERROR o NO_EJECUTADO, o una excepción escapó de la suite
  2  configuración inválida (falta una variable, VDO_TEST_DIR/VDO_TEST_OUT no válidos)

Aislamiento: el runner fija freecad.__path__ al repo que ejecuta y los hijos lo fijan con
tests/soporte/freecad_repo.py. NO aísla HOME: FreeCAD fija su carpeta de usuario al arrancar
(XDG_CONFIG_HOME si está definida; si no, HOME), antes de que este script se ejecute, y
reescribe user.cfg y system.cfg al salir aunque no haya cambios. Por eso el runner aborta con
código 2 si HOME es el directorio home real. Lanzar siempre con HOME y XDG temporales.
"""

import os
import sys
import unittest


def _forzar_utf8():
    """Salida en UTF-8 aunque el entorno no lo pida (LANG, PYTHONIOENCODING).

    Sin esto, los mensajes con tildes fallan con UnicodeEncodeError en entornos sin UTF-8.
    """
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


class _Registro(unittest.TestResult):
    """Registra qué tests llegaron a ejecutarse (startTest). Los que no, no pasaron ni fallaron."""

    def __init__(self):
        super().__init__()
        self.iniciados = set()

    def startTest(self, test):
        self.iniciados.add(test.id())
        super().startTest(test)


def _problema_salida(salida):
    """Motivo por el que no se puede escribir el resumen en ``salida``, o None.

    Se comprueba antes de ejecutar la suite. Si no se comprueba, la escritura falla
    al final con una excepción que sale del script sin liberar los widgets Qt (causa
    del SIGSEGV/abort al cerrar, medida con VDO_TEST_OUT apuntando a un directorio).
    """
    if os.path.isdir(salida):
        return "es un directorio; hace falta una ruta de fichero"
    if not os.path.isdir(os.path.dirname(salida) or "."):
        return "el directorio padre no existe"
    return None


def _home_es_perfil_real():
    """True si HOME es el directorio home real del usuario (donde FreeCAD guarda su perfil).

    Se comprueba antes de importar FreeCAD. Si HOME no está definido, FreeCAD no escribe en
    el perfil real (usa una ruta relativa), así que devuelve False.
    """
    home = os.environ.get("HOME")
    if not home:
        return False
    try:
        import pwd
        real = pwd.getpwuid(os.getuid()).pw_dir
    except (ImportError, KeyError):
        return False
    return os.path.realpath(home) == os.path.realpath(real)


def _huella_perfil_real():
    """(ruta, sha256) de user.cfg y system.cfg del perfil real de FreeCAD (los existentes)."""
    import hashlib
    try:
        import pwd
        real = pwd.getpwuid(os.getuid()).pw_dir
    except (ImportError, KeyError):
        return []
    filas = []
    for nombre in ("user.cfg", "system.cfg"):
        ruta = os.path.join(real, ".config", "FreeCAD", "v26-3", nombre)
        if os.path.isfile(ruta):
            with open(ruta, "rb") as f:
                filas.append((ruta, hashlib.sha256(f.read()).hexdigest()))
    return filas


def main():
    _forzar_utf8()
    faltan = [v for v in ("VDO_TEST_DIR", "VDO_TEST_OUT") if not os.environ.get(v)]
    if faltan:
        print("Falta variable de entorno obligatoria: " + ", ".join(faltan)
              + ". Ver la cabecera de tools/run_tests.py.", file=sys.stderr)
        return 2
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    directorio = os.path.join(raiz, os.environ["VDO_TEST_DIR"])
    salida = os.path.join(raiz, os.environ["VDO_TEST_OUT"])
    if not os.path.isdir(directorio):
        print(f"VDO_TEST_DIR inválido ({directorio}): no es un directorio", file=sys.stderr)
        return 2
    problema = _problema_salida(salida)
    if problema:
        print(f"VDO_TEST_OUT inválido ({salida}): {problema}", file=sys.stderr)
        return 2
    if _home_es_perfil_real():
        print("HOME apunta al perfil real de FreeCAD (" + os.environ["HOME"] + "). "
              "Lanzar con HOME y XDG_CONFIG_HOME temporales; ver la cabecera de tools/run_tests.py.",
              file=sys.stderr)
        return 2
    sys.path.insert(0, raiz)
    sys.path.insert(0, directorio)
    # Sin guard __name__: freecadcmd ejecuta el script con otro __name__.
    # Importar freecad (nativo) vacía los globales de __main__: todo lo que se use después
    # se liga aquí como local antes de esos imports.
    ejecutar = _ejecutar
    from tests.soporte.freecad_repo import fijar_paquete_freecad
    from tests.soporte.qt import liberar_widgets
    fijar_paquete_freecad(raiz)
    # Los widgets Qt se liberan en finally: también si la suite lanza una excepción.
    # Chequeo de la ejecución: si el perfil real cambia mientras corre la suite, se aborta con 1.
    # Lo que FreeCAD escriba al salir (después de este script) no puede verlo este chequeo.
    antes = _huella_perfil_real()
    try:
        codigo = ejecutar(directorio, salida)
    finally:
        liberar_widgets()
    if _huella_perfil_real() != antes:
        print("El perfil real de FreeCAD (user.cfg/system.cfg) cambio durante la suite. "
              "Revisar qué proceso lo escribió.", file=sys.stderr)
        return 1
    return codigo


def _ejecutar(directorio, salida):
    # Importar el FreeCAD nativo desde Python puro (lo hacen los tests al importar
    # freecad/__init__.py del sistema) vacía el espacio de nombres de __main__, o sea, los
    # globales de este fichero. Por eso todo lo que se usa después de discover() se liga
    # aquí como local o como cierre, no como global del módulo.
    import unittest as _unittest
    registro_cls = _Registro

    def _ids(suite):
        for t in suite:
            if isinstance(t, _unittest.TestSuite):
                yield from _ids(t)
            else:
                yield t

    # FreeCADCmd no define FreeCAD.__spec__; importlib.util.find_spec() falla sin él y
    # tumba varios módulos de prueba al importarse. Se define aquí, una vez, para todos.
    try:
        import FreeCAD as _fc
        if getattr(_fc, "__spec__", None) is None:
            import importlib.machinery
            _fc.__spec__ = importlib.machinery.ModuleSpec("FreeCAD", None)
    except ImportError:
        pass

    descubiertos = _unittest.defaultTestLoader.discover(
        directorio, pattern="test_*.py", top_level_dir=directorio)
    # unittest vacía la suite al ejecutarla: los ids se recogen antes
    todos = [t.id() for t in _ids(descubiertos)]
    resultado = registro_cls()
    descubiertos.run(resultado)

    # Cada entrada de failures/errors se escribe tal cual. Sin reclasificación a SKIP.
    def _ultima(tb):
        lineas = [renglon for renglon in tb.strip().splitlines() if renglon.strip()]
        return lineas[-1] if lineas else ""

    filas = [("FALLO", t.id(), _ultima(tb)) for t, tb in resultado.failures]
    filas += [("ERROR", t.id(), _ultima(tb)) for t, tb in resultado.errors]
    filas += [("SKIP", t.id(), motivo) for t, motivo in resultado.skipped]

    ejecutados_o_omitidos = {t.id() for t, _ in
                             resultado.failures + resultado.errors + resultado.skipped}
    # Si setUpClass omite la clase (entorno ausente), sus tests no llegan a iniciarse.
    # Se reportan como SKIP con el mismo motivo impreso por setUpClass, no como NO_EJECUTADO.
    omitidas_por_clase = {}
    for t, motivo in resultado.skipped:
        tid_sc = t.id()
        if tid_sc.startswith("setUpClass (") and tid_sc.endswith(")"):
            omitidas_por_clase[tid_sc[len("setUpClass ("):-1]] = motivo
    for tid in todos:
        if tid not in ejecutados_o_omitidos:
            if tid in resultado.iniciados:
                filas.append(("OK", tid, ""))
            elif tid.rsplit(".", 1)[0] in omitidas_por_clase:
                filas.append(("SKIP", tid, omitidas_por_clase[tid.rsplit(".", 1)[0]]))
            else:
                filas.append(("NO_EJECUTADO", tid, ""))

    filas.sort(key=lambda f: f[1])
    n_ok = sum(1 for f in filas if f[0] == "OK")
    n_fail = sum(1 for f in filas if f[0] == "FALLO")
    n_error = sum(1 for f in filas if f[0] == "ERROR")
    n_skip = sum(1 for f in filas if f[0] == "SKIP")
    n_no_exec = sum(1 for f in filas if f[0] == "NO_EJECUTADO")
    with open(salida, "w", encoding="utf-8") as f:
        for estado, tid, detalle in filas:
            f.write("{} {}{}\n".format(estado, tid, (" :: " + detalle[:300]) if detalle else ""))
        f.write(f"\nRESUMEN ejecutados={n_ok + n_fail + n_error + n_skip} "
                f"fallos={n_fail} errores={n_error} skip={n_skip} no_ejecutado={n_no_exec}\n")
    print(f"RESUMEN ejecutados={n_ok + n_fail + n_error + n_skip} "
          f"fallos={n_fail} errores={n_error} skip={n_skip} no_ejecutado={n_no_exec} -> {salida}")
    # Código de salida honesto: cualquier FALLO, ERROR o NO_EJECUTADO devuelve 1 (F19-D1).
    return 1 if (n_fail or n_error or n_no_exec) else 0


# Sin guard __name__: freecadcmd ejecuta el script con otro __name__ y no entraría.
# No se usa atexit: bajo freecadcmd no se ejecuta.
#
# Una excepción que escape de main() debe dar código distinto de 0. freecadcmd imprime
# "Exception while processing file" y sale con 0 si no se captura aquí.
# Tras main() solo se usan imports locales (ver _ejecutar()). El flush es explícito: con
# salida a fichero, freecadcmd no vaciaba el RESUMEN del buffer de stdout.
try:
    _codigo_salida = main()
except Exception:
    import traceback
    traceback.print_exc()
    _codigo_salida = 1
import sys as _sys
_sys.stdout.flush()
_sys.stderr.flush()
raise SystemExit(_codigo_salida)
