# =====================================================================
# puerta.py
# Capa 2 - PuertaFeature (Part::FeaturePython) con mecanizados booleanos
# y chaflanes para el submódulo de Puertas y Cierres (L2).
# =====================================================================

import json
from typing import Any

from freecad.vdo.cad.cascada_borrado import asociar_inserto
from freecad.vdo.cad.colocacion import derivar_placement, marcar_placement_derivado
from freecad.vdo.cad.propiedades import add_common_props
from freecad.vdo.core.aperturas import (
    APERTURA_45_GRADOS,
    APERTURA_GOLA,
    APERTURA_PUSH_OPEN,
    APERTURA_TIRADOR,
    necesita_cantos_45,
)
from freecad.vdo.core.defaults import ESPESOR_DEFAULT
from freecad.vdo.core.facade_contract import (
    HOLGURA_PERIMETRAL_DEFAULT,
    MONTAJE_PARCHE,
    SOLAPE_PARCHE_NOMINAL,
    calcular_fachada_base,
    cantos_por_sistema_apertura,
)
from freecad.vdo.core.helpers import _get_app, _get_part
from freecad.vdo.core.layout_modelo import LayoutError
from freecad.vdo.core.manifest import listar_materiales
from freecad.vdo.core.puerta_marco import (
    RELLENO_PANEL,
    RELLENO_VIDRIO,
    RELLENOS,
    despiece_puerta,
    dimensiones_referencia,
    posiciones_baldas,
    validar_espesor_balda,
    validar_marco,
)
from freecad.vdo.datos.valores import MELAMINA_ESTANDAR
from freecad.vdo.core.puerta_despiece import (
    CAZALETA_DIAMETRO,
    CAZALETA_PROFUNDIDAD,
    ajuste_altura_apertura,
    bisagras_para_puerta,
    calcular_corrediza,
    descripcion_piston,
)


# ---------------------------------------------------------------------
# Utilidades de geometría
# ---------------------------------------------------------------------

def _arista_borde(shape: Any, coord_fijo: int, valor_fijo: float, coord_var: int,
                  tol: float = 1e-6) -> Any | None:
    """Arista donde todos los vértices tienen coord_fijo == valor_fijo."""
    for arista in shape.Edges:
        pts = [v.Point for v in arista.Vertexes]
        if all(abs(p[coord_fijo] - valor_fijo) < tol for p in pts):
            return arista
    return None


def _cilindro_cazoleta(cup_x: float, cup_z: float, espesor: float,
                       radio: float | None = None,
                       profundidad: float | None = None) -> Any:
    """Cilindro ciego de cazoleta taladrado desde la cara trasera (Y=espesor)."""
    radio = radio or CAZALETA_DIAMETRO / 2.0
    profundidad = profundidad or CAZALETA_PROFUNDIDAD
    base = _get_app().Vector(cup_x, espesor - profundidad, cup_z)
    direccion = _get_app().Vector(0.0, 1.0, 0.0)
    return _get_part().makeCylinder(radio, profundidad, base, direccion)


def _asignar_forma(fp: Any, piezas: list[Any]) -> None:
    """Fija Shape con los sólidos válidos. No escribe la posición del objeto.

    LocalPlacement es la pose del objeto respecto al COCO y la escriben la colocación, el
    panel o la factoría. El desplazamiento de la cara es geometría y va dentro de la forma.
    """
    solidos = [s for s in piezas if not s.isNull() and s.Volume > 1e-9]
    fp.Shape = _get_part().makeCompound(solidos) if solidos else _get_part().Shape()


