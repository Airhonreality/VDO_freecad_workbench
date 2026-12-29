"""Cabecera del inspector: migas de pan y micro-cabecera de dimensiones."""

from freecad.vdo.core.panel_core import ROTULO_ANCHO, rotulo_largo
from freecad.vdo.core.simbolos import SIMBOLO_MULTIPLICAR, SIMBOLO_SEPARADOR
from freecad.vdo.datos.formularios import CABECERA_MEDIDES
from freecad.vdo.qt_compat import QtCore, QtGui, QtWidgets
from freecad.vdo.ui import tema_estilos
from freecad.vdo.ui.avisos import avisar_medida_invalida
from freecad.vdo.ui.form_builder import FormBuilder
from freecad.vdo.ui.inspector_paginas import PAGE_CHASIS, PAGE_CIERRE, PAGE_PIEZA, PAGE_VANO
from freecad.vdo.ui.qt import VDO_DoubleSpinBox, aviso_no_numerico, marcar_medida
from freecad.vdo.ui.selection_bridge import VDOSelectionBridge

# tipo de destino -> (ruta del breadcrumb, clave activa)
_RUTA_BREADCRUMB_DEFECTO = ((("Mueble", "mueble"),), "mueble")
_RUTA_BREADCRUMB_POR_TARGET = {
    VDOSelectionBridge.TARGET_COCO: (
        (("Mueble", "mueble"), ("Chasis L2", "chasis")), "chasis"),
    getattr(VDOSelectionBridge, "TARGET_VANO", "VANO"): (
        (("Mueble", "mueble"), ("Vano L0", "vano")), "vano"),
    "VANO": (
        (("Mueble", "mueble"), ("Vano L0", "vano")), "vano"),
    VDOSelectionBridge.TARGET_PANEL: (
        (("Mueble", "mueble"), ("Pieza L1", "pieza")), "pieza"),
    VDOSelectionBridge.TARGET_CAJON: (
        (("Mueble", "mueble"), ("Cierre / Herraje", "cierre")), "cierre"),
    VDOSelectionBridge.TARGET_PUERTA: (
        (("Mueble", "mueble"), ("Cierre / Herraje", "cierre")), "cierre"),
    VDOSelectionBridge.TARGET_ZOCALO: (
        (("Mueble", "mueble"), ("Cierre / Herraje", "cierre")), "cierre"),
}
# clave del breadcrumb -> (pagina, tipo de destino) para _ir_a_nivel
_CLAVE_BREADCRUMB_A_NIVEL = {
    "mueble": (PAGE_CHASIS, VDOSelectionBridge.TARGET_COCO),
    "chasis": (PAGE_CHASIS, VDOSelectionBridge.TARGET_COCO),
    "vano": (PAGE_VANO, getattr(VDOSelectionBridge, "TARGET_VANO", "VANO")),
    "pieza": (PAGE_PIEZA, VDOSelectionBridge.TARGET_PANEL),
    "cierre": (PAGE_CIERRE, VDOSelectionBridge.TARGET_CAJON),
}


# ----------------------------------------------------------------------
# Barra de Migas de Pan (Breadcrumbs)
# ----------------------------------------------------------------------
# Ancho fijo de los campos de medida de COCO (ley de CABECERA_MEDIDES).
_ANCHO_MEDIDA_COCO = CABECERA_MEDIDES[0]["ancho_fijo"]


def _ancho_para_texto(spin, texto):
    """Ancho en píxeles para que `texto` quepa en el campo, sin bajar del de COCO."""
    return max(_ANCHO_MEDIDA_COCO, spin.fontMetrics().horizontalAdvance(texto) + 18)


