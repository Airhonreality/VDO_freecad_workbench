# =====================================================================
# universal_inspector.py
# Inspector Universal Reactivo Consolidado — Sistema VDO (FreeCAD).
#
# Panel unificado permanente lateral con:
# 1. Micro-Header editable de alta densidad:
#    📐 [ W ] x [ H ] x [ D ] mm | Espesor: [ E ] mm
# 2. Visor 2D frontal en elevación completa (CocoPreview2D)
# 3. QSplitter horizontal inferior que aloja:
#    - Izquierda: QTreeWidget Maestro unificado (Chasis, Piezas, Vanos e Insertos)
#    - Derecha: QStackedWidget reactivo (Páginas Chasis, Vano, Pieza y Cierre)
#
# Sincronización bidireccional total entre 3D, 2D, Árbol y Páginas.
# =====================================================================

import json
import logging

import FreeCAD as App

from freecad.vdo.core.view_base import _es_coco, _es_panel
from freecad.vdo.qt_compat import QtCore, QtGui, QtWidgets
from freecad.vdo.ui import tema_estilos
from freecad.vdo.ui.inspector_acciones import AccionesInspectorMixin, _objeto_vivo
from freecad.vdo.ui.inspector_arbol import ArbolInspectorMixin
from freecad.vdo.ui.inspector_cabecera import _BreadcrumbBar, _MicroHeaderWidget
from freecad.vdo.ui.inspector_pagina_pieza import PaginaPieza
from freecad.vdo.ui.inspector_pagina_vano import PaginaVano
from freecad.vdo.ui.inspector_paginas import PAGE_CHASIS, PaginaChasis, PaginaCierre, _float_seguro
from freecad.vdo.ui.selection_bridge import VDOSelectionBridge
from freecad.vdo.ui.task_base import marcar_formulario_vdo

_LOG = logging.getLogger(__name__)

try:
    import FreeCADGui as Gui
except ImportError as exc:  # pragma: no cover
    _LOG.debug("universal_inspector: Gui no disponible: %s", exc)
    Gui = None

try:
    from freecad.vdo.ui.coco_preview2d import CocoPreview2D
except ImportError as exc:  # pragma: no cover
    _LOG.debug("universal_inspector: CocoPreview2D no disponible: %s", exc)
    CocoPreview2D = None

try:
    from freecad.vdo.core.layout_matriz import Layout
    from freecad.vdo.core.layout_modelo import cavidad_interior
    from freecad.vdo.core.layout_resolucion import resolve_layout
except ImportError as exc:  # pragma: no cover
    _LOG.debug("universal_inspector: Layout no disponible: %s", exc)
    Layout = None
    resolve_layout = None
    cavidad_interior = None

# Propiedades del COCO que la cabecera y la vista derivan del modelo.
_DIMENSIONES_COCO = ("Ancho", "Alto", "FondoModulo", "Espesor")


class _VigiaDimensiones:
    """Observador de documento de FreeCAD: avisa de cambios de propiedad y de borrados.

    Sin el aviso de propiedad el inspector guardaba una copia de las medidas tomada al
    seleccionar el COCO, y no se enteraba de los cambios de otro escritor (BUG-03). Sin el aviso
    de borrado seguía mostrando un objeto que ya no existe (R15-05). El aviso llega para cualquier
    propiedad; el inspector decide si afecta a lo que muestra (R28-03).
    """

    def __init__(self, al_cambiar, al_borrar=None):
        self._al_cambiar = al_cambiar
        self._al_borrar = al_borrar
        self._registrado = False

    def attach(self):
        if not self._registrado:
            App.addDocumentObserver(self)
            self._registrado = True

    def detach(self):
        if self._registrado:
            App.removeDocumentObserver(self)
            self._registrado = False

    def slotChangedObject(self, obj, prop):
        self._al_cambiar(obj, prop)

    def slotDeletedObject(self, obj):
        if self._al_borrar is not None:
            self._al_borrar(obj)


