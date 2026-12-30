# =====================================================================
# coco_unified_task.py
# Task Panel UNIFICADO para COCO: edita TODO (básico + espacios + pose).
# Se abre por clic derecho, doble clic o flujo de creación.
# =====================================================================

import json
import logging

import FreeCAD as App

from freecad.vdo.cad.cascada_borrado import insertos_propios
from freecad.vdo.cad.documento import (
    eliminar_objeto,
    recalcular_activo,
)
from freecad.vdo.cad.insertos_celda import (
    construir_cajones_en_celda,
    construir_puerta_en_celda,
)
from freecad.vdo.cad.propiedades import (
    add_common_props,
    anadir_propiedad_texto,
)
from freecad.vdo.cad.solapes_coco import detectar_solapes_coco
from freecad.vdo.cad.transaccion import foto_propiedades, restaurar_propiedades
from freecad.vdo.core.errores import ParametroInvalido
from freecad.vdo.core.layout_matriz import celda_de_contenido
from freecad.vdo.core.facade_contract import MONTAJE_PARCHE
from freecad.vdo.core.parche_vecinos import CeldaHoja, recortes_parche_vecinos
from freecad.vdo.qt_compat import QtWidgets
from freecad.vdo.ui.avisos import avisar_medida_invalida
from freecad.vdo.ui.coco_unified_celdas import CocoUnifiedCeldasMixin
from freecad.vdo.ui.coco_unified_construccion import (
    CocoUnifiedConstruccionMixin,
)
from freecad.vdo.ui.coco_unified_escritura import CocoUnifiedEscrituraMixin
from freecad.vdo.ui.coco_unified_valores import CocoUnifiedValoresMixin
from freecad.vdo.ui.qt import aviso_no_numerico
from freecad.vdo.ui.task_base import VDOTransactionMixin

_LOG = logging.getLogger(__name__)



def _recortes_parche_vecinos(contenido_tuplas, layout, resolved_map):
    """Recorte (izq, der) en mm de cada puerta Parche, por su vecino Parche de la misma fila.

    Devuelve {id de celda: (recorte_izq, recorte_der)}. El cálculo es puro (core/parche_vecinos);
    aquí solo se junta cada celda hoja con su rectángulo de vano y si su contenido es Parche.
    """
    if layout is None:
        return {}
    ids_parche = set()
    for clave, datos in contenido_tuplas.items():
        cell = celda_de_contenido(layout, clave)
        if cell is None:
            continue
        cfg = datos.get("config", {})
        if (datos.get("tipo") == "puerta"
                and str(cfg.get("tipo_montaje", "Parche")).strip().lower() == MONTAJE_PARCHE):
            ids_parche.add(cell.id)
    celdas = [
        CeldaHoja(id=hoja.id, x=float(hoja.nominal_x), z=float(hoja.nominal_z),
                  w=float(hoja.w), h=float(hoja.h), parche=hoja.id in ids_parche)
        for hoja in resolved_map.values() if not hoja.children
    ]
    return recortes_parche_vecinos(celdas)


def _vista_puerta(obj):
    """ViewProvider de una puerta nueva. Solo con GUI: la escritura del inserto vive en cad/."""
    from freecad.vdo.ui.view_provider_base import ViewProviderPuerta
    ViewProviderPuerta(obj.ViewObject)


def _vista_cajon(obj):
    """ViewProvider de un cajón nuevo. Solo con GUI."""
    from freecad.vdo.ui.view_provider_base import ViewProviderCajon
    ViewProviderCajon(obj.ViewObject)


