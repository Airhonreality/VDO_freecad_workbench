# =====================================================================
# task_base.py
# Utilidades comunes para Task Panels VDO.
# - Gestión de transacciones con propiedad explícita.
# - Callbacks on_accept / on_cancel para el flujo de creación.
# - Cierre seguro del diálogo.
# =====================================================================

import FreeCAD as App

from freecad.vdo.qt_compat import QtCore, QtWidgets


def cerrar_dialogo():
    """Cierra el Task Panel activo sin asumir que estamos en modo edición."""
    try:
        import FreeCADGui as Gui
        Gui.Control.closeDialog()
    except Exception:
        App.Console.PrintWarning("[VDO] No se pudo cerrar el diálogo activo")


class _ConfirmacionEnterCampo(QtCore.QObject):
    """Enter en un campo numérico o de texto confirma el campo y no llega al contenedor.

    QLineEdit y QAbstractSpinBox confirman su valor con Return (editingFinished) y dejan
    pasar la tecla. Sin este filtro la tecla sube hasta el contenedor (QDialog o TaskView),
    que activa su botón por defecto: Aceptar (BUG-04, D-01). Va en el formulario del panel,
    así que cubre también los campos que se creen después.
    """

    _TECLAS_CONFIRMAR = (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter)

    def eventFilter(self, formulario, evento):
        if evento.type() != QtCore.QEvent.KeyPress:
            return False
        if evento.key() not in self._TECLAS_CONFIRMAR:
            return False
        foco = QtWidgets.QApplication.focusWidget()
        return (isinstance(foco, (QtWidgets.QLineEdit, QtWidgets.QAbstractSpinBox))
                and formulario.isAncestorOf(foco))


# Propiedad que marca la raíz de un formulario VDO (panel o inspector) para la regla de rueda.
_PROPIEDAD_FORMULARIO_VDO = "vdo_formulario"


def _dentro_de_formulario_vdo(widget):
    actual = widget
    while actual is not None:
        if actual.property(_PROPIEDAD_FORMULARIO_VDO):
            return True
        actual = actual.parentWidget()
    return False


class _RuedaSinFoco(QtCore.QObject):
    """La rueda no cambia un desplegable ni un campo numérico de VDO que no tiene foco (R21-02).

    Qt da WheelFocus por defecto a QComboBox y QAbstractSpinBox: la rueda sobre el control lo
    cambia aunque el usuario no lo haya tocado (en una Puerta, PARCHE pasó a EMBEBIDA durante
    un scroll). Un único filtro de aplicación cubre todos los controles dentro de un formulario
    VDO, también los creados después. Los controles ajenos a VDO no se tocan. Al consumir la
    rueda, el control pasa a StrongFocus: solo cambia con foco dado por clic o Tab.
    """

    _CONTROLES = (QtWidgets.QComboBox, QtWidgets.QAbstractSpinBox)

    def eventFilter(self, destino, evento):
        if evento.type() != QtCore.QEvent.Wheel:
            return False
        if not isinstance(destino, self._CONTROLES) or destino.hasFocus():
            return False
        if not _dentro_de_formulario_vdo(destino):
            return False
        destino.setFocusPolicy(QtCore.Qt.StrongFocus)
        return True


_TECLAS_DE_FOCO = (QtCore.Qt.Key_Tab, QtCore.Qt.Key_Backtab)


def _area_de_desplazamiento(widget):
    """Primer QScrollArea que contiene `widget`, o None."""
    actual = widget.parentWidget()
    while actual is not None:
        if isinstance(actual, QtWidgets.QScrollArea):
            return actual
        actual = actual.parentWidget()
    return None


class _FocoSinDesplazamiento(QtCore.QObject):
    """Tab y Shift+Tab no desplazan el área de un formulario VDO (B35-05, D-53).

    Con el contenido más ancho que el área, Qt lleva el área horizontal al campo que recibe el
    foco (ensureWidgetVisible). Esta regla recuerda el desplazamiento horizontal al pulsar Tab y
    lo restaura después del evento. La barra de desplazamiento sigue funcionando: el usuario decide
    cuándo moverse. Un único filtro de aplicación para todos los formularios VDO.
    """

    def eventFilter(self, destino, evento):
        if evento.type() != QtCore.QEvent.KeyPress or evento.key() not in _TECLAS_DE_FOCO:
            return False
        foco = QtWidgets.QApplication.focusWidget()
        if foco is None or not _dentro_de_formulario_vdo(foco):
            return False
        area = _area_de_desplazamiento(foco)
        if area is None:
            return False
        barra = area.horizontalScrollBar()
        valor = barra.value()
        QtCore.QTimer.singleShot(0, lambda: _restaurar_desplazamiento(barra, valor))
        return False


