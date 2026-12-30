"""Acciones de navegacion y edicion del inspector (migas, dimensiones, habitantes)."""

import json
import logging

import FreeCAD as App

from freecad.vdo.cad.coco import asignar_dimensiones_coco
from freecad.vdo.cad.documento import recalcular
from freecad.vdo.cad.propiedades import anadir_propiedad_texto, asignar_propiedades
from freecad.vdo.core.errores import ParametroInvalido
from freecad.vdo.ui.avisos import avisar_medida_invalida
from freecad.vdo.ui.inspector_cabecera import (
    _CLAVE_BREADCRUMB_A_NIVEL,
    _RUTA_BREADCRUMB_DEFECTO,
    _RUTA_BREADCRUMB_POR_TARGET,
)

_LOG = logging.getLogger(__name__)


def _medidas_hueco(obj):
    """Hueco interior del COCO (ancho, alto) y espesor: las medidas que usan sus vanos."""
    espesor = float(obj.Espesor)
    cavidad = cavidad_interior(float(obj.Alto), float(obj.Ancho), espesor)
    return cavidad["ancho"], cavidad["alto"], espesor


def _objeto_vivo(obj):
    """False si el objeto ya no existe (su documento se cerró y FreeCAD lo borró).

    Un inspector puede seguir vivo tras cerrar el documento de su COCO; cualquier
    acceso a un atributo del objeto borrado lanza ReferenceError.
    """
    try:
        obj.Name
    except ReferenceError:
        return False
    return True

try:
    from freecad.vdo.core.layout_matriz import Layout, buscar_celda_por_id
    from freecad.vdo.core.layout_modelo import LayoutError, cavidad_interior
    from freecad.vdo.core.layout_resolucion import resolve_layout, subdividir_por_posiciones
except ImportError as exc:  # pragma: no cover
    _LOG.debug("inspector_acciones: Layout no disponible: %s", exc)
    Layout = None
    buscar_celda_por_id = None
    resolve_layout = None
    cavidad_interior = None
    subdividir_por_posiciones = None
    LayoutError = ValueError