def _fachada_parche(dims: tuple[float, float, float], montaje: str,
                    recorte_izq: float = 0.0, recorte_der: float = 0.0
                    ) -> tuple[float, float, tuple[float, float, float]]:
    """Devuelve (w_fach, h_fach, desplazamiento) de la fachada respecto al origen del objeto.

    El desplazamiento es geometría: la fachada apoya en el plano exterior (Y = -t). Sin montaje
    de parche el desplazamiento es nulo.

    Cada lado sobresale SOBRESALIDA (15 mm) menos su recorte (mm). El recorte lo fija el COCO
    cuando hay una puerta Parche contigua (core/parche_vecinos). Con recorte 0 la fachada es la
    de siempre, centrada sobre el vano.
    """
    W, H, t = dims
    # El formulario guarda la etiqueta ("Parche"), no el valor del enumerado ("parche").
    if str(montaje).strip().lower() != MONTAJE_PARCHE:
        return W, H, (0.0, 0.0, 0.0)
    w_base, h_fach = calcular_fachada_base(
        W, H, montaje,
        holgura=HOLGURA_PERIMETRAL_DEFAULT,
        solape=SOLAPE_PARCHE_NOMINAL)
    sobre = (w_base - W) / 2.0
    sobre_izq = max(0.0, sobre - max(0.0, float(recorte_izq)))
    sobre_der = max(0.0, sobre - max(0.0, float(recorte_der)))
    w_fach = W + sobre_izq + sobre_der
    # Apoyar en el plano exterior (Y=-t). En X, el borde izquierdo queda sobre_izq fuera del vano
    desplazamiento = (-sobre_izq, -t, -(h_fach - H) / 2.0)
    return w_fach, h_fach, desplazamiento


def _particionar_cuerpo(cuerpo: Any, marco: float, posiciones: list[float],
                        espesor_balda: float,
                        referencia: tuple[float, float]) -> tuple[Any, Any, list[Any]]:
    """Reparte el cuerpo de la puerta en (marco, relleno, [baldas]). Ronda 33, D-37.

    Ronda 34, D-39: el origen es la cara interior inferior del vano, (0, 0) local, para
    cualquier montaje, no el BoundBox del cuerpo (que incluye el sobresalido de Parche). El
    hueco interior es la referencia reducida M; cada balda es la franja completa del hueco a
    la profundidad del cuerpo, a p desde ese origen (posiciones ya validadas). El marco es el
    cuerpo menos el hueco (un único sólido). Las piezas suman el volumen del cuerpo menos las
    cazoletas que caen en el hueco fuera de las baldas (el relleno no las recupera).
    """
    bb = cuerpo.BoundBox
    y0 = bb.YMin
    m = float(marco)
    ancho_ref, alto_ref = float(referencia[0]), float(referencia[1])
    hx, hz = ancho_ref - 2.0 * m, alto_ref - 2.0 * m
    prof = bb.YLength + 2.0  # el hueco atraviesa toda la profundidad del cuerpo
    envolvente = _get_part().makeBox(bb.XLength, bb.YLength, bb.ZLength).translated(
        _get_app().Vector(bb.XMin, bb.YMin, bb.ZMin))
    hueco = _get_part().makeBox(hx, prof, hz).translated(
        _get_app().Vector(m, y0 - 1.0, m))
    marco_solido = envolvente.cut(hueco)
    relleno = cuerpo.common(hueco)
    baldas = []
    for p in posiciones:
        franja = _get_part().makeBox(hx, prof, float(espesor_balda)).translated(
            _get_app().Vector(m, y0 - 1.0, float(p)))
        baldas.append(envolvente.common(franja))
        relleno = relleno.cut(franja)
    return marco_solido, relleno, baldas