class _BreadcrumbBar(QtWidgets.QWidget):
    """Barra superior con eslabones interactivos para regresar a un nivel."""

    sigNivelClickeado = QtCore.Signal(str)  # emite el nombre del nivel

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("VDOBreadcrumbBar")
        self.setFixedHeight(30)
        self._niveles = []
        self._nivel_activo = None

        self.layout = QtWidgets.QHBoxLayout(self)
        self.layout.setContentsMargins(8, 2, 8, 2)
        self.layout.setSpacing(4)

        self.lbl_inicio = QtWidgets.QLabel("🏠 Mueble")
        self.lbl_inicio.setObjectName("lblBreadcrumbRoot")
        self.lbl_inicio.setCursor(QtCore.Qt.PointingHandCursor)
        tema_estilos.aplicar_estilo(self.lbl_inicio, tema_estilos.ESTILO_BREADCRUMB_RAIZ)
        self.lbl_inicio.mousePressEvent = lambda _e: self.sigNivelClickeado.emit("mueble")
        self.layout.addWidget(self.lbl_inicio)

        self.layout.addStretch()

    def set_ruta(self, niveles, activo=None):
        """niveles: lista de (label, clave). Activo: clave del nivel actual."""
        while self.layout.count() > 2:
            item = self.layout.takeAt(1)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        self._niveles = list(niveles)
        self._nivel_activo = activo

        for label, clave in niveles:
            sep = QtWidgets.QLabel(f" {SIMBOLO_SEPARADOR} ")
            tema_estilos.aplicar_estilo(sep, tema_estilos.ESTILO_SEPARADOR)
            self.layout.insertWidget(self.layout.count() - 1, sep)

            lbl = QtWidgets.QLabel(label)
            lbl.setObjectName(f"lblBreadcrumb_{clave}")
            lbl.setCursor(QtCore.Qt.PointingHandCursor)
            activo_es = (clave == activo)
            tema_estilos.aplicar_estilo(lbl, tema_estilos.estilo_breadcrumb(clave, activo_es))
            lbl.mousePressEvent = (
                lambda _e, c=clave: self.sigNivelClickeado.emit(c))
            self.layout.insertWidget(self.layout.count() - 1, lbl)