class CocoUnifiedTaskPanel(
    CocoUnifiedConstruccionMixin,
    CocoUnifiedValoresMixin,
    CocoUnifiedCeldasMixin,
    CocoUnifiedEscrituraMixin,
    VDOTransactionMixin,
):
    """Task Panel UNIFICADO: Medidas + Estructura + Divisiones + Colocación."""

    def __init__(self, obj=None, on_accept=None, on_cancel=None,
                 auto_transaction=True):
        self.obj = obj
        self._vdo_aceptado = False
        self._current_axis = "X"
        self._rows_x = []
        self._rows_y = []
        self._selected_paths = {"X": [], "Y": []}
        self._building = False
        self.spin_dividir = {}
        self.spin_dividir_hijo = {}
        self._init_vdo_task(
            on_accept=on_accept,
            on_cancel=on_cancel,
            auto_transaction=auto_transaction,
            transaction_name="Editar COCO Completo",
        )
        self.form = self._crear_widget()
        self._reglas_de_campos(self.form)
        if obj:
            add_common_props(obj)
            if not hasattr(obj, "VDO_Reengrose_JSON"):
                anadir_propiedad_texto(
                    obj, "VDO_Reengrose_JSON",
                    "Reengrose",
                    "Modificadores de reengrose por pieza (JSON)"
                ).VDO_Reengrose_JSON = "{}"
            if not hasattr(obj, "VDO_Contenido_JSON"):
                anadir_propiedad_texto(
                    obj, "VDO_Contenido_JSON",
                    "Contenido",
                    "Contenido de vanos (puertas, cajones) (JSON)"
                ).VDO_Contenido_JSON = "{}"
            self._cargar_valores(obj)

    def _construir_insertos(self, coco_obj):
        """Crea o actualiza los objetos hijos (puertas, cajones) del COCO.

        Se llama solo al presionar "Aceptar". No muta el documento antes.
        Gestiona huérfanos: elimina los insertos de la cuadrícula (con VDO_Vano_ID) cuyo vano ya
        no tenga contenido. Los insertos del comando no se tocan.
        """
        doc = App.ActiveDocument
        if doc is None:
            return
        contenido_tuplas = self._leer_contenido_tuplas(coco_obj)

        # Resolved map para obtener cotas de celdas
        editor = self.editor_divisiones
        resolved_map = getattr(editor, "_resolved_map", {})
        layout = getattr(editor, "layout", None)

        hijos_nuevos = []
        celdas_procesadas = set()

        self._insertar_hijos_vanos(doc, coco_obj, contenido_tuplas, layout,
                                   resolved_map, celdas_procesadas, hijos_nuevos)

        self._eliminar_huerfanos(doc, coco_obj, hijos_nuevos)
        # La pertenencia la escribe asociar_inserto en cada inserto; los hijos se leen con insertos_propios.


    def _leer_contenido_tuplas(self, coco_obj):
        """Contenido de celdas por id de celda (VDO_Contenido_JSON; migrado al cargar el COCO)."""
        texto = getattr(coco_obj, "VDO_Contenido_JSON", "") or "{}"
        try:
            contenido = json.loads(texto) if isinstance(texto, str) else {}
        except (ValueError, TypeError) as exc:
            App.Console.PrintWarning(f"[VDO] coco_unified_task: contenido de celdas no valido, usa vacio: {exc}\n")
            contenido = {}
        if not isinstance(contenido, dict):
            return {}
        return {str(clave): datos for clave, datos in contenido.items()}

    def _insertar_hijos_vanos(self, doc, coco_obj, contenido_tuplas, layout,
                              resolved_map, celdas_procesadas, hijos_nuevos):
        recortes = _recortes_parche_vecinos(contenido_tuplas, layout, resolved_map)
        for clave, datos in contenido_tuplas.items():
            tipo = datos.get("tipo", "vacio")
            cfg = dict(datos.get("config", {}))

            if layout is None:
                continue
            # La clave es el id de celda (o, en memoria, la posición (col, row)). Reordenar pistas
            # no cambia a qué vano va el contenido: se resuelve por id.
            cell = celda_de_contenido(layout, clave)
            if cell is None:
                App.Console.PrintWarning(
                    f"[VDO] {coco_obj.Name}: contenido de la celda {clave} sin celda en el layout; "
                    "no se construye.\n")
                continue
            celdas_procesadas.add(cell.id)
            cfg["vdo_vano_id"] = cell.id
            resuelto = resolved_map.get(cell.label)
            if resuelto is None:
                continue

            x = float(getattr(resuelto, "nominal_x", 0.0))
            z = float(getattr(resuelto, "nominal_z", 0.0))
            w = float(resuelto.w)
            h = float(resuelto.h)

            if tipo == "puerta":
                cfg["recorte_izq"], cfg["recorte_der"] = recortes.get(cell.id, (0.0, 0.0))
                self._construir_puerta(
                    doc, coco_obj, cfg, x, z, w, h, hijos_nuevos)
            elif tipo == "cajon" or tipo == "cajon_torre":
                self._construir_cajones(
                    doc, coco_obj, cfg, x, z, w, h, hijos_nuevos)

    def _eliminar_huerfanos(self, doc, coco_obj, hijos_nuevos):
        # --- Gestión de huérfanos ---
        hijos_actuales = list(insertos_propios(coco_obj))
        claves_activas = set()
        for hijo in hijos_nuevos:
            claves_activas.add(hijo.Name)
        for hijo in hijos_actuales:
            # Solo son de la cuadrícula los que llevan su vano; los del comando no lo llevan.
            if hijo.Name not in claves_activas and getattr(hijo, "VDO_Vano_ID", ""):
                try:
                    eliminar_objeto(doc, hijo.Name)
                except Exception:
                    App.Console.PrintWarning(
                        f"[VDO] No se pudo remover el hijo {hijo.Name}")

    def _construir_puerta(self, doc, coco_obj, cfg, x, z, w, h, hijos_nuevos):
        """Crea o actualiza una puerta como hijo del COCO (escritura en cad/insertos_celda)."""
        puerta = construir_puerta_en_celda(
            coco_obj, cfg, x, z, w, h,
            recorte_izq=float(cfg.get("recorte_izq", 0.0)),
            recorte_der=float(cfg.get("recorte_der", 0.0)),
            adjuntar_vista=_vista_puerta if App.GuiUp else None)
        hijos_nuevos.append(puerta)

    def _construir_cajones(self, doc, coco_obj, cfg, x, z, w, h, hijos_nuevos):
        """Crea o actualiza cajones (1 o más, torre apilada) como hijos del COCO."""
        cajones = construir_cajones_en_celda(
            coco_obj, cfg, x, z, w, h,
            adjuntar_vista=_vista_cajon if App.GuiUp else None)
        hijos_nuevos.extend(cajones)

    def accept(self):
        if not self.obj:
            return True
        for widget in (self.form_coco.widget("alto"), self.form_coco.widget("ancho"),
                       self.form_coco.widget("fondo_modulo"), self.form_coco.widget("espesor")):
            aviso = aviso_no_numerico(widget)
            if aviso is not None:
                # Texto no numérico (QA-D05): el campo queda marcado y el panel abierto.
                avisar_medida_invalida(self.form, aviso)
                return False
        foto = foto_propiedades(self.obj)
        try:
            self._vdo_begin()
            if self._escribir_coco() and self._confirmar():
                return True
        except ParametroInvalido as exc:
            # Medida no válida (D-05): no se escribió nada. El panel sigue abierto
            # para que el usuario corrija el valor; se restauran los campos.
            self._vdo_cerrar("abort")
            restaurar_propiedades(self.obj, foto)
            avisar_medida_invalida(self.form, exc.mensaje)
            self._restaurar_dimensiones_widgets()
            return False
        except Exception as exc:
            resultado = self._fallar_accept(exc)
            restaurar_propiedades(self.obj, foto)
            return resultado
        restaurar_propiedades(self.obj, foto)
        return False

    def _escribir_coco(self):
        self._asignar_dimensiones()
        self._guardar_estructura()
        self._asignar_anclaje_rotacion()
        if not self._comprobar_divisiones():
            return False
        self._guardar_exposicion()
        self._guardar_divisiones()
        self._construir_insertos(self.obj)
        return True

    def _comprobar_divisiones(self):
        if not self.editor_divisiones.tiene_overflow():
            return True
        QtWidgets.QMessageBox.warning(
            self.form, "Divisiones VDO",
            "Las medidas fijas no caben en la cavidad interior.\n"
            "Reduce alguna medida antes de aplicar.")
        self._vdo_cerrar("abort")
        return False

    def _confirmar(self):
        recalcular_activo()
        self._avisar_solapes_insertos()
        self._vdo_cerrar("commit")
        self._vdo_aceptado = True
        self._vdo_call_accept()
        return True

    def _avisar_solapes_insertos(self):
        """Avisa de los insertos que solapan sólidos del COCO (p. ej. una puerta sobre un lateral).

        Solo avisa: nunca bloquea la edición. Va después de recalcular, para que las formas estén
        al día. Un fallo del chequeo no debe revertir la edición del COCO, así que se captura aquí.
        """
        try:
            solapes = detectar_solapes_coco(self.obj)
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] No se pudo comprobar solapes del COCO: {exc}\n")
            return
        for solape in solapes:
            App.Console.PrintWarning(
                f"[VDO] Solape: el inserto {solape.inserto} solapa el sólido {solape.solido_coco} "
                f"del COCO {self.obj.Name} ({solape.volumen_mm3:.0f} mm³)\n")

    def _fallar_accept(self, exc):
        self._vdo_cerrar("abort")
        App.Console.PrintError(
            f"[VDO] Error aceptando COCO: {exc}\n")
        import traceback
        App.Console.PrintError(traceback.format_exc())
        return False
