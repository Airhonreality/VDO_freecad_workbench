"""Detector de texto recortado en un árbol de widgets Qt (QA visual automático).

Un control recorta su texto cuando el layout le da menos ancho del que pide su
``sizeHint()``. Es el defecto que la revisión visual V1 anotó a mano (títulos de grupo
cortados, botones "70mm mm (ra"). Aquí se mide sin mirar la pantalla.

Limitaciones deliberadas:
  - Solo controles de una línea: QLabel sin ``wordWrap``, QPushButton, QCheckBox.
  - Solo widgets visibles, con tamaño real (> 0). Un widget oculto se ignora.
  - Un widget dentro de un QScrollArea horizontal puede recortar a propósito: se
    excluye si algún ancestro es un QScrollArea.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any

_MARGEN_PX = 2  # tolerancia de redondeo de fuentes


@dataclass(frozen=True)
class Recorte:
    clase: str
    texto: str
    ancho_real: int
    ancho_pedido: int
    ruta: str

    def __str__(self) -> str:
        return (f"{self.clase} «{self.texto}» mide {self.ancho_real}px, "
                f"pide {self.ancho_pedido}px ({self.ruta})")


def _qtw() -> Any:
    for modulo in ("PySide6", "PySide2", "PySide"):
        try:
            return importlib.import_module(modulo + ".QtWidgets")
        except ImportError:
            continue
    raise ImportError("PySide no disponible")


def _ruta(widget: Any) -> str:
    partes = []
    actual = widget
    while actual is not None and len(partes) < 6:
        nombre = actual.objectName() or type(actual).__name__
        partes.append(nombre)
        actual = actual.parentWidget()
    return " > ".join(reversed(partes))


def _dentro_de_scroll(widget: Any, qtw: Any) -> bool:
    actual = widget.parentWidget()
    while actual is not None:
        if isinstance(actual, qtw.QScrollArea):
            return True
        actual = actual.parentWidget()
    return False


def _texto(widget: Any) -> str:
    if hasattr(widget, "text"):
        return str(widget.text())
    return ""


def buscar_recortes(raiz: Any) -> list[Recorte]:
    """Devuelve los controles de una línea cuyo texto no cabe en el ancho asignado.

    ``raiz`` debe estar mostrado (o al menos haberse procesado su layout) para que
    ``width()`` sea el real.
    """
    qtw = _qtw()
    hallazgos: list[Recorte] = []
    tipos = (qtw.QLabel, qtw.QPushButton, qtw.QCheckBox)
    candidatos = [raiz] + raiz.findChildren(qtw.QWidget)
    for w in candidatos:
        if not isinstance(w, tipos) or not w.isVisible():
            continue
        if isinstance(w, qtw.QLabel) and w.wordWrap():
            continue
        ancho = w.width()
        if ancho <= 0 or not _texto(w).strip():
            continue
        pedido = w.sizeHint().width()
        if pedido - ancho <= _MARGEN_PX or _dentro_de_scroll(w, qtw):
            continue
        hallazgos.append(Recorte(type(w).__name__, _texto(w).strip(), ancho, pedido, _ruta(w)))
    return hallazgos