def _marco_y_baldas(fp: Any, sistema: str, W: float, H: float,
                    sentido: str) -> tuple[float, list[float], float, tuple[float, float]]:
    """Marco, baldas, espesor de balda y referencia, validados contra el vano (D-39).

    La referencia es la de dimensiones_referencia: la misma que usa la partición y la lista de
    corte. Un valor no válido se registra con PrintError y se construye sin él: no se finge una
    geometría con datos rechazados. El formulario los rechaza antes de aplicarlos (D-23).
    """
    espesor = float(fp.EspesorBalda)
    referencia = dimensiones_referencia(sistema, W, H, sentido, fp.HardwareSKU)
    ancho_r, alto_r = referencia
    try:
        marco = validar_marco(fp.AnchoMarco, ancho_r, alto_r)
    except LayoutError as exc:
        _get_app().Console.PrintError(f"[VDO Puerta] Marco no válido, no se aplica: {exc}\n")
        marco = 0.0
    try:
        espesor = validar_espesor_balda(espesor)
        posiciones = posiciones_baldas(str(fp.PosicionesBaldas), alto_r, marco, espesor)
    except LayoutError as exc:
        _get_app().Console.PrintError(f"[VDO Puerta] Baldas no válidas, no se aplican: {exc}\n")
        posiciones = []
    return marco, posiciones, espesor, referencia


def props_marco_baldas(obj: Any) -> None:
    """Propiedades de marco, baldas y relleno (D-37). Idempotente: documentos anteriores."""
    materiales = listar_materiales()
    if not hasattr(obj, "AnchoMarco"):
        obj.addProperty("App::PropertyLength", "AnchoMarco", "Marco",
                        "Ancho del marco común a todas las hojas (mm). 0 = sin marco."
                        ).AnchoMarco = 0.0
    if not hasattr(obj, "MaterialMarco"):
        obj.addProperty("App::PropertyEnumeration", "MaterialMarco", "Marco",
                        "Material del marco (catálogo del manifiesto)").MaterialMarco = materiales
        obj.MaterialMarco = MELAMINA_ESTANDAR
    if not hasattr(obj, "PosicionesBaldas"):
        obj.addProperty("App::PropertyString", "PosicionesBaldas", "Baldas",
                        "Alturas de las baldas, en mm desde la cara interior inferior del "
                        "vano, separadas por ';'. Vacío = sin baldas."
                        ).PosicionesBaldas = ""
    if not hasattr(obj, "EspesorBalda"):
        obj.addProperty("App::PropertyLength", "EspesorBalda", "Baldas",
                        "Espesor de cada balda (mm)").EspesorBalda = 18.0
    if not hasattr(obj, "Relleno"):
        obj.addProperty("App::PropertyEnumeration", "Relleno", "Marco",
                        "Relleno de los huecos del marco: panel o vidrio"
                        ).Relleno = list(RELLENOS)
        obj.Relleno = RELLENO_PANEL


def props_recortes_parche(obj: Any) -> None:
    """Recorte de la sobresalida Parche por lado (mm). Lo fija el COCO con los vecinos Parche.

    0 = sin vecino Parche en ese lado (la fachada sobresale su medida completa). Idempotente.
    """
    if not hasattr(obj, "RecorteIzq"):
        obj.addProperty("App::PropertyLength", "RecorteIzq", "Montaje",
                        "Recorte (mm) de la sobresalida Parche por la izquierda, por vecino Parche "
                        "contiguo. 0 = sin vecino."
                        ).RecorteIzq = 0.0
    if not hasattr(obj, "RecorteDer"):
        obj.addProperty("App::PropertyLength", "RecorteDer", "Montaje",
                        "Recorte (mm) de la sobresalida Parche por la derecha, por vecino Parche "
                        "contiguo. 0 = sin vecino."
                        ).RecorteDer = 0.0


# Posiciones X de las cazoletas según el sentido de apertura
_CUP_XS_POR_SENTIDO = {
    "Derecha": lambda cota, w: [w - cota],
    "Doble": lambda cota, w: [cota, w - cota],
}


