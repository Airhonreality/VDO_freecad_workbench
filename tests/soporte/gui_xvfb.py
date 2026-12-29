"""Ejecuta un escenario dentro del binario gráfico de FreeCAD bajo Xvfb (pruebas de árbol y vista).

freecadcmd no tiene interfaz (GuiUp falso): el árbol y los ViewProviders solo existen con
`freecad` y una pantalla virtual. El escenario corre en un proceso aparte con HOME aislado, así
que no toca el perfil del usuario.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile

__all__ = ["ejecutar_escenario_gui", "disponible_gui"]

_RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def disponible_gui() -> bool:
    """True si hay `xvfb-run` y el binario gráfico `freecad` en el PATH."""
    return shutil.which("xvfb-run") is not None and shutil.which("freecad") is not None


def ejecutar_escenario_gui(codigo: str) -> dict | None:
    """Corre ``codigo`` (Python de nivel superior) en `freecad` con Xvfb.

    El código ve estas funciones ya definidas: ``App``, ``Gui``, ``procesar(segundos)``,
    ``rutas_de(etiqueta)``, ``crear(clave, comando, seleccion, nombre)``, ``vdo_guard``, y debe
    rellenar el dict ``resultado`` (serializable a JSON). Devuelve ese dict, o None si el proceso
    no dejó salida.
    """
    tmp = tempfile.mkdtemp(prefix="vdo_gui_")
    try:
        ruta_codigo = os.path.join(tmp, "codigo_escenario.py")
        guion = os.path.join(tmp, "escenario.py")
        salida = os.path.join(tmp, "salida.json")
        with open(ruta_codigo, "w", encoding="utf-8") as fh:
            fh.write(codigo)
        with open(guion, "w", encoding="utf-8") as fh:
            fh.write(_CABECERA + _EJECUCION.replace("__CODIGO__", repr(ruta_codigo)) + _PIE)
        home = os.path.join(tmp, "home")
        for sub in (".config", os.path.join(".local", "share"), ".cache"):
            os.makedirs(os.path.join(home, sub), exist_ok=True)
        entorno = {
            **os.environ,
            "HOME": home,
            "XDG_CONFIG_HOME": os.path.join(home, ".config"),
            "XDG_DATA_HOME": os.path.join(home, ".local", "share"),
            "XDG_CACHE_HOME": os.path.join(home, ".cache"),
            "VDO_TEST_RAIZ": _RAIZ,
            "VDO_TEST_SALIDA": salida,
        }
        subprocess.run(["xvfb-run", "-a", "freecad", guion], env=entorno,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=240, check=False)
        if not os.path.exists(salida):
            return None
        with open(salida, encoding="utf-8") as fh:
            return json.load(fh)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


_CABECERA = r'''
import json, os, sys, time, traceback
RAIZ = os.environ["VDO_TEST_RAIZ"]
SALIDA = os.environ["VDO_TEST_SALIDA"]
sys.path.insert(0, RAIZ)
from tests.soporte.freecad_repo import fijar_paquete_freecad
fijar_paquete_freecad(RAIZ)
import FreeCAD as App
import FreeCADGui as Gui
from freecad.vdo.qt_compat import QtCore, QtWidgets
from freecad.vdo.cad.guardian import vdo_guard
from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui.view_providers import reparar_viewprovider

resultado = {}


def procesar(segundos=1.0):
    t0 = time.time()
    while time.time() - t0 < segundos:
        QtWidgets.QApplication.processEvents()
        time.sleep(0.05)


def rutas_de(etiqueta):
    rutas = []
    for arbol in Gui.getMainWindow().findChildren(QtWidgets.QTreeWidget):
        arbol.expandAll()
        for item in arbol.findItems(etiqueta, QtCore.Qt.MatchExactly | QtCore.Qt.MatchRecursive, 0):
            camino, p = [], item
            while p is not None:
                camino.append(p.text(0))
                p = p.parent()
            rutas.append("/".join(reversed(camino)))
    return rutas


def crear(clave, comando, seleccion, nombre):
    cfg = comando()._configuracion_con_contenedor(seleccion)
    cfg["nombre"] = nombre
    obj = crear_modulo_interactivo(clave, cfg, adjuntar_vista=reparar_viewprovider)
    procesar()
    return obj

'''

_EJECUCION = r'''
try:
    exec(compile(open(__CODIGO__, encoding="utf-8").read(), __CODIGO__, "exec"), globals())
except Exception:
    resultado["error"] = traceback.format_exc()
'''

_PIE = r'''
finally:
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(resultado, fh)
    os._exit(0)
'''
