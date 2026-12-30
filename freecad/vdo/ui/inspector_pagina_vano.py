"""Pagina de vano del inspector: luz neta y dock de habitantes."""

from freecad.vdo.core import hardware_hub as HH
from freecad.vdo.core.layout_modelo import AXIS_X, LayoutError
from freecad.vdo.core.layout_posiciones import validar_texto_posiciones
from freecad.vdo.core.simbolos import SIMBOLO_MULTIPLICAR
from freecad.vdo.datos.formularios import BOTON_APLICAR_SUBDIVISION, PANEL_SUBDIVISION
from freecad.vdo.datos.valores import BLUM_TANDEM, OCULTA
from freecad.vdo.qt_compat import QtCore, QtGui, QtWidgets
from freecad.vdo.ui import tema_estilos
from freecad.vdo.ui.avisos import avisar_medida_invalida
from freecad.vdo.ui.form_builder import FormBuilder
from freecad.vdo.ui.inspector_paginas import _float_seguro, _PaginaBase
from freecad.vdo.ui.task_base import ajustar_al_ancho_del_dock, marcar_formulario_vdo


# Valores por defecto del panel Subdiv, del formulario (un único origen).
_DEFECTO_SUBDIVISION = {espec["clave"]: espec.get("valor_defecto") for _etq, espec in PANEL_SUBDIVISION}