def _taladrar_cazoletas(shape: Any, sentido: str, dims_fach: tuple[float, float, float],
                        montaje: str, sku: str) -> Any:
    """Resta del panel las cazoletas de bisagra (solo batiente vertical)."""
    w_fach, h_fach, t = dims_fach
    bis = bisagras_para_puerta(h_fach, montaje, prefer_sku=sku or None)
    radio = bis["diametro_cazoleta"] / 2.0
    prof = bis["profundidad_cazoleta"]
    cota_x = bis["cota_x"]
    cup_xs = _CUP_XS_POR_SENTIDO.get(
        sentido, lambda cota, w: [cota])(cota_x, w_fach)
    for cup_z in bis["posiciones_z"]:
        for cup_x in cup_xs:
            if 0 < cup_x < w_fach and 0 < cup_z < h_fach:
                cyl = _cilindro_cazoleta(cup_x, cup_z, t, radio, prof)
                shape = shape.cut(cyl)
    return shape


def _construir_batiente(fp: Any, dims: tuple[float, float, float], sistema: str, montaje: str,
                        sentido: str, apertura: str, marco: float = 0.0,
                        posiciones: list[float] | None = None,
                        espesor_balda: float = float(ESPESOR_DEFAULT),
                        referencia: tuple[float, float] | None = None
                        ) -> tuple[float, float, float]:
    """Panel de batiente (vertical o basculante) con chaflán y cazoletas.

    La caja se construye en origen local y el desplazamiento de la fachada se aplica al final,
    dentro de la forma. Con marco o baldas, el cuerpo se reparte en marco, relleno y baldas
    respecto a la referencia (por defecto, el vano: W x H de dims).
    Devuelve (largo, ancho, espesor) de la hoja tal como se construye la caja
    (largo = X, ancho = Z, espesor = Y), para la lista de corte.
    """
    t = dims[2]
    w_fach, h_fach, desplazamiento = _fachada_parche(
        dims, montaje,
        recorte_izq=float(getattr(fp, "RecorteIzq", 0.0)),
        recorte_der=float(getattr(fp, "RecorteDer", 0.0)))
    # Ajuste de altura por sistema de apertura (gola)
    H_efectiva, _descuento = ajuste_altura_apertura(apertura, h_fach)
    shape = _get_part().makeBox(w_fach, t, H_efectiva)
    # Chaflán 45° en el canto de agarre (borde superior delantero)
    if necesita_cantos_45(apertura):
        arista = _arista_borde(shape, 2, H_efectiva, 0)
        if arista is None:
            arista = _arista_borde(shape, 2, H_efectiva, 1)
        if arista is not None:
            shape = shape.makeChamfer(3.0, 3.0, [arista])
    if sistema == "Batiente Vertical":
        shape = _taladrar_cazoletas(
            shape, sentido, (w_fach, h_fach, t), montaje, fp.HardwareSKU)
    shape = shape.translated(_get_app().Vector(*desplazamiento))
    if marco > 0 or posiciones:
        ref = referencia or (float(dims[0]), float(dims[1]))
        m, relleno, baldas = _particionar_cuerpo(shape, marco, posiciones or [], espesor_balda,
                                                 ref)
        _asignar_forma(fp, [m, relleno, *baldas])
    else:
        _asignar_forma(fp, [shape] if shape is not None else [])
    return float(w_fach), float(H_efectiva), float(t)


def _pieza_hoja(label: str, largo: float, ancho: float, espesor: float,
                cantos: dict[str, str], tipo: str = "panel") -> dict[str, Any]:
    """Pieza de la hoja en el formato de VDO_Paneles_JSON.

    Material: el mismo que el cuerpo del COCO (QA-D14, decisión del usuario).
    Cantos: los de la puerta según su sistema de apertura, en los cuatro lados.
    Tipo: "panel" o "vidrio", según el relleno (D-37).
    """
    return {
        "nombre": f"{label}_Hoja",
        "tipo": tipo,
        "rol": "hoja",
        "largo": largo,
        "ancho": ancho,
        "espesor": espesor,
        "orientacion": "vertical",
        "cantidad": 1,
        "material_ref": MELAMINA_ESTANDAR,
        "cantos": dict(cantos),
    }


