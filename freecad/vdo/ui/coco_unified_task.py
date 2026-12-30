# =====================================================================
# coco_unified_task.py
# Task Panel UNIFICADO para COCO: edita TODO (básico + espacios + pose).
# Se abre por clic derecho, doble clic o flujo de creación.
# =====================================================================

import json
import logging

import FreeCAD as App

from freecad.vdo.cad.cascada_borrado import asociar_inserto, insertos_propios
from freecad.vdo.cad.documento import (
    crear_objeto,
    eliminar_objeto,
    recalcular_activo,
)
from freecad.vdo.cad.propiedades import (
    add_common_props,
    anadir_propiedad_texto,
    asignar_placement_local,
    asignar_propiedades,
)
from freecad.vdo.cad.solapes_coco import detectar_solapes_coco
from freecad.vdo.cad.transaccion import foto_propiedades, restaurar_propiedades
from freecad.vdo.cad.colocacion_insertos import posicion_insertos_en_coco
from freecad.vdo.core.aperturas import (
    APERTURA_45_GRADOS,
    APERTURA_GOLA,
    APERTURA_PUSH_OPEN,
    APERTURA_TIRADOR,
)
from freecad.vdo.core.defaults import (
    CAJON_FACHADA_DEFAULT,
    CAJON_FONDO_DEFAULT,
    CAJON_GROSOR_DEFAULT,
    ESPESOR_DEFAULT,
)
from freecad.vdo.core.errores import ParametroInvalido
from freecad.vdo.core.layout_matriz import celda_de_contenido
from freecad.vdo.core.facade_contract import MONTAJE_PARCHE
from freecad.vdo.core.parche_vecinos import CeldaHoja, recortes_parche_vecinos
from freecad.vdo.core.posicion_insertos import (
    FONDO_MODULO_DEFAULT,
    delta_cajon,
    medidas_cajon,
    posiciones_cajones,
)
from freecad.vdo.datos.valores import BLUM_TANDEM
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
        """Crea o actualiza una puerta como hijo del COCO."""
        nombre = cfg.get("nombre", f"Puerta_{coco_obj.Name}")
        # Buscar si ya existe
        existente = None
        for hijo in list(insertos_propios(coco_obj)):
            if hijo.Name == nombre:
                existente = hijo
                break

        if existente is None:
            existente = crear_objeto(doc, "Part::FeaturePython", nombre)
            from freecad.vdo.cad.puerta import PuertaFeature
            PuertaFeature(existente)
            if App.GuiUp:
                from freecad.vdo.ui.view_provider_base import ViewProviderPuerta
                ViewProviderPuerta(existente.ViewObject)

        # Propiedades de la puerta
        asignar_propiedades(existente, {"TipoSistema": cfg.get("tipo_sistema", "Batiente Vertical")})
        asignar_propiedades(existente, {"TipoMontaje": cfg.get("tipo_montaje", "Parche")})
        asignar_propiedades(existente, {"SentidoApertura": cfg.get("sentido_apertura", "Izquierda")})
        asignar_propiedades(existente, {"SistemaApertura": cfg.get(
            "sistema_apertura", APERTURA_TIRADOR)})
        asignar_propiedades(existente, {"HardwareSKU": cfg.get("hardware_sku", "")})
        asignar_propiedades(existente, {"VDO_Vano_ID": cfg.get("vdo_vano_id", "")})
        # Recorte de la sobresalida Parche por vecino Parche contiguo (0 = sin vecino).
        from freecad.vdo.cad.puerta import props_recortes_parche
        props_recortes_parche(existente)
        asignar_propiedades(existente, {"RecorteIzq": float(cfg.get("recorte_izq", 0.0))})
        asignar_propiedades(existente, {"RecorteDer": float(cfg.get("recorte_der", 0.0))})
        # La medida es la del vano resuelto (el vano manda). Ancho y Alto son de solo lectura
        # en el editor mientras la puerta esté vinculada (bloquear_medidas_vinculadas).
        asignar_propiedades(existente, {"Ancho": float(w)})
        asignar_propiedades(existente, {"Alto": float(h)})
        asignar_propiedades(existente, {"Espesor": int(cfg.get("espesor", ESPESOR_DEFAULT))})
        px, pz = posicion_insertos_en_coco(
            float(coco_obj.Alto), float(coco_obj.Ancho), float(coco_obj.Espesor), x, z)
        asignar_propiedades(existente, {"VDO_Anclaje": cfg.get("anclaje", "inferior_izquierda_frente")})

        # Vínculo padre-hijo (único escritor: asociar_inserto)
        asociar_inserto(coco_obj, existente)
        asignar_placement_local(existente, App.Placement(
            App.Vector(px, float(cfg.get("pos_y", 0.0)), pz), App.Rotation()))

        hijos_nuevos.append(existente)

    def _construir_cajones(self, doc, coco_obj, cfg, x, z, w, h, hijos_nuevos):
        """Crea o actualiza cajones (1 o más, torre apilada) como hijos del COCO."""
        cantidad = int(cfg.get("cantidad", 1))
        corredera = cfg.get("corredera", "Oculta")
        apertura = cfg.get("apertura", "Tirador")
        nombre_base = cfg.get("nombre", f"Cajon_{coco_obj.Name}")
        marca = cfg.get("marca", BLUM_TANDEM)  # QA-D19: la marca configurada, no BLUM_TANDEM fijo

        from freecad.vdo.core.cajon_correderas import (
            CORREDERA_OCULTA,
            CORREDERA_TELESCOPICA,
        )
        tipo_corredera = CORREDERA_OCULTA if corredera == "Oculta" else CORREDERA_TELESCOPICA
        # Medidas del cajón (ProfLibre, AltoFrente, AltoCaja) y posiciones: regla única en
        # core/posicion_insertos. Lo explícito en cfg manda; lo demás es la regla por defecto.
        espesor = float(coco_obj.Espesor)
        medidas = medidas_cajon(h, cantidad, espesor,
                                float(getattr(coco_obj, "FondoModulo", FONDO_MODULO_DEFAULT)),
                                cfg)
        posiciones = posiciones_cajones(
            float(coco_obj.Alto), float(coco_obj.Ancho), espesor, x, z,
            delta_cajon(marca, tipo_corredera), medidas["alto_frente"], cantidad)

        apertura_map = {
            "Tirador": APERTURA_TIRADOR,
            "Gola": APERTURA_GOLA,
            "45°": APERTURA_45_GRADOS,
            "Push": APERTURA_PUSH_OPEN,
        }
        sistema_apertura = apertura_map.get(apertura, APERTURA_TIRADOR)

        for i in range(cantidad):
            nombre = f"{nombre_base}_{i + 1:02d}"
            # Buscar si ya existe
            existente = None
            for hijo in list(insertos_propios(coco_obj)):
                if hijo.Name == nombre:
                    existente = hijo
                    break

            if existente is None:
                existente = crear_objeto(doc, "Part::FeaturePython", nombre)
                from freecad.vdo.cad.cajon import CajonFeature
                CajonFeature(existente)
                if App.GuiUp:
                    from freecad.vdo.ui.view_provider_base import ViewProviderCajon
                    ViewProviderCajon(existente.ViewObject)

            # Propiedades del cajón
            self._asignar_propiedades_cajon(
                existente, w, coco_obj, medidas, tipo_corredera, sistema_apertura, marca)
            # Cajones guardados antes no tienen la propiedad: se añade al volver a aceptarlos.
            if not hasattr(existente, "VDO_Vano_ID"):
                anadir_propiedad_texto(existente, "VDO_Vano_ID", "Vinculación",
                                       "Identificador de la celda del vano vinculado (id de celda, no posición)")
            existente.VDO_Vano_ID = cfg.get("vdo_vano_id", "")

            # Vínculo padre-hijo: origen y apilado de la torre vienen de la regla única.
            x_caja, y_caja, z_caja = posiciones[i]
            asociar_inserto(coco_obj, existente)
            asignar_placement_local(existente, App.Placement(
                App.Vector(x_caja, y_caja, z_caja), App.Rotation()))

            hijos_nuevos.append(existente)

    def _asignar_propiedades_cajon(self, existente, w, coco_obj, medidas,
                                   tipo_corredera, sistema_apertura, marca=BLUM_TANDEM):
        # Propiedades de fabricación del cajón. ProfLibre, AltoFrente y AltoCaja llegan
        # resueltos por core/posicion_insertos.medidas_cajon (cfg o regla por defecto).
        asignar_propiedades(existente, {"AnchoLibre": w})
        asignar_propiedades(existente, {"ProfLibre": medidas["prof_libre"]})
        # AnchoModulo es el ancho del COCO (módulo), no el del vano: R20-01 / D-20.
        asignar_propiedades(existente, {"AnchoModulo": float(coco_obj.Ancho)})
        asignar_propiedades(existente, {"AltoFrente": medidas["alto_frente"]})
        asignar_propiedades(existente, {"AltoCaja": medidas["alto_caja"]})
        asignar_propiedades(existente, {"GrosorCaja": float(CAJON_GROSOR_DEFAULT)})
        asignar_propiedades(existente, {"GrosorFondo": float(CAJON_FONDO_DEFAULT)})
        asignar_propiedades(existente, {"GrosorFachada": float(CAJON_FACHADA_DEFAULT)})
        asignar_propiedades(existente, {"MarcaCorredera": marca})
        asignar_propiedades(existente, {"LongitudGuia": 0.0})
        asignar_propiedades(existente, {"MontajeTrasera": "entre_laterales"})
        asignar_propiedades(existente, {"TipoCorredera": tipo_corredera})
        asignar_propiedades(existente, {"SistemaApertura": sistema_apertura})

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
