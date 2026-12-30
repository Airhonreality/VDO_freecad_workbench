# =====================================================================
# insertos_celda.py
# Capa cad: único camino para escribir puertas, cajones y fachadas de panel dentro de una celda
# del COCO. Lo usan la GUI (ui/coco_unified_task.py) y el script de construcción.
#
# Orden de escritura, igual en los tres: crear o reutilizar el objeto (por nombre, entre los
# insertos del COCO) -> propiedades -> asociar_inserto -> LocalPlacement. La posición sale de
# core/posicion_insertos; las medidas del cajón, de la misma fuente.
#
# Sin Qt. La vista (ViewProvider) no se crea aquí: quien tenga GUI pasa `adjuntar_vista`.
# =====================================================================

from typing import Any, Callable

import FreeCAD as App

from freecad.vdo.cad.cajon import CajonFeature
from freecad.vdo.cad.cascada_borrado import asociar_inserto, insertos_propios
from freecad.vdo.cad.documento import crear_objeto
from freecad.vdo.cad.panel import crear_pieza
from freecad.vdo.cad.propiedades import (
    anadir_propiedad_texto,
    asignar_placement_local,
    asignar_propiedades,
)
from freecad.vdo.cad.puerta import PuertaFeature, props_recortes_parche
from freecad.vdo.core.aperturas import (
    APERTURA_45_GRADOS,
    APERTURA_GOLA,
    APERTURA_PUSH_OPEN,
    APERTURA_TIRADOR,
)
from freecad.vdo.core.cajon_correderas import CORREDERA_OCULTA, CORREDERA_TELESCOPICA
from freecad.vdo.core.defaults import (
    CAJON_FACHADA_DEFAULT,
    CAJON_FONDO_DEFAULT,
    CAJON_GROSOR_DEFAULT,
    ESPESOR_DEFAULT,
)
from freecad.vdo.core.posicion_insertos import (
    FONDO_MODULO_DEFAULT,
    delta_cajon,
    medidas_cajon,
    posicion_fachada_panel,
    posicion_puerta,
    posiciones_cajones,
)
from freecad.vdo.datos.valores import BLUM_TANDEM

APERTURA_MAP = {
    "Tirador": APERTURA_TIRADOR,
    "Gola": APERTURA_GOLA,
    "45°": APERTURA_45_GRADOS,
    "Push": APERTURA_PUSH_OPEN,
}


def _hijo_existente(coco_obj: Any, nombre: str) -> Any:  # objeto FreeCAD sin tipo
    """Inserto de ``coco_obj`` con ese nombre, o None."""
    for hijo in insertos_propios(coco_obj):
        if hijo.Name == nombre:
            return hijo
    return None


def _obtener_o_crear(coco_obj: Any, nombre: str, feature_cls: Any,
                     adjuntar_vista: Callable[[Any], None] | None) -> Any:
    """Reutiliza el inserto ``nombre`` del COCO o lo crea con su FeaturePython."""
    existente = _hijo_existente(coco_obj, nombre)
    if existente is not None:
        return existente
    existente = crear_objeto(coco_obj.Document, "Part::FeaturePython", nombre)
    feature_cls(existente)
    if adjuntar_vista is not None:
        adjuntar_vista(existente)
    return existente