def _props_vdo_puerta(obj: Any) -> None:
    """Propiedades VDO de exportación (lista de corte). Idempotente."""
    if not hasattr(obj, "VDO_Tipo"):
        obj.addProperty("App::PropertyString", "VDO_Tipo", "VDO",
                        "Tipo de objeto").VDO_Tipo = "contenedor"
    if not hasattr(obj, "VDO_Material_Ref"):
        obj.addProperty("App::PropertyString", "VDO_Material_Ref", "VDO",
                        "Material de las piezas").VDO_Material_Ref = MELAMINA_ESTANDAR
    if not hasattr(obj, "VDO_Paneles_JSON"):
        obj.addProperty("App::PropertyString", "VDO_Paneles_JSON", "VDO",
                        "Descripción JSON de las piezas del despiece").VDO_Paneles_JSON = "[]"


def _escribir_despiece(fp: Any, referencia: tuple[float, float] | None, marco: float,
                       posiciones: list[float], espesor_balda: float) -> None:
    """Lista de corte del marco, el relleno y las baldas, respecto a la referencia (D-39).

    Lo que el cuerpo rebasa de la referencia (sobresalido de Parche) va en los listones
    exteriores del marco. Sin sobresalido (Embebida) es la referencia exacta. Con referencia
    None (corrediza) la referencia es el conjunto de hojas, sin sobresalido.
    """
    bb = fp.Shape.BoundBox
    if referencia is None:
        ancho_r, alto_r = bb.XLength, bb.ZLength
        sobresalido = (0.0, 0.0, 0.0, 0.0)
    else:
        ancho_r, alto_r = referencia
        sobresalido = (-bb.XMin, bb.XMax - ancho_r, -bb.ZMin, bb.ZMax - alto_r)
    piezas = despiece_puerta(ancho_r, alto_r, marco, bb.YLength, posiciones,
                             espesor_balda, str(fp.Relleno), str(fp.MaterialMarco),
                             str(fp.VDO_Material_Ref), sobresalido=sobresalido)
    fp.VDO_Paneles_JSON = json.dumps(piezas, ensure_ascii=False)


def _avisar_intersecciones(hojas: list[Any]) -> None:
    """Avisa si dos hojas de corredera comparten volumen."""
    for a in range(len(hojas)):
        for b in range(a + 1, len(hojas)):
            if hojas[a].common(hojas[b]).Volume > 1e-6:
                _get_app().Console.PrintWarning(
                    f"[VDO Puerta] Hojas {a+1} y {b+1} se "
                    f"intersectan (common > 0).\n")