# ----------------------------------------------------------------------
# Micro-Header Editable de Alta Densidad
# ----------------------------------------------------------------------
class _MicroHeaderWidget(QtWidgets.QFrame):
    """
    Micro-Header editable de una sola línea según la Ley de Tufte:
    📐 [ 600 W ] x [ 720 H ] x [ 580 D ] mm  |  Esp: [ 18 ] mm
    """

    sigDimensionesCambiadas = QtCore.Signal(float, float, float, float)  # (w, h, d, e)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._estilizar()
        layout = self._crear_layout()
        self._crear_icono(layout)
        self._crear_medidas(layout)
        self._crear_espesor(layout)
        layout.addStretch()
        self._conectar_senales()

    def _estilizar(self):
        self.setObjectName("VDOMicroHeader")
        self.setFixedHeight(30)
        tema_estilos.aplicar_estilo(self, tema_estilos.ESTILO_MICRO_HEADER)

    def _crear_layout(self):
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 2)
        layout.setSpacing(4)
        return layout

    def _crear_icono(self, layout):
        icon_lbl = QtWidgets.QLabel("📐")
        tema_estilos.aplicar_estilo(icon_lbl, tema_estilos.ESTILO_TEXTO_11PX)
        layout.addWidget(icon_lbl)

    def _crear_medidas(self, layout):
        builder = FormBuilder(self)
        builder.construir_fila(layout, CABECERA_MEDIDES, separador=str(SIMBOLO_MULTIPLICAR))
        self.spin_w = builder.widget("ancho")
        self.spin_h = builder.widget("alto")
        self.spin_d = builder.widget("fondo")
        # Sufijos de COCO (W, H, D): el panel los cambia por rótulos y los restaura después.
        self._sufijos_coco = tuple(
            spin.suffix() for spin in (self.spin_w, self.spin_h, self.spin_d))
        marcar_medida(self.spin_w, "Ancho")
        marcar_medida(self.spin_h, "Alto")
        marcar_medida(self.spin_d, "Fondo")

    def _crear_espesor(self, layout):
        lbl_sep = QtWidgets.QLabel("mm │ Esp:")
        layout.addWidget(lbl_sep)

        # Espesor (E)
        self.spin_e = VDO_DoubleSpinBox()
        self.spin_e.setDecimals(1)
        # Límite inferior abierto (D-05): la validación en core decide el aviso.
        self.spin_e.setRange(-100.0, 100.0)
        self.spin_e.setValue(18.0)
        self.spin_e.setSuffix(" mm")
        self.spin_e.setFixedWidth(60)
        marcar_medida(self.spin_e, "Espesor")
        layout.addWidget(self.spin_e)

    def _conectar_senales(self):
        self._bloqueo_signals = False
        self.spin_w.editingFinished.connect(self._on_edited)
        self.spin_h.editingFinished.connect(self._on_edited)
        self.spin_d.editingFinished.connect(self._on_edited)
        self.spin_e.editingFinished.connect(self._on_edited)

    def cargar_dimensiones(self, w, h, d, e):
        """Medidas de un COCO: las cuatro son editables."""
        self._fijar_rotulos_coco()
        self._fijar_editable(True)
        for spin in (self.spin_w, self.spin_h, self.spin_d, self.spin_e):
            spin.setSpecialValueText("")
        self._bloqueo_signals = True
        if w is not None and w > 0:
            self.spin_w.setValue(float(w))
        if h is not None and h > 0:
            self.spin_h.setValue(float(h))
        if d is not None and d > 0:
            self.spin_d.setValue(float(d))
        if e is not None and e > 0:
            self.spin_e.setValue(float(e))
        self._bloqueo_signals = False

    def cargar_panel(self, ancho, largo, espesor, orientacion):
        """Medidas de un PANEL con los nombres de su orientación (R30-02, D-35).

        La barra usa los mismos rótulos que el bloque "Pieza / Tablero": Ancho, y Largo (o Alto
        en vertical). El campo de la izquierda es Ancho y el de la derecha, Largo o Alto.
        Espesor va en su campo. D no aplica y se muestra vacío.

        Solo lectura: escribir en esta cabecera cambiaría las medidas de un COCO.
        """
        self._bloqueo_signals = True
        self._fijar_rotulos_panel(ROTULO_ANCHO, rotulo_largo(orientacion))
        self.spin_w.setValue(float(ancho))
        self.spin_h.setValue(float(largo))
        # El valor mínimo de D representa "no aplica": se muestra como vacío, no como número.
        self.spin_d.setSpecialValueText("—")
        self.spin_d.setValue(self.spin_d.minimum())
        self.spin_e.setValue(float(espesor))
        self._bloqueo_signals = False
        self._fijar_editable(False)

    def _fijar_rotulos_panel(self, rotulo_w, rotulo_h):
        """El nombre de la medida va delante del valor, y el ancho del campo se ajusta a él."""
        for spin, rotulo in ((self.spin_w, rotulo_w), (self.spin_h, rotulo_h)):
            spin.setPrefix(f"{rotulo} ")
            spin.setSuffix("")
            spin.setFixedWidth(_ancho_para_texto(spin, f"{rotulo} 0000.0"))

    def _fijar_rotulos_coco(self):
        """Vuelve a las letras W, H y D de la cabecera de COCO."""
        for spin, sufijo in zip((self.spin_w, self.spin_h, self.spin_d), self._sufijos_coco):
            spin.setPrefix("")
            spin.setSuffix(sufijo)
            spin.setFixedWidth(_ANCHO_MEDIDA_COCO)

    def vaciar(self):
        """Sin objeto: las cuatro medidas quedan en su mínimo, que se ve como "—", y no editables."""
        self._bloqueo_signals = True
        for spin in (self.spin_w, self.spin_h, self.spin_d, self.spin_e):
            spin.setSpecialValueText("—")
            spin.setValue(spin.minimum())
        self._bloqueo_signals = False
        self._fijar_editable(False)

    def _fijar_editable(self, editable):
        for spin in (self.spin_w, self.spin_h, self.spin_d, self.spin_e):
            spin.setEnabled(editable)

    def _on_edited(self):
        if self._bloqueo_signals:
            return
        for spin in (self.spin_w, self.spin_h, self.spin_d, self.spin_e):
            aviso = aviso_no_numerico(spin)
            if aviso is not None:
                spin.descartar_texto_no_numerico()
                avisar_medida_invalida(self, aviso)
                return
        w = float(self.spin_w.value())
        h = float(self.spin_h.value())
        d = float(self.spin_d.value())
        e = float(self.spin_e.value())
        self.sigDimensionesCambiadas.emit(w, h, d, e)
