# =====================================================================
# qt.py
# Controles Qt con entrada decimal independiente del locale.
# Acepta tanto "850.5" como "850,5" aunque el sistema use coma.
# =====================================================================

import logging

from freecad.vdo.qt_compat import QtCore, QtGui, QtWidgets
from freecad.vdo.ui import tema_estilos

_LOG = logging.getLogger(__name__)

QDOUBLESPINBOX_BASE = getattr(QtWidgets, "QDoubleSpinBox", getattr(QtGui, "QDoubleSpinBox", None))


def seleccionar_por_dato(combo, valor):
    """Selecciona en `combo` el item cuyo userData es `valor`; sin efecto si no existe."""
    idx = combo.findData(valor)
    if idx >= 0:
        combo.setCurrentIndex(idx)


def crear_botonera_cancelar_aceptar(layout, texto_cancelar, al_cancelar,
                                    texto_aceptar, estilo_aceptar, al_aceptar):
    """Añade a `layout` una fila [Cancelar, Aceptar]; el botón de aceptar lleva `estilo_aceptar`."""
    btn_layout = QtWidgets.QHBoxLayout()
    btn_cancelar = QtWidgets.QPushButton(texto_cancelar)
    btn_cancelar.clicked.connect(al_cancelar)
    btn_layout.addWidget(btn_cancelar)

    btn_aceptar = QtWidgets.QPushButton(texto_aceptar)
    tema_estilos.aplicar_estilo(btn_aceptar, estilo_aceptar)
    btn_aceptar.clicked.connect(al_aceptar)
    btn_layout.addWidget(btn_aceptar)

    layout.addLayout(btn_layout)


def confirmar_al_terminar(spin):
    """Regla única de las medidas: el valor se aplica al confirmar, no en cada tecla (D-41).

    Con keyboardTracking desactivado, valueChanged solo se emite al confirmar el campo (Return,
    Tab o salir del campo). Un texto intermedio (2, 20 al teclear 200) no llega a la aplicación.
    La usan los constructores VDO y los del builder de formularios: un solo sitio para la regla.
    """
    spin.setKeyboardTracking(False)
    return spin


class _MarcaNoNumericaMixin:
    """Medidas (QA-D05): el texto no numérico queda marcado en vez de filtrarse.

    Solo actúa si `marcar_no_numerico` está activo (ver `marcar_medida`).
    """

    def _iniciar_marca(self):
        self.marcar_no_numerico = False
        self.nombre_medida = ""
        self._texto_no_numerico = None
        # textEdited solo se emite con entrada del usuario (no con el setText que
        # Qt usa al restaurar el valor tras Enter), por eso la marca se lleva ahí.
        self.lineEdit().textEdited.connect(self._al_editar_texto)

    def setValue(self, valor):
        self._texto_no_numerico = None
        super().setValue(valor)

    def _al_editar_texto(self, texto):
        if not self.marcar_no_numerico:
            return
        limpio = self._numero(texto)
        self._texto_no_numerico = limpio if _no_numerico(limpio) else None

    def texto_no_numerico(self):
        """Texto escrito que no es un número (solo medidas marcadas), o None."""
        return self._texto_no_numerico

    def descartar_texto_no_numerico(self):
        """Devuelve el campo al valor del objeto y limpia la marca."""
        self._texto_no_numerico = None
        self.lineEdit().setText(self.textFromValue(self.value()))

    def _numero(self, texto):
        limpio = str(texto).replace(",", ".")
        for extra in (self.suffix(), self.prefix()):
            if extra:
                limpio = limpio.replace(extra, "")
        return limpio.strip()


def _no_numerico(limpio):
    """True si el texto (sin sufijo) no está vacío y no es un número."""
    if not limpio:
        return False
    try:
        float(limpio)
    except ValueError:
        return True
    return False