def _construir_corrediza(fp: Any, dims: tuple[float, float, float], sentido: str,
                         apertura: str, marco: float = 0.0,
                         posiciones: list[float] | None = None,
                         espesor_balda: float = float(ESPESOR_DEFAULT)) -> None:
    """Hojas de puerta corredera con traslape y paso de riel.

    Con marco o baldas, las hojas se funden en un cuerpo y se reparten igual que el batiente.
    Así el marco aparece una vez para todo el conjunto de hojas. El conjunto no tiene vano: su
    referencia es su propia envolvente (ver _particionar_cuerpo).
    """
    W, H, t = dims
    n_hojas = 3 if sentido == "Doble" else 2
    res = calcular_corrediza(W, H, tipo_mueble="closet", n_hojas=n_hojas,
                             prefer_sku=fp.HardwareSKU or None)
    w_hoja = float(res["ancho_hoja"])
    h_hoja = float(res["alto_hoja"])
    traslape = float(res["traslape_minimo"])

    # Paso en profundidad según el riel del catálogo
    tecnicos = res.get("parametros_tecnicos", {})
    paso_y = float(tecnicos.get("ancho_piso_riel_doble", t + 4.0))
    if paso_y <= 0:
        paso_y = t + 4.0

    hojas: list[Any] = []
    for i in range(n_hojas):
        # Desfasar en X con traslape y en Y con el paso del riel. translated() aplica el
        # desplazamiento una vez; asignar Placement y luego transformShape lo aplicaba dos veces.
        x_i = i * (w_hoja - traslape)
        y_i = i * paso_y
        hoja = _get_part().makeBox(w_hoja, t, h_hoja).translated(
            _get_app().Vector(x_i, y_i, 0))
        hojas.append(hoja)

    # Chaflán 45° si aplica (solo en la hoja delantera)
    if necesita_cantos_45(apertura) and hojas:
        arista = _arista_borde(hojas[0], 2, h_hoja, 0)
        if arista is not None:
            hojas[0] = hojas[0].makeChamfer(3.0, 3.0, [arista])

    # Validar que no haya intersección de volúmenes (common == 0)
    _avisar_intersecciones(hojas)
    if marco > 0 or posiciones:
        cuerpo = hojas[0].fuse(hojas[1:]).removeSplitter() if len(hojas) > 1 else hojas[0]
        bb = cuerpo.BoundBox
        # Corrediza: la referencia es la envolvente del conjunto (origen (0, 0), sin sobresalido).
        m, relleno, baldas = _particionar_cuerpo(cuerpo, marco, posiciones or [], espesor_balda,
                                                 (bb.XLength, bb.ZLength))
        _asignar_forma(fp, [m, relleno, *baldas])
    else:
        _asignar_forma(fp, hojas)
    fp.FuerzaPistonRecomendada = ""


# ---------------------------------------------------------------------
# FeaturePython
# ---------------------------------------------------------------------

def bloquear_medidas_vinculadas(fp: Any) -> None:
    """Ancho y Alto son solo lectura en el editor cuando la puerta está ligada a un vano.

    El vano manda: sus medidas salen de la celda resuelta del COCO y el formulario las vuelve
    a escribir en cada reconstrucción, así que una edición manual se perdería en silencio.
    Sin vano (puerta suelta) siguen editables. Igual que Placement, el modo se fija al crear,
    al abrir el archivo y en cada execute.
    """
    vinculada = bool(getattr(fp, "VDO_Vano_ID", ""))
    for nombre in ("Ancho", "Alto"):
        fp.setEditorMode(nombre, 1 if vinculada else 0)  # 1 = solo lectura, 0 = editable