class AccionesInspectorMixin:
    """Acciones de navegacion y edicion del inspector (migas, dimensiones, habitantes)."""

    def _ir_a_nivel(self, page_index, target_type):
        if self.stack is None:
            return
        self.stack.setCurrentIndex(page_index)
        self._tipo_actual = target_type

        # Actualizar breadcrumbs
        ruta, activo = _RUTA_BREADCRUMB_POR_TARGET.get(
            target_type, _RUTA_BREADCRUMB_DEFECTO)
        self.breadcrumbs.set_ruta(list(ruta), activo=activo)

        self.sigNivelCambiado.emit(page_index, target_type)

    def _on_breadcrumb_clicked(self, clave):
        destino = _CLAVE_BREADCRUMB_A_NIVEL.get(clave)
        if destino is not None:
            self._ir_a_nivel(*destino)


    # ------------------------------------------------------------------
    # Ediciones de Usuario en MicroHeader y Páginas
    # ------------------------------------------------------------------
    def _on_dimensiones_header_cambiadas(self, w, h, d, e):
        obj = self._obj_actual
        if obj is not None:
            if not _objeto_vivo(obj):
                return  # D-23: documento cerrado; no hay nada que editar ni que dibujar
            self._aplicar_dimensiones_header(obj, w, h, d, e)
        self._actualizar_vista_completa()

    def _aplicar_dimensiones_header(self, obj, w, h, d, e):
        """Escribe las medidas de la cabecera en una transacción, o avisa y restaura (D-05).

        Una transacción por edición: sin ella, el inspector no deja entrada de deshacer.
        Una medida rechazada no toca el objeto: se avisa y la cabecera vuelve al
        último valor válido del COCO.
        """
        if (float(obj.Ancho) == w and float(obj.Alto) == h
                and float(obj.FondoModulo) == d and float(obj.Espesor) == e):
            # Edición sin cambio (Enter o salida del campo sin modificar el valor):
            # no abre transacción, así que no deja entrada de deshacer.
            return
        doc = getattr(obj, "Document", None)
        tx = False
        try:
            if doc is not None:
                doc.openTransaction("Editar dimensiones COCO")
                tx = True
            asignar_dimensiones_coco(obj, {"ancho": w, "alto": h, "fondo": d, "espesor": e})
            if doc is not None:
                recalcular(doc)
            if "Invalid" in obj.State:
                raise ParametroInvalido(
                    "El mueble no se puede regenerar con esas medidas; se mantienen las anteriores.")
            if tx:
                doc.commitTransaction()
        except ParametroInvalido as exc:
            if tx:
                doc.abortTransaction()
            avisar_medida_invalida(self, exc.mensaje)
            self._restaurar_cabecera(obj)
        except Exception as exc:
            if tx:
                doc.abortTransaction()
            App.Console.PrintWarning(
                f"[VDO] No se pudieron actualizar las dimensiones del header: {exc}\n")
            self._restaurar_cabecera(obj)

    def _restaurar_cabecera(self, obj):
        """Vuelve a poner en la cabecera las medidas que tiene el objeto."""
        self.micro_header.cargar_dimensiones(
            float(obj.Ancho), float(obj.Alto), float(obj.FondoModulo), float(obj.Espesor))

    def _on_habitante_vano_cambiado(self, tipo_hab, cfg):
        obj = self._obj_actual
        if obj is None or Layout is None or not _objeto_vivo(obj):
            return

        def _guardar_prop(prop_name, prop_val):
            try:
                if hasattr(obj, prop_name):
                    asignar_propiedades(obj, {prop_name: prop_val})
                elif hasattr(obj, "addProperty"):
                    anadir_propiedad_texto(obj, prop_name, "VDO", prop_name)
                    asignar_propiedades(obj, {prop_name: prop_val})
            except Exception:
                App.Console.PrintWarning(
                    f"[VDO] No se pudo guardar propiedad {prop_name}")

        # El habitante lleva el id de la celda (no su etiqueta): es lo que se persiste.
        celda_id = cfg.get("celda")
        texto_div = getattr(obj, "VDO_Divisiones", "") or ""
        layout = Layout.loads(texto_div)
        contenido = self._leer_contenido_vano(obj)
        medidas_vano = _medidas_hueco(obj)

        # QA-D16: una transacción por cambio de vano, para que deshacer lo revierta.
        doc = getattr(obj, "Document", None)
        tx = False
        try:
            if doc is not None:
                doc.openTransaction("Editar vano COCO")
                tx = True
            self._aplicar_habitante_celda(tipo_hab, cfg, celda_id, layout, contenido,
                                          _guardar_prop, medidas_vano)
            if doc is not None:
                recalcular(doc)
            if tx:
                doc.commitTransaction()
        except LayoutError as exc:
            # Posiciones de baldas no válidas (D-23): se avisa y el COCO no cambia.
            if tx:
                doc.abortTransaction()
            avisar_medida_invalida(self, str(exc))
        except Exception as exc:
            if tx:
                doc.abortTransaction()
            App.Console.PrintWarning(
                f"[VDO] No se pudo aplicar el cambio del vano: {exc}\n")

        self._actualizar_vista_completa()

    def _leer_contenido_vano(self, obj):
        texto_contenido = getattr(obj, "VDO_Contenido_JSON", "{}") or "{}"
        try:
            return json.loads(texto_contenido) if isinstance(texto_contenido, str) else dict(texto_contenido)
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] inspector_acciones: contenido no leido, usa vacio: {exc}\n")
            return {}

    def _aplicar_habitante_celda(self, tipo_hab, cfg, celda_id, layout, contenido, guardar_prop,
                                 medidas_vano=None):
        # Sin celda elegida en el inspector, el vano es la primera celda (la raíz, como el
        # "(x1, y1)" por defecto de antes). Un id que no existe no cambia nada.
        if not celda_id:
            cell = layout.get_cell(0, 0)
        else:
            cell = buscar_celda_por_id(layout, celda_id) if buscar_celda_por_id is not None else None
        if tipo_hab == "subdividir":
            if cell is None:
                App.Console.PrintWarning(
                    f"[VDO] inspector_acciones: la celda {celda_id} no existe; no se subdivide.\n")
                return
            if cfg.get("modo") == "posiciones":
                ancho_int, alto_int, espesor = medidas_vano
                subdividir_por_posiciones(
                    layout, cell.label, cfg.get("posiciones_texto", ""), cfg.get("eje", "Y"),
                    ancho_int, alto_int, espesor)
            else:
                layout.set_split(cell, cfg.get("eje", "Y"), int(cfg.get("n_partes", 2)))
            guardar_prop("VDO_Divisiones", layout.dumps())
        elif tipo_hab == "cajon" or tipo_hab == "puerta":
            if cell is None:
                App.Console.PrintWarning(
                    f"[VDO] inspector_acciones: la celda {celda_id} no existe; no se guarda el inserto.\n")
                return
            contenido[cell.id] = {**cfg, "celda": cell.id}
            guardar_prop("VDO_Contenido_JSON", json.dumps(contenido))
        elif tipo_hab == "vacio":
            if cell is not None:
                layout.disable_split(cell)
                guardar_prop("VDO_Divisiones", layout.dumps())
            if cell is not None and cell.id in contenido:
                del contenido[cell.id]
                guardar_prop("VDO_Contenido_JSON", json.dumps(contenido))
