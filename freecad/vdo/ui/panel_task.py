# =====================================================================
# panel_task.py
# Panel de configuración del módulo Panel VDO (orientación, cantos y pose).
# Los campos se describen en datos/formularios.py (M6, MN-08, D-71).
# =====================================================================

import FreeCAD as App

from freecad.vdo.cad.colocacion import aplicar_rotacion
from freecad.vdo.cad.documento import recalcular_activo
from freecad.vdo.cad.panel import (
    add_fresado_props,
    add_reengrose_props,
    leer_fresado,
    medidas_resueltas,
)
from freecad.vdo.cad.propiedades import add_common_props
from freecad.vdo.cad.transaccion import foto_propiedades, restaurar_propiedades
from freecad.vdo.core import reengrose_geometria as VDO_RE_GEOMETRIA
from freecad.vdo.core import reengrose_modelo as VDO_RE_MODELO
from freecad.vdo.core import reengrose_modificador as VDO_RE_MODIFICADOR
from freecad.vdo.core.errores import ParametroInvalido
from freecad.vdo.core.module_props import ANCLAJE_DEFAULT
from freecad.vdo.core.panel_core import validar_fresado
from freecad.vdo.datos.formularios import PANEL_GRUPOS_ANTES, PANEL_GRUPOS_DESPUES
from freecad.vdo.datos.valores import MELAMINA_ESTANDAR
from freecad.vdo.qt_compat import QtWidgets
from freecad.vdo.ui.form_builder import FormBuilder
from freecad.vdo.ui.task_base import VDOTransactionMixin, cerrar_dialogo

DIRECCIONES_CANTO = ("Norte", "Sur", "Este", "Oeste")