def construir_puerta_en_celda(coco_obj: Any, cfg: dict[str, Any],
                              nominal_x: float, nominal_z: float,
                              ancho: float, alto: float,
                              recorte_izq: float = 0.0, recorte_der: float = 0.0,
                              adjuntar_vista: Callable[[Any], None] | None = None) -> Any:
    """Crea o actualiza la puerta de una celda y la deja colocada en el COCO.

    ``ancho`` y ``alto`` son los de la celda resuelta: el vano manda. ``recorte_izq`` y
    ``recorte_der`` son los recortes de una Parche con vecino Parche (0 = sin vecino), calculados
    fuera con core/parche_vecinos. La posición es la de la regla única
    (core/posicion_insertos.posicion_puerta).
    """
    nombre = cfg.get("nombre", f"Puerta_{coco_obj.Name}")
    puerta = _obtener_o_crear(coco_obj, nombre, PuertaFeature, adjuntar_vista)

    asignar_propiedades(puerta, {"TipoSistema": cfg.get("tipo_sistema", "Batiente Vertical")})
    asignar_propiedades(puerta, {"TipoMontaje": cfg.get("tipo_montaje", "Parche")})
    asignar_propiedades(puerta, {"SentidoApertura": cfg.get("sentido_apertura", "Izquierda")})
    asignar_propiedades(puerta, {"SistemaApertura": cfg.get(
        "sistema_apertura", APERTURA_TIRADOR)})
    asignar_propiedades(puerta, {"HardwareSKU": cfg.get("hardware_sku", "")})
    asignar_propiedades(puerta, {"VDO_Vano_ID": cfg.get("vdo_vano_id", "")})
    # Recorte de la sobresalida Parche por vecino Parche contiguo (0 = sin vecino).
    props_recortes_parche(puerta)
    asignar_propiedades(puerta, {"RecorteIzq": float(recorte_izq)})
    asignar_propiedades(puerta, {"RecorteDer": float(recorte_der)})
    # La medida es la del vano resuelto (el vano manda). Ancho y Alto son de solo lectura
    # en el editor mientras la puerta esté vinculada (bloquear_medidas_vinculadas).
    asignar_propiedades(puerta, {"Ancho": float(ancho)})
    asignar_propiedades(puerta, {"Alto": float(alto)})
    asignar_propiedades(puerta, {"Espesor": int(cfg.get("espesor", ESPESOR_DEFAULT))})
    asignar_propiedades(puerta, {"VDO_Anclaje": cfg.get("anclaje", "inferior_izquierda_frente")})

    asociar_inserto(coco_obj, puerta)
    x, y, z = posicion_puerta(float(coco_obj.Alto), float(coco_obj.Ancho),
                              float(coco_obj.Espesor), nominal_x, nominal_z,
                              float(cfg.get("pos_y", 0.0)))
    asignar_placement_local(puerta, App.Placement(App.Vector(x, y, z), App.Rotation()))
    return puerta


def _asignar_propiedades_cajon(cajon: Any, ancho_libre: float, coco_obj: Any, medidas: dict,
                               tipo_corredera: str, sistema_apertura: str, marca: str) -> None:
    # Propiedades de fabricación del cajón. ProfLibre, AltoFrente y AltoCaja llegan resueltos
    # por core/posicion_insertos.medidas_cajon (cfg o regla por defecto).
    asignar_propiedades(cajon, {"AnchoLibre": ancho_libre})
    asignar_propiedades(cajon, {"ProfLibre": medidas["prof_libre"]})
    # AnchoModulo es el ancho del COCO (módulo), no el del vano: R20-01 / D-20.
    asignar_propiedades(cajon, {"AnchoModulo": float(coco_obj.Ancho)})
    asignar_propiedades(cajon, {"AltoFrente": medidas["alto_frente"]})
    asignar_propiedades(cajon, {"AltoCaja": medidas["alto_caja"]})
    asignar_propiedades(cajon, {"GrosorCaja": float(CAJON_GROSOR_DEFAULT)})
    asignar_propiedades(cajon, {"GrosorFondo": float(CAJON_FONDO_DEFAULT)})
    asignar_propiedades(cajon, {"GrosorFachada": float(CAJON_FACHADA_DEFAULT)})
    asignar_propiedades(cajon, {"MarcaCorredera": marca})
    asignar_propiedades(cajon, {"LongitudGuia": 0.0})
    asignar_propiedades(cajon, {"MontajeTrasera": "entre_laterales"})
    asignar_propiedades(cajon, {"TipoCorredera": tipo_corredera})
    asignar_propiedades(cajon, {"SistemaApertura": sistema_apertura})