class VDOUniversalInspectorWidget(ArbolInspectorMixin, AccionesInspectorMixin, QtWidgets.QWidget):
    """
    Inspector universal lateral reactivo para el Sistema VDO.
    Unifica en un solo panel permanente:
    - Micro-Header editable
    - Visor 2D frontal (CocoPreview2D)
    - Árbol Maestro Izquierdo (QTreeWidget)
    - Stack Contextual Derecho (Chasis, Vano, Pieza, Cierre)
    """
    sigNivelCambiado = QtCore.Signal(int, str)  # (page_index, target_type)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("VDOUniversalInspector")
        self.setMinimumWidth(320)

        self._puente = None
        self._obj_actual = None
        self._tipo_actual = VDOSelectionBridge.TARGET_UNKNOWN

        self._resolved_layout = None
        self._piezas_calculadas = []

        self._construir_ui()
        # Regla de rueda de los controles del inspector (R21-02): la misma que la de los paneles.
        marcar_formulario_vdo(self)
        self._inicializar_puente()
        self._inicializar_vigia_modelo()
        self._inicializar_suscripcion_creacion()
    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _construir_ui(self):
        root = self._crear_raiz()
        self._crear_cabecera(root)
        self._crear_preview(root)
        self._crear_splitter()
        self._crear_arbol_maestro()
        self._crear_stack()
        # Proporción inicial del splitter (130px árbol : 230px stack)
        self.splitter.setSizes([130, 230])
        root.addWidget(self.splitter, 1)

        # Iniciar en nivel Chasis
        self._ir_a_nivel(PAGE_CHASIS, VDOSelectionBridge.TARGET_UNKNOWN)

    def _crear_raiz(self):
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        return root

    def _crear_cabecera(self, root):
        # 1. Breadcrumbs
        self.breadcrumbs = _BreadcrumbBar(self)
        self.breadcrumbs.sigNivelClickeado.connect(self._on_breadcrumb_clicked)
        root.addWidget(self.breadcrumbs)

        # 2. Micro-Header editable
        self.micro_header = _MicroHeaderWidget(self)
        self.micro_header.sigDimensionesCambiadas.connect(self._on_dimensiones_header_cambiadas)
        root.addWidget(self.micro_header)

    def _crear_preview(self, root):
        # 3. Visor 2D (CocoPreview2D)
        self.preview = None
        if CocoPreview2D is not None:
            self.preview = CocoPreview2D(self)
            self.preview.setMinimumHeight(150)
            self.preview.setMaximumHeight(210)
            self.preview.cellClicked.connect(self._on_preview_cell_clicked)
            self.preview.panelClicked.connect(self._on_preview_panel_clicked)
            self.preview.reengroseClicked.connect(self._on_preview_reengrose_clicked)
            root.addWidget(self.preview)

    def _crear_splitter(self):
        # 4. QSplitter Horizontal Inferior
        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal, self)
        self.splitter.setChildrenCollapsible(False)
        tema_estilos.aplicar_estilo(self.splitter, tema_estilos.ESTILO_SPLITTER)

    def _crear_arbol_maestro(self):
        # Panel Izquierdo: QTreeWidget Maestro
        self.master_tree = QtWidgets.QTreeWidget(self.splitter)
        self.master_tree.setHeaderHidden(True)
        self.master_tree.setIndentation(12)
        self.master_tree.setUniformRowHeights(True)
        self.master_tree.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        tema_estilos.aplicar_estilo(self.master_tree, tema_estilos.ESTILO_ARBOL_MAESTRO)
        self.master_tree.itemClicked.connect(self._on_tree_item_clicked)
        self.splitter.addWidget(self.master_tree)

    def _crear_stack(self):
        # Panel Derecho: QStackedWidget con las 4 páginas
        self.stack = QtWidgets.QStackedWidget(self.splitter)

        self.pagina_chasis = PaginaChasis()
        self.pagina_vano = PaginaVano()
        self.pagina_pieza = PaginaPieza()
        self.pagina_cierre = PaginaCierre()

        # Conectar cambios de vano para actualizar preview
        self.pagina_vano.sigHabitanteCambiado.connect(self._on_habitante_vano_cambiado)

        self.stack.addWidget(self.pagina_chasis)   # 0
        self.stack.addWidget(self.pagina_vano)     # 1
        self.stack.addWidget(self.pagina_pieza)    # 2
        self.stack.addWidget(self.pagina_cierre)   # 3

        self.splitter.addWidget(self.stack)

    # ------------------------------------------------------------------
    # Sincronización del Árbol Maestro y Preview 2D
    # ------------------------------------------------------------------
    def cargar_coco(self, obj):
        """Carga y sincroniza el COCO completo en Preview 2D, Árbol y Chasis."""
        self._obj_actual = obj
        alto = _float_seguro(getattr(obj, "Alto", None), 720.0)
        ancho = _float_seguro(getattr(obj, "Ancho", None), 600.0)
        fondo = _float_seguro(getattr(obj, "FondoModulo", None), 580.0)
        espesor = _float_seguro(getattr(obj, "Espesor", None), 18.0)

        # 1. Actualizar Micro-Header
        self.micro_header.cargar_dimensiones(ancho, alto, fondo, espesor)

        # 2. Cargar página Chasis
        self.pagina_chasis.cargar_coco(obj)

        # 3. Resolver Layout y calcular piezas
        self._actualizar_vista_completa()

    def _cargar_cabecera_panel(self, obj):
        """Cabecera de un PANEL: sus medidas propias y de solo lectura (no son del COCO)."""
        self.micro_header.cargar_panel(
            _float_seguro(getattr(obj, "Ancho", None)),
            _float_seguro(getattr(obj, "Largo", None)),
            _float_seguro(getattr(obj, "Espesor", None)),
            getattr(obj, "VDO_Orientacion", "horizontal"))

    def mostrar_objeto(self, obj):
        """Muestra `obj` como objeto de trabajo, con la misma regla que una selección.

        Lo llama la tarea que abre su panel sobre `obj` (creación de módulo). El objeto
        nuevo no está seleccionado: sin este aviso la cabecera seguiría en el anterior.
        """
        tipo = self._puente.classify_object(obj)
        self._on_selection_changed(obj, tipo)

    def _actualizar_vista_completa(self):
        """Recalcula layout, actualiza CocoPreview2D y regenera el QTreeWidget Maestro."""
        obj = self._obj_actual
        alto = _float_seguro(getattr(obj, "Alto", None), 720.0)
        ancho = _float_seguro(getattr(obj, "Ancho", None), 600.0)
        fondo = _float_seguro(getattr(obj, "FondoModulo", None), 580.0)
        espesor = _float_seguro(getattr(obj, "Espesor", None), 18.0)
        layout = self._leer_layout(obj)
        reengroses = self._leer_reengroses(obj)
        contenido_por_celda = self._leer_contenido(obj)
        resolved = self._resolver_layout(layout, alto, ancho, espesor, reengroses)
        self._resolved_layout = resolved
        piezas = self._piezas_estructura(alto, ancho, fondo, espesor)
        piezas = self._agregar_divisiones(piezas, resolved, fondo, espesor)
        self._piezas_calculadas = piezas
        self._actualizar_preview(resolved, ancho, alto, piezas, fondo, reengroses)
        # 5. Regenerar Árbol Maestro
        self._regenerar_arbol_maestro(obj, piezas, resolved, contenido_por_celda)

    def _leer_layout(self, obj):
        texto_div = getattr(obj, "VDO_Divisiones", "") or ""
        layout = Layout.loads(texto_div) if Layout is not None else None
        return layout

    def _leer_reengroses(self, obj):
        return self._leer_dict_json(obj, "VDO_Reengrose_JSON", "reengroses no leidos")

    def _leer_contenido(self, obj):
        return self._leer_dict_json(obj, "VDO_Contenido_JSON", "contenido por celda no leido")

    @staticmethod
    def _leer_dict_json(obj, atributo, aviso):
        """Lee un atributo JSON de `obj` como dict; ante error avisa con `aviso` y devuelve {}."""
        texto = getattr(obj, atributo, "{}") or "{}"
        try:
            return json.loads(texto) if isinstance(texto, str) else dict(texto)
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] universal_inspector: {aviso}, usa vacio: {exc}\n")
            return {}

    def _resolver_layout(self, layout, alto, ancho, espesor, reengroses):
        resolved = None
        if layout is not None and resolve_layout is not None and cavidad_interior is not None:
            cavidad = cavidad_interior(alto, ancho, espesor)
            resolved = resolve_layout(
                layout,
                max(0.0, cavidad["ancho"]),
                max(0.0, cavidad["alto"]),
                espesor,
                reengroses=reengroses
            )
        return resolved

    def _piezas_estructura(self, alto, ancho, fondo, espesor):
        # Calcular lista de piezas físicas
        cav_w = (ancho - 2.0 * espesor) if ancho > 2.0 * espesor else ancho
        (alto - 2.0 * espesor) if alto > 2.0 * espesor else alto

        piezas = [
            {
                "key": "base",
                "nombre": "Base",
                "largo": ancho,
                "ancho": fondo,
                "espesor": espesor,
                "caja": {"x": 0.0, "y": 0.0, "z": 0.0, "w": cav_w, "h": fondo, "d": espesor},
                "cantos": {"norte": "RIG", "sur": "FX", "este": "FX", "oeste": "FX"},
            },
            {
                "key": "techo",
                "nombre": "Tapa / Techo",
                "largo": ancho,
                "ancho": fondo,
                "espesor": espesor,
                "caja": {"x": 0.0, "y": 0.0, "z": max(0.0, alto - espesor), "w": cav_w, "h": fondo, "d": espesor},
                "cantos": {"norte": "RIG", "sur": "FX", "este": "FX", "oeste": "FX"},
            },
            {
                "key": "lat_izq",
                "nombre": "Lateral Izquierdo",
                "largo": alto,
                "ancho": fondo,
                "espesor": espesor,
                "caja": {"x": 0.0, "y": 0.0, "z": 0.0, "w": espesor, "h": fondo, "d": alto},
                "cantos": {"norte": "RIG", "sur": "RIG", "este": "FX", "oeste": "FX"},
            },
            {
                "key": "lat_der",
                "nombre": "Lateral Derecho",
                "largo": alto,
                "ancho": fondo,
                "espesor": espesor,
                "caja": {"x": max(0.0, ancho - espesor), "y": 0.0, "z": 0.0, "w": espesor, "h": fondo, "d": alto},
                "cantos": {"norte": "RIG", "sur": "RIG", "este": "FX", "oeste": "FX"},
            },
        ]
        return piezas

    def _agregar_divisiones(self, piezas, resolved, fondo, espesor):
        # Agregar divisiones de layout si existen
        if resolved is not None:
            for idx, p in enumerate(resolved.pieces):
                piezas.append({
                    "key": f"div_{p.axis.lower()}_{idx}",
                    "nombre": f"{'Repisa' if p.axis == 'Y' else 'Montante'} {idx + 1}",
                    "largo": p.w if p.axis == 'Y' else p.h,
                    "ancho": fondo,
                    "espesor": espesor,
                    "caja": {"x": p.x, "y": 0.0, "z": p.z, "w": p.w, "h": fondo, "d": p.h},
                    "cantos": {"norte": "FX", "sur": "FX", "este": "FX", "oeste": "FX"},
                })
        return piezas

    def _actualizar_preview(self, resolved, ancho, alto, piezas, fondo, reengroses):
        # 4. Actualizar Visor 2D (CocoPreview2D)
        if self.preview is not None and resolved is not None:
            try:
                self.preview.set_layout(
                    resolved,
                    outer_w=ancho,
                    outer_h=alto,
                    entities=piezas,
                    fondo=fondo,
                    reengroses=reengroses,
                )
            except Exception:
                App.Console.PrintWarning(
                    "[VDO] No se pudo actualizar el visor 2D")

    # ------------------------------------------------------------------
    # API pública y Ciclo de Vida
    # ------------------------------------------------------------------
    def pagina_actual(self):
        return self.stack.currentIndex() if self.stack is not None else -1
    def tipo_actual(self):
        return self._tipo_actual
    def puente(self):
        return self._puente
    def _inicializar_vigia_modelo(self):
        """La vista sigue las medidas del COCO aunque las cambie otro escritor (BUG-03)."""
        self._vigia = _VigiaDimensiones(self._on_dimension_cambiada, self._on_objeto_borrado)
        self._vigia.attach()
        # Si el widget se destruye sin pasar por closeEvent, también se desregistra.
        self.destroyed.connect(lambda *_: self._vigia.detach())

    def _inicializar_suscripcion_creacion(self):
        """El objeto de trabajo que publica el flujo de creación (creacion.py) pasa a mostrarse."""
        from freecad.vdo.creacion import suscribir_objeto_trabajo
        suscribir_objeto_trabajo(self._on_objeto_trabajo)
        self.destroyed.connect(lambda *_: self._cancelar_suscripcion_creacion())

    def _cancelar_suscripcion_creacion(self):
        from freecad.vdo.creacion import cancelar_suscripcion_objeto_trabajo
        cancelar_suscripcion_objeto_trabajo(self._on_objeto_trabajo)

    def _on_objeto_trabajo(self, obj):
        # Un fallo al mostrar no debe interrumpir la creación del módulo.
        try:
            self.mostrar_objeto(obj)
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] Inspector: no se pudo mostrar el objeto de trabajo: {exc}\n")

    def _on_objeto_borrado(self, obj):
        """Si se borra el objeto que el inspector muestra, el inspector se vacía (R15-05)."""
        actual = self._obj_actual
        if actual is None:
            return
        if not _objeto_vivo(actual) or _es_el_mismo_objeto(obj, actual):
            self.vaciar()

    def vaciar(self):
        """Deja el inspector sin objeto: cabecera, visor, árbol y chasis quedan en blanco."""
        self._obj_actual = None
        self._resolved_layout = None
        self._piezas_calculadas = []
        self.micro_header.vaciar()
        if self.preview is not None:
            self.preview.limpiar()
        self.master_tree.blockSignals(True)
        self.master_tree.clear()
        self.master_tree.blockSignals(False)
        self.pagina_chasis.vaciar()
        self._ir_a_nivel(PAGE_CHASIS, VDOSelectionBridge.TARGET_UNKNOWN)

    def _on_dimension_cambiada(self, obj, prop=None):
        """Cambio de propiedad de un objeto (una sola regla de refresco, R28-03).

        Un PANEL recarga su cabecera ante cualquier propiedad: sus medidas y su orientación son de
        solo lectura en la cabecera. Un COCO recarga sus medidas y su vista ante una dimensión de
        `_DIMENSIONES_COCO`. `prop` None es una llamada directa sin propiedad concreta.
        """
        actual = self._obj_actual
        if actual is None or not _objeto_vivo(actual) or not _objeto_vivo(obj):
            return
        if obj.Name != actual.Name or obj.Document.Name != actual.Document.Name:
            return
        if _es_panel(actual):
            self._cargar_cabecera_panel(actual)
            self.pagina_pieza.cargar_panel(actual)
            return
        # Las medidas de cabecera y vista son las del COCO (D-05).
        if not _es_coco(actual):
            return
        if prop is not None and prop not in _DIMENSIONES_COCO:
            return
        self._restaurar_cabecera(actual)
        self._actualizar_vista_completa()

    def cerrar_inspector(self):
        """Limpieza: desregistra el observer de FreeCAD sin fugas."""
        self._vigia.detach()
        self._cancelar_suscripcion_creacion()
        try:
            if self._puente is not None:
                self._puente.detach()
                self._puente = None
        except Exception:
            App.Console.PrintWarning(
                "[VDO] No se pudo desregistrar el observer de selección")
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cerrar_inspector()
    def closeEvent(self, event):
        self.cerrar_inspector()
        super().closeEvent(event)


def _es_el_mismo_objeto(obj, actual):
    """True si ``obj`` es el mismo objeto de documento que ``actual`` (por documento y nombre)."""
    try:
        return obj.Document.Name == actual.Document.Name and obj.Name == actual.Name
    except ReferenceError:
        return False


__all__ = [
    "VDOUniversalInspectorWidget",
]
