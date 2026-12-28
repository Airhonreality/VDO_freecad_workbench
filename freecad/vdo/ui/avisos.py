"""ui/avisos.py — avisos al usuario por medidas no válidas (D-05).

Un valor rechazado nunca llega a la consola de FreeCAD como excepción cruda:
se registra como aviso y, con interfaz gráfica, se muestra en un cuadro.
"""

from __future__ import annotations

from typing import Any

import FreeCAD as App

from freecad.vdo.qt_compat import QtWidgets

TITULO_AVISO = "Medidas no válidas"


def avisar_medida_invalida(padre: Any, mensaje: str) -> None:  # Any: widget Qt o None
    """Registra el aviso en la consola y, si hay GUI, lo muestra al usuario."""
    App.Console.PrintWarning(f"[VDO] {mensaje}\n")
    if QtWidgets.QApplication.instance() is None:
        return
    QtWidgets.QMessageBox.warning(padre, TITULO_AVISO, mensaje)


__all__ = ["TITULO_AVISO", "avisar_medida_invalida"]