def construir_cajones_en_celda(coco_obj: Any, cfg: dict[str, Any],
                               nominal_x: float, nominal_z: float,
                               ancho: float, alto: float,
                               adjuntar_vista: Callable[[Any], None] | None = None) -> list[Any]:
    """Crea o actualiza los cajones de una celda (uno, o una torre apilada) en el COCO.

    ``ancho`` es el ancho libre de la celda y ``alto`` su altura: de ``alto`` salen el frente y
    el alto de la torre cuando cfg no los fija. Devuelve los cajones en orden de la torre.
    """
    cantidad = int(cfg.get("cantidad", 1))
    corredera = cfg.get("corredera", "Oculta")
    apertura = cfg.get("apertura", "Tirador")
    nombre_base = cfg.get("nombre", f"Cajon_{coco_obj.Name}")
    marca = cfg.get("marca", BLUM_TANDEM)  # la marca configurada, no BLUM_TANDEM fijo (QA-D19)
    tipo_corredera = CORREDERA_OCULTA if corredera == "Oculta" else CORREDERA_TELESCOPICA

    espesor = float(coco_obj.Espesor)
    medidas = medidas_cajon(alto, cantidad, espesor,
                            float(getattr(coco_obj, "FondoModulo", FONDO_MODULO_DEFAULT)),
                            cfg)
    posiciones = posiciones_cajones(
        float(coco_obj.Alto), float(coco_obj.Ancho), espesor, nominal_x, nominal_z,
        delta_cajon(marca, tipo_corredera), medidas["alto_frente"], cantidad)
    sistema_apertura = APERTURA_MAP.get(apertura, APERTURA_TIRADOR)

    cajones = []
    for i in range(cantidad):
        nombre = f"{nombre_base}_{i + 1:02d}"
        cajon = _obtener_o_crear(coco_obj, nombre, CajonFeature, adjuntar_vista)
        _asignar_propiedades_cajon(cajon, ancho, coco_obj, medidas,
                                   tipo_corredera, sistema_apertura, marca)
        # Cajones guardados antes no tienen la propiedad: se añade al volver a aceptarlos.
        if not hasattr(cajon, "VDO_Vano_ID"):
            anadir_propiedad_texto(cajon, "VDO_Vano_ID", "Vinculación",
                                   "Identificador de la celda del vano vinculado (id de celda, no posición)")
        cajon.VDO_Vano_ID = cfg.get("vdo_vano_id", "")

        x, y, z = posiciones[i]
        asociar_inserto(coco_obj, cajon)
        asignar_placement_local(cajon, App.Placement(App.Vector(x, y, z), App.Rotation()))
        cajones.append(cajon)
    return cajones


def construir_fachada_panel_en_celda(coco_obj: Any, cfg: dict[str, Any],
                                     nominal_x: float, nominal_z: float,
                                     ancho: float, alto: float) -> Any:
    """Crea o actualiza una fachada de panel de la celda, delante del COCO.

    La caja va de Y -espesor a 0 (core/posicion_insertos.posicion_fachada_panel). ``ancho`` es
    la medida horizontal de la celda y ``alto`` la vertical; el espesor es el del COCO.
    """
    nombre = cfg.get("nombre", f"Fachada_{coco_obj.Name}")
    configuracion: dict[str, Any] = {
        "nombre": nombre,
        "orientacion": cfg.get("orientacion", "vertical"),
        "usar_params": False,
        "largo": float(alto),
        "ancho": float(ancho),
        "espesor": float(coco_obj.Espesor),
    }
    for clave in ("etiqueta", "cantos", "material_ref"):
        if clave in cfg:
            configuracion[clave] = cfg[clave]
    # crear_pieza reutiliza el panel si ya existe con ese nombre; el hijo ya enlazado se conserva.
    panel = crear_pieza(coco_obj.Document, configuracion)
    if panel is None:
        raise RuntimeError(f"No se pudo crear la fachada de panel '{nombre}'")
    asociar_inserto(coco_obj, panel)
    x, y, z = posicion_fachada_panel(float(coco_obj.Alto), float(coco_obj.Ancho),
                                     float(coco_obj.Espesor), nominal_x, nominal_z)
    asignar_placement_local(panel, App.Placement(App.Vector(x, y, z), App.Rotation()))
    return panel