def _restaurar_desplazamiento(barra, valor):
    try:
        barra.setValue(valor)
    except RuntimeError:  # el área se destruyó antes de restaurar
        pass


_REGLA_RUEDA = None
_REGLA_FOCO = None


def marcar_formulario_vdo(formulario):
    """Marca `formulario` como formulario VDO y activa (una vez) las reglas de rueda (R21-02) y foco (B35-05)."""
    global _REGLA_RUEDA, _REGLA_FOCO
    formulario.setProperty(_PROPIEDAD_FORMULARIO_VDO, True)
    if _REGLA_RUEDA is None:
        _REGLA_RUEDA = _RuedaSinFoco()
        QtWidgets.QApplication.instance().installEventFilter(_REGLA_RUEDA)
    if _REGLA_FOCO is None:
        _REGLA_FOCO = _FocoSinDesplazamiento()
        QtWidgets.QApplication.instance().installEventFilter(_REGLA_FOCO)


# Máximo de un widget sin límite de ancho (QWIDGETSIZE_MAX de Qt; PySide no lo exporta).
_ANCHO_SIN_LIMITE = 16777215
# Ancho mínimo de combos y spins de un formulario, en caracteres de la fuente del control.
_CARACTERES_MINIMOS_CONTROL = 4


def ajustar_al_ancho_del_dock(raiz):
    """Hace que el contenido de un formulario VDO quepa en el ancho del dock (B35-05, D-53).

    Regla única para todos los formularios VDO, no por campo. Etiquetas: texto con salto de línea,
    así su mínimo es la palabra más larga. Combos y spins: un mínimo de unos caracteres de la
    fuente, para que se estrechen cuando falta sitio. Los controles con ancho fijo (p. ej. la
    cabecera de medidas) no se tocan. Debe llamarse antes de mostrar el formulario, para que el
    layout no conserve mínimos anteriores.
    """
    for control in raiz.findChildren(QtWidgets.QWidget):
        if isinstance(control, QtWidgets.QLabel):
            control.setWordWrap(True)
        elif isinstance(control, (QtWidgets.QComboBox, QtWidgets.QAbstractSpinBox)):
            if control.maximumWidth() < _ANCHO_SIN_LIMITE:
                continue
            ancho_letra = control.fontMetrics().horizontalAdvance("0")
            control.setMinimumWidth(ancho_letra * _CARACTERES_MINIMOS_CONTROL)


# Acción de cierre -> (método de Document, verbo del aviso de error).
_CIERRE_TRANSACCION = {
    "commit": ("commitTransaction", "confirmar"),
    "abort": ("abortTransaction", "abortar"),
}