class VDO_DoubleSpinBox(_MarcaNoNumericaMixin, QDOUBLESPINBOX_BASE):
    """QDoubleSpinBox que acepta punto/coma y cualquier nº de decimales."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLocale(QtCore.QLocale.c())
        self._iniciar_marca()
        confirmar_al_terminar(self)

    def validate(self, texto, posicion):
        limpio = self._numero(texto)
        if limpio in ("", "-", "+", "."):
            return (QtGui.QValidator.Intermediate, texto, posicion)
        try:
            float(limpio)
            return (QtGui.QValidator.Acceptable, texto, posicion)
        except ValueError as exc:
            _LOG.debug("qt: texto no valido en validador: %s", exc)
            if self.marcar_no_numerico:
                return (QtGui.QValidator.Intermediate, texto, posicion)
            return (QtGui.QValidator.Invalid, texto, posicion)

    def valueFromText(self, texto):
        try:
            return float(self._numero(texto))
        except ValueError as exc:
            _LOG.debug("qt: texto no convertible en valueFromText: %s", exc)
            return super().valueFromText(self._numero(texto))

    def fixup(self, texto):
        return self._numero(texto)


class VDO_SpinBox(_MarcaNoNumericaMixin, QtWidgets.QSpinBox):
    """QSpinBox (entero) de medidas: el texto no numérico se marca (QA-D05)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._iniciar_marca()
        confirmar_al_terminar(self)

    def validate(self, texto, posicion):
        if self.marcar_no_numerico and _no_numerico(self._numero(texto)):
            return (QtGui.QValidator.Intermediate, texto, posicion)
        return super().validate(texto, posicion)


def marcar_medida(spin, nombre):
    """Marca un VDO_DoubleSpinBox de medida: 'nombre' aparece en el aviso (QA-D05)."""
    spin.marcar_no_numerico = True
    spin.nombre_medida = nombre


def aviso_no_numerico(spin):
    """Mensaje de aviso si 'spin' tiene texto no numérico, o None."""
    texto = getattr(spin, "texto_no_numerico", lambda: None)()
    if texto is None:
        return None
    return f"{spin.nombre_medida} debe ser un número (has escrito {texto})."


# ----------------------------------------------------------------------
# Input de expresión nativa de FreeCAD (reemplaza al QDoubleSpinBox "tonto")
# ----------------------------------------------------------------------
class VDO_ExpressionInput(QtWidgets.QWidget):
    """QLineEdit con botón f(x) para expresiones nativas de FreeCAD.

    Acepta tanto números puros ("850.5") como expresiones algebraicas
    ("= Params.Largo / 2", "COCO_4C.Width - 36 mm"). No bloquea nunca el
    input: el usuario elige entre modo directo y modo fórmula.
    """

    def __init__(self, parent=None, numeric_only=False):
        super().__init__(parent)
        self._numeric_only = numeric_only

        lay = QtWidgets.QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)

        self.edit = QtWidgets.QLineEdit()
        self.edit.setPlaceholderText(
            "0.0" if numeric_only else "= Params.Largo / 2")
        self.edit.setToolTip(
            "Valor numérico o expresión nativa de FreeCAD. "
            "Pulsa fx para editar la fórmula.")
        lay.addWidget(self.edit, 1)

        self.btn_fx = QtWidgets.QToolButton()
        self.btn_fx.setText("fx")
        self.btn_fx.setToolTip(
            "Editar expresión nativa de FreeCAD (enlaza cualquier propiedad del proyecto).")
        self.btn_fx.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_fx.clicked.connect(self._on_fx_clicked)
        lay.addWidget(self.btn_fx)

    def _on_fx_clicked(self):
        self.edit.setFocus()

    def setText(self, texto):
        self.edit.setText(str(texto or ""))

    def text(self):
        return self.edit.text().strip()

    def setValue(self, valor):
        self.edit.setText(str(valor))

    def value(self):
        return self.text()

    def value_float(self, default=0.0):
        try:
            limpio = self.value().replace(",", ".")
            return float(limpio)
        except (TypeError, ValueError) as exc:
            _LOG.debug("qt: valor no convertible, usa default: %s", exc)
            return default

    def setEnabled(self, enabled):
        self.edit.setEnabled(enabled)
        self.btn_fx.setEnabled(enabled)

    def isEnabled(self):
        return self.edit.isEnabled()

    def setReadOnly(self, ro):
        self.edit.setReadOnly(ro)