class PanelTaskPanel(VDOTransactionMixin):
    """Configuración de un panel VDO (orientación, cantos y pose)."""

    def __init__(self, obj=None, on_accept=None, on_cancel=None,
                 auto_transaction=True):
        self._init_panel_vdo(obj, on_accept, on_cancel, auto_transaction,
                             "Editar panel VDO",
                             (add_reengrose_props, add_fresado_props, add_common_props))

    def _crear_widget(self):
        widget = QtWidgets.QWidget()
        main_layout = QtWidgets.QVBoxLayout(widget)

        self._form_builder = FormBuilder(widget)
        for titulo, filas in PANEL_GRUPOS_ANTES:
            self._form_builder.construir_grupo(main_layout, titulo, filas)

        main_layout.addWidget(self._crear_grupo_reengrose())

        for titulo, filas in PANEL_GRUPOS_DESPUES:
            self._form_builder.construir_grupo(main_layout, titulo, filas)
        main_layout.addStretch()

        self._crear_botonera_vdo(
            main_layout,
            "Guarda los cambios en el panel y recalcula la geometría.",
            "Cierra sin aplicar los cambios.")
        self._enlazar_widgets()
        self.re_editor.changed.connect(self._on_reengrose_modo_changed)
        return widget

    def _enlazar_widgets(self):
        """Nombres cortos de los widgets del formulario, usados por la carga y la escritura."""
        fb = self._form_builder
        self.edit_etiqueta = fb.widget("etiqueta")
        self.combo_orientacion = fb.widget("orientacion")
        self.edit_material = fb.widget("material")
        self.combo_modo = fb.widget("modo")
        self.spin_largo = fb.widget("largo")
        self.spin_ancho = fb.widget("ancho")
        self.spin_espesor = fb.widget("espesor")
        self.spin_surcos = fb.widget("surcos")
        self.spin_surco_ancho = fb.widget("surco_ancho")
        self.spin_surco_profundidad = fb.widget("surco_profundidad")
        self.combo_cantos = {
            d: fb.widget(f"canto_{d.lower()}") for d in DIRECCIONES_CANTO}
        self.spin_rotacion = fb.widget("rotacion")
        self.combo_anclaje = fb.widget("anclaje")

    def _crear_grupo_reengrose(self):
        from freecad.vdo.ui.reengrose_ui import ReengroseBorderEditor
        self.re_editor = ReengroseBorderEditor()
        self.chk_reengrose = self.re_editor.chk_activo
        self.spin_re_ancho = self.re_editor.spin_ancho
        self.spin_re_espesor = self.re_editor.spin_espesor
        self.combo_re_cara = self.re_editor.combo_cara
        self.combo_re_modo = self.re_editor.combo_fabricacion
        self.combo_re_politica = self.re_editor.combo_choque
        self.combo_re_prioridad = self.re_editor.combo_esquinas
        self.combo_re_esquinas = self.re_editor.combo_esquinas
        self.combo_re_choque = self.re_editor.combo_choque
        self.spin_re_offset = self.re_editor.spin_offset
        self.chk_re_uniforme = self.re_editor.chk_uniforme
        self.btn_all = self.re_editor.btn_all
        self.btn_borde = self.re_editor.btn_borde
        self.btn_borde_frente = self.re_editor.btn_borde["frente"]
        self.btn_borde_fondo = self.re_editor.btn_borde["fondo"]
        self.btn_borde_izquierda = self.re_editor.btn_borde["izquierda"]
        self.btn_borde_derecha = self.re_editor.btn_borde["derecha"]
        self.spin_re_ancho_borde = self.re_editor.spin_ancho_borde
        self.spin_re_offset_borde = self.re_editor.spin_offset_borde
        self.lbl_re_resumen = self.re_editor.lbl_resumen
        self.chk_sync_esquinas = self.re_editor.chk_sync_esquinas
        self.combo_esquina = self.re_editor.combo_esquina
        self.preview_reengrose = self.re_editor.preview

        # Controles legacy ocultos para compatibilidad de API.
        self.combo_re_orientacion = QtWidgets.QComboBox()
        self.combo_re_orientacion.addItem("Paralela", "paralela")
        self.combo_re_orientacion.addItem("Transversal", "transversal")
        self.combo_re_alineacion = QtWidgets.QComboBox()
        self.combo_re_alineacion.addItem("Frente", "frente")
        self.combo_re_alineacion.addItem("Centrado", "centrado")
        self.combo_re_alineacion.addItem("Fondo", "fondo")
        self.combo_re_alcance = QtWidgets.QComboBox()
        self.combo_re_alcance.addItem("Parcial", "parcial")
        self.combo_re_alcance.addItem("Total", "total")
        return self.re_editor

    def _tiene_expresiones(self, obj):
        try:
            return bool(dict(obj.ExpressionEngine or []).get("Largo"))
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] panel_task: comprobacion de expresiones fallida, devuelve True: {exc}\n")
            return True

    def _cargar_valores(self, obj):
        self.edit_etiqueta.setText(getattr(obj, "VDO_Etiqueta", ""))
        self.edit_material.setText(
            getattr(obj, "VDO_Material_Ref", MELAMINA_ESTANDAR))
        idx = self.combo_orientacion.findText(
            getattr(obj, "VDO_Orientacion", "horizontal"))
        if idx >= 0:
            self.combo_orientacion.setCurrentIndex(idx)

        for direccion in DIRECCIONES_CANTO:
            valor = getattr(obj, f"VDO_Canto_{direccion}", "FX")
            idx = self.combo_cantos[direccion].findText(valor)
            if idx >= 0:
                self.combo_cantos[direccion].setCurrentIndex(idx)

        self.spin_rotacion.setValue(
            float(getattr(obj, "VDO_RotacionZ", 0.0)))
        anclaje = getattr(obj, "VDO_Anclaje", ANCLAJE_DEFAULT)
        for i in range(self.combo_anclaje.count()):
            if self.combo_anclaje.itemData(i) == anclaje:
                self.combo_anclaje.setCurrentIndex(i)
                break

        usar_expr = self._tiene_expresiones(obj)
        self.combo_modo.setCurrentIndex(1 if usar_expr else 0)
        if usar_expr:
            expr_engine = dict(obj.ExpressionEngine or [])
            self.spin_largo.setText(expr_engine.get("Largo", ""))
            self.spin_ancho.setText(expr_engine.get("Ancho", ""))
            self.spin_espesor.setText(expr_engine.get("Espesor", ""))
        else:
            self.spin_largo.setValue(float(getattr(obj, "Largo", 0.0)))
            self.spin_ancho.setValue(float(getattr(obj, "Ancho", 0.0)))
            self.spin_espesor.setValue(float(getattr(obj, "Espesor", 0.0)))

        # Estado de partida de las medidas: _aplicar_medidas no escribe un campo que el
        # usuario no ha tocado (así una fórmula no tocada no se borra al aceptar).
        self._modo_inicial = self.combo_modo.currentIndex()
        self._textos_iniciales = {prop: campo.text() for prop, campo in self._campos_medidas()}

        surcos, ancho_surco, profundidad = leer_fresado(obj)
        self.spin_surcos.setValue(surcos)
        self.spin_surco_ancho.setValue(ancho_surco)
        self.spin_surco_profundidad.setValue(profundidad)

        self._cargar_reengrose(obj)

    def _campos_medidas(self):
        return (("Largo", self.spin_largo),
                ("Ancho", self.spin_ancho),
                ("Espesor", self.spin_espesor))

    def _leer_reengrose(self):
        return self.re_editor.leer_modificador()

    def _on_reengrose_modo_changed(self, *args):
        self.re_editor._actualizar_estado()

    def _cargar_reengrose(self, obj):
        mod = VDO_RE_MODIFICADOR.desde_objeto(obj)
        self.re_editor.cargar(mod)
        self.re_editor._actualizar_estado()

    def _aplicar_datos_basicos(self):
        self._form_builder.interpretar_texto()
        for spin in (self.spin_re_ancho, self.spin_re_espesor):
            spin.interpretText()

        self.obj.VDO_Etiqueta = self.edit_etiqueta.text().strip()
        self.obj.VDO_Orientacion = self.combo_orientacion.currentText()
        self.obj.VDO_Material_Ref = self.edit_material.text().strip()

        for direccion in DIRECCIONES_CANTO:
            self.obj.__setattr__(
                f"VDO_Canto_{direccion}",
                self.combo_cantos[direccion].currentText())

    def _aplicar_medidas(self):
        modo = self.combo_modo.currentIndex()
        for prop, campo in self._campos_medidas():
            # Campo sin tocar y en el mismo modo: su fórmula o su valor quedan como están.
            if modo == self._modo_inicial and campo.text() == self._textos_iniciales[prop]:
                continue
            if modo == 1:
                self.obj.setExpression(prop, campo.value())
            else:
                try:
                    self.obj.clearExpression(prop)
                except Exception:
                    App.Console.PrintWarning(
                        f"[VDO] No se pudo limpiar expresión de {prop}")
                setattr(self.obj, prop, campo.value_float())

    def _aplicar_anclaje_rotacion(self):
        anclaje = self.combo_anclaje.currentData()
        if anclaje:
            self.obj.VDO_Anclaje = anclaje
        aplicar_rotacion(self.obj, self.spin_rotacion.value())

    def _aplicar_fresado(self):
        """Valida el fresado con las medidas que resuelve el motor y lo escribe. False si no cabe."""
        medidas = medidas_resueltas(self.obj)
        try:
            surcos, ancho_surco, profundidad = validar_fresado(
                self.spin_surcos.value(), self.spin_surco_ancho.value(),
                self.spin_surco_profundidad.value(), medidas["ancho"], medidas["espesor"])
        except ParametroInvalido as exc:
            QtWidgets.QMessageBox.warning(self.form, "Fresado de surcos", exc.mensaje)
            return False
        self.obj.VDO_Fresado_Surcos = surcos
        self.obj.VDO_Fresado_AnchoSurco = ancho_surco
        self.obj.VDO_Fresado_Profundidad = profundidad
        return True

    def _calcular_reengrose(self, mod):
        """Calcula la geometría del reengrose con las medidas que resuelve el modelo."""
        try:
            VDO_RE_GEOMETRIA.calcular_geometria_reengrose({
                "nombre": self.obj.Label,
                **medidas_resueltas(self.obj),
            }, mod)
            return True
        except VDO_RE_MODELO.ReengroseError as exc:
            QtWidgets.QMessageBox.warning(
                self.form, "Reengrose / Pacha", str(exc))
            return False

    def _escribir_panel(self):
        self._aplicar_datos_basicos()
        self._aplicar_medidas()
        if not self._aplicar_fresado():
            return False
        mod_reengrose = self._leer_reengrose()
        if mod_reengrose.activo and not self._calcular_reengrose(mod_reengrose):
            return False
        VDO_RE_MODIFICADOR.aplicar_a_objeto(self.obj, mod_reengrose)
        self._aplicar_anclaje_rotacion()
        recalcular_activo()
        return True

    def _transaccion_panel(self):
        foto = foto_propiedades(self.obj)
        try:
            self._vdo_begin()
            if not self._escribir_panel():
                self._vdo_cerrar("abort")
                restaurar_propiedades(self.obj, foto)
                return False
            self._vdo_cerrar("commit")
            self._vdo_aceptado = True
            self._vdo_call_accept()
            return True
        except Exception as exc:
            self._vdo_cerrar("abort")
            restaurar_propiedades(self.obj, foto)
            App.Console.PrintError(
                f"[VDO] Error aceptando panel: {exc}\n")
            import traceback
            App.Console.PrintError(traceback.format_exc())
            return False

    def accept(self):
        if not self.obj:
            return True
        return self._transaccion_panel()