class VDOTransactionMixin:
    """Mixin para Task Panels VDO.

    Reglas:
    - `auto_transaction=True`: el panel abre y confirma su propia
      transacción (edición normal).
    - `auto_transaction=False`: la transacción la gestiona un flujo
      externo (creación de módulo). El panel nunca confirma ni aborta.
    """

    def _init_vdo_task(self, on_accept=None, on_cancel=None,
                       auto_transaction=True,
                       transaction_name="Editar módulo VDO"):
        self._vdo_on_accept = on_accept
        self._vdo_on_cancel = on_cancel
        self.auto_transaction = auto_transaction
        self.transaction_name = transaction_name
        self._vdo_tx_open = False

    def _init_panel_vdo(self, obj, on_accept, on_cancel, auto_transaction,
                        transaction_name, propiedades=()):
        """Secuencia común de arranque de los task panels de módulo."""
        self.obj = obj
        self._vdo_aceptado = False
        self._init_vdo_task(
            on_accept=on_accept,
            on_cancel=on_cancel,
            auto_transaction=auto_transaction,
            transaction_name=transaction_name,
        )
        self.form = self._crear_widget()
        self._reglas_de_campos(self.form)
        if obj:
            for anadir_propiedades in propiedades:
                anadir_propiedades(obj)
            self._cargar_valores(obj)

    def _reglas_de_campos(self, formulario):
        """Reglas comunes de los campos de un panel: Enter, rueda y ancho del dock (B35-05)."""
        self._filtro_enter = _ConfirmacionEnterCampo(formulario)
        formulario.installEventFilter(self._filtro_enter)
        marcar_formulario_vdo(formulario)
        ajustar_al_ancho_del_dock(formulario)

    def _crear_botonera_vdo(self, main_layout, tip_aceptar=None, tip_cancelar=None):
        """Botonera Aceptar/Cancelar de los task panels; tooltips opcionales."""
        botones = QtWidgets.QDialogButtonBox()
        btn_ok = botones.addButton(
            "Crear y colocar" if not self.auto_transaction else "Aplicar",
            QtWidgets.QDialogButtonBox.AcceptRole)
        btn_cancelar = botones.addButton(
            "Cancelar", QtWidgets.QDialogButtonBox.RejectRole)
        botones.accepted.connect(self._on_ok)
        botones.rejected.connect(self._on_cancel)
        if tip_aceptar is not None:
            btn_ok.setToolTip(tip_aceptar)
        if tip_cancelar is not None:
            btn_cancelar.setToolTip(tip_cancelar)
        main_layout.addWidget(botones)

    # -----------------------------------------------------------------
    # Transacciones
    # -----------------------------------------------------------------
    def _vdo_begin(self):
        if not self.auto_transaction:
            return False
        doc = App.ActiveDocument
        if doc is None:
            return False
        if doc.HasPendingTransaction:
            # No abrimos una transacción si ya hay una ajena en curso.
            self._vdo_tx_open = False
            return False
        try:
            doc.openTransaction(self.transaction_name)
            self._vdo_tx_open = True
            return True
        except Exception as exc:
            App.Console.PrintWarning(
                f"[VDO] No se pudo abrir transacción: {exc}\n")
            self._vdo_tx_open = False
            return False

    def _vdo_cerrar(self, accion):
        """Confirma ("commit") o aborta ("abort") la transacción abierta."""
        if not self.auto_transaction or not self._vdo_tx_open:
            return
        metodo, verbo = _CIERRE_TRANSACCION[accion]
        doc = App.ActiveDocument
        try:
            if doc is not None:
                getattr(doc, metodo)()
        except Exception as exc:
            App.Console.PrintWarning(
                f"[VDO] No se pudo {verbo} transacción: {exc}\n")
        finally:
            self._vdo_tx_open = False

    # -----------------------------------------------------------------
    # Callbacks de flujo
    # -----------------------------------------------------------------
    def _vdo_call_accept(self):
        if self._vdo_on_accept:
            QtCore.QTimer.singleShot(0, self._vdo_on_accept)

    def _vdo_call_cancel(self):
        if self._vdo_on_cancel:
            QtCore.QTimer.singleShot(0, self._vdo_on_cancel)

    # Botones OK / Cancelar comunes a todos los Task Panels VDO.
    def _on_ok(self):
        if self.accept():
            cerrar_dialogo()

    def _on_cancel(self):
        if self.reject():
            cerrar_dialogo()

    # -----------------------------------------------------------------
    # API estándar de Task Panel (compartida por todos los paneles)
    # -----------------------------------------------------------------
    def reject(self):
        """Rechaza cambios: aborta transacción, avisa al flujo y cierra.

        Esc llega aquí aunque el usuario solo quiera cerrar un desplegable abierto (R21-01):
        con un popup de Qt abierto se cierra el popup y no se cancela nada. Devuelve False
        en ese caso para que el panel siga abierto.
        """
        popup = QtWidgets.QApplication.activePopupWidget()
        if popup is not None:
            popup.close()
            return False
        if getattr(self, "_vdo_aceptado", False):
            return True
        self._vdo_cerrar("abort")
        self._vdo_call_cancel()
        return True

    def clicked(self, button):
        """Slot genérico de clic en botones del panel (sin acción por defecto)."""
        pass

    def getStandardButtons(self):
        """Botones estándar del cuadro de diálogo del Task Panel."""
        return QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel

    def helpRequested(self):
        """Solicitud de ayuda (sin acción por defecto)."""
        pass