class PuertaFeature:
    """Proxy de PuertaFeature para Part::FeaturePython."""

    def hueco_local(self, fp: Any) -> tuple[float, float, float, float] | None:
        """Hueco del vano en el marco local de la puerta: (X min, X max, Z min, Z max).

        La esquina del vano es el origen local. La forma de parche sobresale de ese hueco, y el
        ancla se mide sobre el hueco y no sobre la forma (R12-B). La corrediza no la declara: sus
        hojas se solapan y su ancla sigue siendo la caja de su forma.
        """
        if str(fp.TipoSistema) == "Corrediza":
            return None
        return (0.0, float(fp.Ancho), 0.0, float(fp.Alto))

    def __init__(self, obj: Any) -> None:
        obj.addProperty("App::PropertyEnumeration", "TipoSistema", "Sistema",
                        "Tipo de sistema de puerta").TipoSistema = [
            "Batiente Vertical", "Basculante Horizontal", "Corrediza"]
        obj.addProperty("App::PropertyEnumeration", "TipoMontaje", "Montaje",
                        "Tipo de montaje (batiente)").TipoMontaje = [
            "Parche", "Semiparche", "Embebida"]
        obj.addProperty("App::PropertyEnumeration", "SentidoApertura",
                        "Apertura", "Sentido de apertura").SentidoApertura = [
            "Izquierda", "Derecha", "Doble",
            "Hacia Arriba", "Hacia Abajo", "2 hojas", "3 hojas"]
        obj.addProperty("App::PropertyEnumeration", "SistemaApertura",
                        "Sistema de Apertura", "Sistema de apertura/fachada").SistemaApertura = [
            APERTURA_TIRADOR, APERTURA_GOLA, APERTURA_45_GRADOS, APERTURA_PUSH_OPEN]
        obj.addProperty("App::PropertyString", "HardwareSKU", "Herraje",
                        "SKU comercial del herraje activo").HardwareSKU = ""
        obj.addProperty("App::PropertyString", "VDO_Vano_ID", "Vinculación",
                        "Identificador de la celda del vano vinculado (id de celda, no posición)").VDO_Vano_ID = ""
        obj.addProperty("App::PropertyString", "FuerzaPistonRecomendada",
                        "Físico", "Fuerza de pistón recomendada (solo lectura)"
                        ).FuerzaPistonRecomendada = ""

        # Geometría
        obj.addProperty("App::PropertyLength", "Ancho", "Dimensiones",
                        "Ancho de la puerta (mm)").Ancho = 400.0
        obj.addProperty("App::PropertyLength", "Alto", "Dimensiones",
                        "Alto de la puerta (mm)").Alto = 700.0
        obj.addProperty("App::PropertyInteger", "Espesor", "Dimensiones",
                        "Espesor del panel (mm)").Espesor = 18
        # La posición del objeto es LocalPlacement (única fuente): no hay PosX/PosY/PosZ.

        # VDO comunes
        add_common_props(obj)
        _props_vdo_puerta(obj)
        props_marco_baldas(obj)
        props_recortes_parche(obj)

        # Vínculo padre-hijo (kinematics de Placement)
        obj.addProperty("App::PropertyLink", "ParentCOCO", "VDO",
                        "Módulo COCO padre")
        obj.addProperty("App::PropertyPlacement", "LocalPlacement", "VDO",
                        "Pose relativa al vano del COCO").LocalPlacement = _get_app().Placement()
        marcar_placement_derivado(obj)
        bloquear_medidas_vinculadas(obj)

        obj.Proxy = self

    def onDocumentRestored(self, fp: Any) -> None:  # Any: FeaturePython de FreeCAD
        """Vuelve a marcar Placement como solo lectura en archivos anteriores (D-10)."""
        marcar_placement_derivado(fp)
        bloquear_medidas_vinculadas(fp)

    def execute(self, fp: Any) -> None:
        """Reconstruir la geometría de la puerta."""
        derivar_placement(fp)
        bloquear_medidas_vinculadas(fp)

        # Documentos guardados antes de QA-D14 no tienen las propiedades VDO_*.
        _props_vdo_puerta(fp)
        # Documentos guardados antes de la ronda 33 no tienen marco ni baldas.
        props_marco_baldas(fp)
        # Documentos guardados antes del recorte por vecino Parche no tienen RecorteIzq/Der.
        props_recortes_parche(fp)
        fp.VDO_Paneles_JSON = "[]"
        fp.VDO_Material_Ref = MELAMINA_ESTANDAR

        sistema = str(fp.TipoSistema)
        montaje = str(fp.TipoMontaje)
        sentido = str(fp.SentidoApertura)
        apertura = str(fp.SistemaApertura)

        W = float(fp.Ancho)
        H = float(fp.Alto)
        t = float(fp.Espesor)

        if W <= 0 or H <= 0 or t <= 0:
            fp.Shape = _get_part().Shape()
            return

        # Fuerza de pistón (basculante)
        if sistema == "Basculante Horizontal":
            texto, _comercial, _F = descripcion_piston(W, H)
            fp.FuerzaPistonRecomendada = texto
        else:
            fp.FuerzaPistonRecomendada = ""

        dims = (W, H, t)
        marco, posiciones, espesor_balda, referencia = _marco_y_baldas(fp, sistema, W, H, sentido)
        reparto = marco > 0 or bool(posiciones)
        relleno = str(fp.Relleno)
        tipo = "vidrio" if relleno == RELLENO_VIDRIO else "panel"
        if sistema in ("Batiente Vertical", "Basculante Horizontal"):
            largo, ancho, espesor = _construir_batiente(
                fp, dims, sistema, montaje, sentido, apertura, marco, posiciones, espesor_balda,
                referencia)
            if reparto:
                _escribir_despiece(fp, referencia, marco, posiciones, espesor_balda)
            elif largo > 0 and ancho > 0:
                cantos = cantos_por_sistema_apertura(apertura)
                fp.VDO_Paneles_JSON = json.dumps(
                    [_pieza_hoja(fp.Label, largo, ancho, espesor, cantos, tipo)],
                    ensure_ascii=False)
        elif sistema == "Corrediza":
            _construir_corrediza(fp, dims, sentido, apertura, marco, posiciones, espesor_balda)
            if reparto:
                _escribir_despiece(fp, None, marco, posiciones, espesor_balda)
        else:
            fp.Shape = _get_part().Shape()

        # Posición: el execute no la escribe. LocalPlacement la escriben la factoría, el panel y
        # la colocación; el Placement mundial se deriva al principio de execute.


