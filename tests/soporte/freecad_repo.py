"""Fija ``freecad.__path__`` al paquete del repo que se está probando.

El FreeCAD del sistema tiene su propio paquete ``freecad`` con ``__init__.py``; si además hay
una copia instalada de VDO (Mod/VDO), ``freecad.vdo`` puede resolver a otro repo. Esta función
antepone ``<raiz>/freecad`` igual que hace ``run_gui_repo.py``.

Los procesos hijos (``sys.executable -c ...``) no heredan este ajuste: cada script hijo debe
llamarla antes de importar ``freecad.vdo``.
"""

import os


def fijar_paquete_freecad(raiz):
    """Devuelve True si FreeCAD está disponible y queda fijado; False en modo puro."""
    try:
        import freecad
    except ImportError:
        return False
    repo = os.path.join(raiz, "freecad")
    freecad.__path__ = [repo] + [p for p in freecad.__path__ if p != repo]
    return True