# ----------------------------------------------------------------------
# PÁGINA 1: VANO L0 (Luz Neta y Dock Táctil de Habitantes)
# ----------------------------------------------------------------------
class PaginaVano(_PaginaBase):
    """Nivel Vano Libre (L0): Luz neta y Dock táctil de habitantes."""

    sigHabitanteCambiado = QtCore.Signal(str, dict)  # (tipo_habitante, configuracion)

    def __init__(self, parent=None):
        super().__init__("Vano Libre / Cavidad Útil (L0)", parent)
        self._obj_actual = None
        self._luz = {"w": 564.0, "h": 280.0, "d": 550.0}
        self._celda_actual = "(x1, y1)"
        self._celda_id = None  # id de la celda: es lo que viaja en el habitante (persistido)
        # Medidas del vano cargado (alto nominal y espesor de balda), para validar Posiciones (D-47b).
        self._alto_nominal = None
        self._espesor = None

        # Etiquetas retrocompatibles de datos
        self.lbl_luz_w = self._add_dato("Luz neta W", "—")
        self.lbl_luz_h = self._add_dato("Luz neta H", "—")
        self.lbl_luz_d = self._add_dato("Luz neta D", "—")
        self.lbl_subdiv = self._add_dato("Subdivisión", "—")

        self._crear_banner_luz()
        self._crear_dock_habitantes()
        self._crear_stack_dock()
        # Ancho del dock y desplazamiento: las mismas reglas que los paneles de tarea (B35-05, D-53).
        ajustar_al_ancho_del_dock(self.contenido)
        marcar_formulario_vdo(self.contenido)

    def _crear_banner_luz(self):
        # -------------------------------------------------------------
        # Banner de Luz Libre Real
        # -------------------------------------------------------------
        self.banner_luz = QtWidgets.QFrame()
        tema_estilos.aplicar_estilo(self.banner_luz, tema_estilos.ESTILO_BANNER_LUZ)
        lay_b = QtWidgets.QHBoxLayout(self.banner_luz)
        lay_b.setContentsMargins(6, 3, 6, 3)

        self.lbl_luz_banner = QtWidgets.QLabel(f"📐 <b>LUZ LIBRE NETA:</b> 564 {SIMBOLO_MULTIPLICAR} 280 {SIMBOLO_MULTIPLICAR} 550 mm")
        tema_estilos.aplicar_estilo(self.lbl_luz_banner, tema_estilos.ESTILO_LUZ_10PX)
        lay_b.addWidget(self.lbl_luz_banner)
        self.contenedor_datos.addWidget(self.banner_luz)

    def _crear_dock_habitantes(self):
        # -------------------------------------------------------------
        # Dock Táctil de Habitantes (4 Acciones)
        # -------------------------------------------------------------
        lbl_dock = QtWidgets.QLabel("HABITANTE DEL VANO:")
        tema_estilos.aplicar_estilo(lbl_dock, tema_estilos.ESTILO_TITULO_DOCK)
        self.contenedor_datos.addWidget(lbl_dock)

        fila_dock = QtWidgets.QHBoxLayout()
        fila_dock.setSpacing(3)

        self.btn_dock = {}
        habitantes_spec = [
            ("subdividir", "➗ Subdiv", "Subdividir el vano con vdo_layout"),
            ("cajon", "🗄 Cajón", "Insertar torre de cajones y rieles"),
            ("puerta", "🚪 Puerta", "Insertar puerta batiente, basculante o corrediza"),
            ("vacio", "🔲 Vacío", "Restaurar vano libre sin insertos"),
        ]
        for key, text, tip in habitantes_spec:
            btn = QtWidgets.QPushButton(text)
            btn.setCheckable(True)
            btn.setToolTip(tip)
            btn.setFixedHeight(26)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            tema_estilos.aplicar_estilo(btn, tema_estilos.ESTILO_BOTON_VANO)
            btn.clicked.connect(lambda _, k=key: self._on_dock_clicked(k))
            fila_dock.addWidget(btn)
            self.btn_dock[key] = btn

        self.btn_dock["vacio"].setChecked(True)
        self.contenedor_datos.addLayout(fila_dock)

    def _crear_stack_dock(self):
        # -------------------------------------------------------------
        # Sub-paneles Contextuales del Dock
        # -------------------------------------------------------------
        self.stack_dock = QtWidgets.QStackedWidget()
        tema_estilos.aplicar_estilo(self.stack_dock, tema_estilos.ESTILO_FONDO_DOCK)
        self._crear_panel_subdivision()
        self._crear_panel_cajon()
        self._crear_panel_puerta()
        self._crear_panel_vacio()

        self.stack_dock.setCurrentIndex(3)
        self.contenedor_datos.addWidget(self.stack_dock)

    def _crear_panel_subdivision(self):
        # 0. Subdividir
        panel_subdiv = QtWidgets.QWidget()
        lay_sub = QtWidgets.QVBoxLayout(panel_subdiv)
        lay_sub.setContentsMargins(6, 6, 6, 6)
        lay_sub.setSpacing(4)

        builder = FormBuilder(self)
        builder.construir_filas_verticales(lay_sub, PANEL_SUBDIVISION)
        self.combo_eje = builder.widget("eje")
        self.spin_n_partes = builder.widget("n_partes")
        self.combo_dist = builder.widget("modo")
        self.edit_posiciones = builder.widget("posiciones")
        btn_ap_sub = builder.construir_suelto(lay_sub, BOTON_APLICAR_SUBDIVISION)
        btn_ap_sub.clicked.connect(self._aplicar_subdivision)
        self.stack_dock.addWidget(panel_subdiv)

    def _crear_panel_insercion(self, filas, texto_hub, texto_boton, al_pulsar):
        """Panel del dock con filas [(etiqueta, widget)], línea de hub y botón de insertar.

        Devuelve la etiqueta de hub para que el catálogo la actualice.
        """
        panel = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(panel)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(4)
        for etiqueta, widget in filas:
            fila = QtWidgets.QHBoxLayout()
            fila.addWidget(QtWidgets.QLabel(etiqueta))
            fila.addWidget(widget, 1)
            lay.addLayout(fila)

        lbl_hub = QtWidgets.QLabel(texto_hub)
        tema_estilos.aplicar_estilo(lbl_hub, tema_estilos.ESTILO_HUB_9PX)
        lay.addWidget(lbl_hub)

        btn_ap = QtWidgets.QPushButton(texto_boton)
        tema_estilos.aplicar_estilo(btn_ap, tema_estilos.ESTILO_BOTON_ACENTO_10PX)
        btn_ap.clicked.connect(al_pulsar)
        lay.addWidget(btn_ap)
        self.stack_dock.addWidget(panel)
        return lbl_hub

    def _crear_panel_cajon(self):
        # 1. Cajón
        self.spin_cajones = QtWidgets.QSpinBox()
        self.spin_cajones.setRange(1, 4)
        self.spin_cajones.setValue(1)
        self.combo_corredera = QtWidgets.QComboBox()
        self.combo_corredera.addItems(["Oculta Blum Tandem", "Telescópica 45mm"])
        self.combo_agarre_caj = QtWidgets.QComboBox()
        self.combo_agarre_caj.addItems(["Tirador", "Perfil Gola", "Chaflán 45°"])
        self.lbl_cajon_hub = self._crear_panel_insercion(
            [("Cajones:", self.spin_cajones),
             ("Corredera:", self.combo_corredera),
             ("Frente:", self.combo_agarre_caj)],
            "SKU: BLUM-TANDEM · Blum · $12.50 USD",
            "🗄 Insertar Cajón", self._aplicar_cajon)

    def _crear_panel_puerta(self):
        # 2. Puerta
        self.combo_sistema_pue = QtWidgets.QComboBox()
        self.combo_sistema_pue.addItems(["Batiente (Cazoleta 35mm)", "Basculante (Pistón)", "Corrediza (Ducasse)"])
        self.combo_sentido_pue = QtWidgets.QComboBox()
        self.combo_sentido_pue.addItems(["Izquierda", "Derecha", "Doble Hoja"])
        self.combo_agarre_pue = QtWidgets.QComboBox()
        self.combo_agarre_pue.addItems(["Tirador", "Perfil Gola", "Bisel 45°", "Push-to-open"])
        self.lbl_puerta_hub = self._crear_panel_insercion(
            [("Sistema:", self.combo_sistema_pue),
             ("Sentido:", self.combo_sentido_pue),
             ("Agarre:", self.combo_agarre_pue)],
            "Bisagras Cazoleta 35mm Cierre Suave (Parche)",
            "🚪 Insertar Puerta", self._aplicar_puerta)

    def _crear_panel_vacio(self):
        # 3. Vacío
        panel_vacio = QtWidgets.QWidget()
        lay_vac = QtWidgets.QVBoxLayout(panel_vacio)
        lay_vac.setContentsMargins(6, 6, 6, 6)
        lbl_v = QtWidgets.QLabel("🔲 Vano libre de almacenamiento útil")
        tema_estilos.aplicar_estilo(lbl_v, tema_estilos.ESTILO_ATENUADO_9PX)
        lay_vac.addWidget(lbl_v)
        btn_ap_vac = QtWidgets.QPushButton("Restaurar Vacío")
        tema_estilos.aplicar_estilo(btn_ap_vac, tema_estilos.ESTILO_BOTON_VACIO)
        btn_ap_vac.clicked.connect(self._aplicar_vacio)
        lay_vac.addWidget(btn_ap_vac)
        self.stack_dock.addWidget(panel_vacio)


    def _seleccionar_dock(self, habitante):
        """Muestra el sub-panel de `habitante` sin emitir señales."""
        for k, btn in self.btn_dock.items():
            btn.blockSignals(True)
            btn.setChecked(k == habitante)
            btn.blockSignals(False)

        idx = {"subdividir": 0, "cajon": 1, "puerta": 2, "vacio": 3}.get(habitante, 3)
        self.stack_dock.setCurrentIndex(idx)

    def _on_dock_clicked(self, habitante):
        # D-45 y D-46: cualquier botón del dock solo muestra su panel. La acción sobre el vano
        # la emite el botón Aplicar del panel (_aplicar_subdivision, _aplicar_cajon,
        # _aplicar_puerta, _aplicar_vacio). Aquí no se emite nada.
        self._seleccionar_dock(habitante)

        if habitante == "puerta":
            h = HH.resolve_hinge("parche")
            if h:
                self.lbl_puerta_hub.setText(f"{h.get('nombre')} · ${h.get('precio_unitario', 0.0):.2f} {h.get('moneda', 'USD')}")
        elif habitante == "cajon":
            s = HH.resolve_drawer_slide(OCULTA, BLUM_TANDEM)
            if s:
                self.lbl_cajon_hub.setText(f"{s.get('nombre')} · ${s.get('precio_unitario', 0.0):.2f} {s.get('moneda', 'USD')}")

    def _aplicar_subdivision(self):
        # Aplicar subdivisión es una intención de subdividir: el dock pasa a ese modo
        # antes de leer la configuración (si estaba en "Vacío", `eje` no existía: QA-D17).
        self._seleccionar_dock("subdividir")
        cfg = self.get_habitante_config()
        n_tramos = cfg["n_partes"]
        if cfg["modo"] == "posiciones" and self._alto_nominal is not None and self._espesor is not None:
            # D-47b: un texto inválido no aplica nada. Se valida con la regla única de
            # core/layout_posiciones antes de emitir, y la fila solo cambia si se aplica.
            try:
                n_tramos = len(validar_texto_posiciones(
                    cfg["posiciones_texto"], self._alto_nominal, self._espesor)) + 1
            except LayoutError as exc:
                avisar_medida_invalida(self, str(exc))
                return
        self.lbl_subdiv.setText(f"{cfg['eje']} {SIMBOLO_MULTIPLICAR} {n_tramos}")
        self.sigHabitanteCambiado.emit("subdividir", cfg)

    def _aplicar_cajon(self):
        self._seleccionar_dock("cajon")  # D-46: el tipo lo fija el panel, no el botón marcado
        cfg = self.get_habitante_config()
        self.lbl_subdiv.setText(f"Cajón ({cfg['n_cajones']}x)")
        self.sigHabitanteCambiado.emit("cajon", cfg)

    def _aplicar_puerta(self):
        self._seleccionar_dock("puerta")  # D-46: igual que el cajón
        cfg = self.get_habitante_config()
        self.lbl_subdiv.setText(f"Puerta ({cfg['sistema']})")
        self.sigHabitanteCambiado.emit("puerta", cfg)

    def _aplicar_vacio(self):
        self.lbl_subdiv.setText("Libre")
        self.sigHabitanteCambiado.emit("vacio", {"tipo": "vacio", "celda": self._celda_id})

    def get_habitante_config(self):
        act = "vacio"
        for k, b in self.btn_dock.items():
            if b.isChecked():
                act = k
                break
        if act == "subdividir":
            texto_modo = self.combo_dist.currentText()
            if "Posiciones" in texto_modo:
                modo = "posiciones"
            else:
                modo = "equitativo" if "Equitativo" in texto_modo else "fijo"
            return {
                "tipo": "subdividir",
                "celda": self._celda_id,
                "eje": "X" if "Vertical" in self.combo_eje.currentText() else "Y",
                "n_partes": self.spin_n_partes.value(),
                "modo": modo,
                "posiciones_texto": self.edit_posiciones.text(),
            }
        elif act == "cajon":
            return {
                "tipo": "cajon",
                "celda": self._celda_id,
                "n_cajones": self.spin_cajones.value(),
                "corredera": self.combo_corredera.currentText(),
                "agarre": self.combo_agarre_caj.currentText()
            }
        elif act == "puerta":
            return {
                "tipo": "puerta",
                "celda": self._celda_id,
                "sistema": self.combo_sistema_pue.currentText(),
                "sentido": self.combo_sentido_pue.currentText(),
                "agarre": self.combo_agarre_pue.currentText()
            }
        return {"tipo": "vacio", "celda": self._celda_id}

    def cargar_vano(self, obj):
        """Carga medidas de vano desde un objeto FreeCAD o dict."""
        self._obj_actual = obj
        w = _float_seguro(getattr(obj, "LuzLibreX", getattr(obj, "w", 564.0)), 564.0)
        h = _float_seguro(getattr(obj, "LuzLibreY", getattr(obj, "h", 280.0)), 280.0)
        d = _float_seguro(getattr(obj, "LuzLibreZ", getattr(obj, "d", 550.0)), 550.0)

        self._luz = {"w": w, "h": h, "d": d}
        self.lbl_luz_w.setText(f"{w:.1f} mm")
        self.lbl_luz_h.setText(f"{h:.1f} mm")
        self.lbl_luz_d.setText(f"{d:.1f} mm")
        self.lbl_luz_banner.setText(f"📐 <b>LUZ LIBRE NETA:</b> {w:.1f} {SIMBOLO_MULTIPLICAR} {h:.1f} {SIMBOLO_MULTIPLICAR} {d:.1f} mm")

    def cargar_vano_cell(self, cell, fondo=550.0, espesor=None):
        """Carga medidas desde una ResolvedCell de vdo_layout.

        ``espesor`` es el de las baldas del COCO. Con él, Aplicar valida Posiciones antes de emitir.
        """
        if hasattr(cell, "label"):
            self._celda_actual = cell.label
            self._celda_id = getattr(cell, "id", None)
        alto_nominal = getattr(cell, "nominal_h", None)
        self._alto_nominal = None if alto_nominal is None else float(alto_nominal)
        self._espesor = None if espesor is None else float(espesor)
        w = float(getattr(cell, "w", 564.0))
        h = float(getattr(cell, "h", 280.0))
        d = float(fondo)

        self._luz = {"w": w, "h": h, "d": d}
        self.lbl_luz_w.setText(f"{w:.1f} mm")
        self.lbl_luz_h.setText(f"{h:.1f} mm")
        self.lbl_luz_d.setText(f"{d:.1f} mm")
        self.lbl_luz_banner.setText(f"📐 <b>LUZ {self._celda_actual}:</b> {w:.1f} {SIMBOLO_MULTIPLICAR} {h:.1f} {SIMBOLO_MULTIPLICAR} {d:.1f} mm")
        self._cargar_estado_subdivision(cell)

    def _indice_modo(self, texto):
        return next(i for i in range(self.combo_dist.count())
                    if texto in self.combo_dist.itemText(i))

    def _cargar_estado_subdivision(self, celda):
        """Pone el panel Subdiv con el estado del vano seleccionado (B35-03, D-47b).

        La fuente es la celda de la matriz, la misma que lee Aplicar. Un vano sin subdividir muestra
        el modo por defecto del formulario y la fila "—": no conserva lo del vano anterior.
        """
        matriz = getattr(celda, "cell", None)
        eje = getattr(matriz, "axis", None)
        hijos = list(getattr(celda, "children", None) or [])
        if eje is None or not hijos:
            self.combo_eje.setCurrentIndex(0)
            self.spin_n_partes.setValue(_DEFECTO_SUBDIVISION["n_partes"])
            self.combo_dist.setCurrentIndex(self._indice_modo("Equitativo"))
            self.edit_posiciones.setText(_DEFECTO_SUBDIVISION["posiciones"])
            self.lbl_subdiv.setText("—")
            return
        posiciones = getattr(matriz, "posiciones", None)
        self.combo_eje.setCurrentIndex(1 if eje == AXIS_X else 0)
        self.spin_n_partes.setValue(len(hijos))
        if posiciones:
            self.combo_dist.setCurrentIndex(self._indice_modo("Posiciones"))
            self.edit_posiciones.setText("; ".join(f"{p:g}" for p in posiciones))
        else:
            self.combo_dist.setCurrentIndex(self._indice_modo("Equitativo"))
            self.edit_posiciones.setText("")
        self.lbl_subdiv.setText(f"{eje} {SIMBOLO_MULTIPLICAR} {len(hijos)}")