# ---------------------------------------------------------------------
# ViewProvider
# ---------------------------------------------------------------------


def make_puerta(doc: Any, configuracion: dict[str, Any]) -> Any | None:
    """Crea un PuertaFeature en el documento recibido."""
    if doc is None:
        _get_app().Console.PrintError("[VDO Puerta] No hay documento activo.\n")
        return None

    nombre = configuracion.get("nombre", "Puerta")
    obj = doc.addObject("Part::FeaturePython", nombre)
    PuertaFeature(obj)

    if _get_app().GuiUp:
        # La vista se adjunta desde app/ (F5/F6), no desde core.
        pass

    obj.TipoSistema = configuracion.get("tipo_sistema", "Batiente Vertical")
    obj.TipoMontaje = configuracion.get("tipo_montaje", "Parche")
    obj.SentidoApertura = configuracion.get("sentido_apertura", "Izquierda")
    obj.SistemaApertura = configuracion.get("sistema_apertura",
                                            APERTURA_TIRADOR)
    obj.HardwareSKU = configuracion.get("hardware_sku", "")
    obj.VDO_Vano_ID = configuracion.get("vdo_vano_id", "")
    obj.RecorteIzq = float(configuracion.get("recorte_izq", 0.0))
    obj.RecorteDer = float(configuracion.get("recorte_der", 0.0))
    obj.Ancho = configuracion.get("ancho", 400.0)
    obj.Alto = configuracion.get("alto", 700.0)
    obj.Espesor = configuracion.get("espesor", ESPESOR_DEFAULT)
    obj.VDO_Anclaje = configuracion.get(
        "anclaje", "inferior_izquierda_frente")

    # Posición inicial del objeto: LocalPlacement es la única fuente de la posición (no del
    # desplazamiento de la cara, que va en la geometría). Si la colocación o el panel la fijan
    # después, sustituyen este valor. Las claves pos_* son solo entrada de la factoría.
    local_placement = configuracion.get("local_placement")
    if local_placement is None:
        local_placement = _get_app().Placement(
            _get_app().Vector(float(configuracion.get("pos_x", 0.0)),
                              float(configuracion.get("pos_y", 0.0)),
                              float(configuracion.get("pos_z", 0.0))),
            _get_app().Rotation())
    obj.LocalPlacement = local_placement
    # Vínculo padre-hijo (único escritor: asociar_inserto).
    parent_coco = configuracion.get("parent_coco")
    if parent_coco is not None:
        asociar_inserto(parent_coco, obj)

    doc.recompute()
    _get_app().Console.PrintMessage(
        f"[VDO Puerta] '{nombre}' creado con FeaturePython.\n")
    return obj


__all__ = ["PuertaFeature", "make_puerta"]
