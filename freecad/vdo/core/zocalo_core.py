# =====================================================================
# zocalo_core.py
# Motor del zócalo paramétrico VDO (FeaturePython).
#
# El zócalo NO es un reengrose: es una entidad física independiente que
# reutiliza la primitiva perimetral 2D (distancia_al_canto / largo_tira)
# y la extruye verticalmente en Z.
# =====================================================================

import operator
import sys
from collections.abc import Callable
from typing import Any

from freecad.vdo.core import reengrose_tiras as VDO_RE_TIRAS
from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.core.layout_modelo import AXIS_X, Track
from freecad.vdo.core.layout_resolucion import resolve_layout
from freecad.vdo.core.simbolos import SIMBOLO_MULTIPLICAR
from freecad.vdo.datos.valores import (
    BASE_SEPARACION_FRENTE_DEFAULT,
    MELAMINA_ESTANDAR,
    ZOCALO_DISTANCIA_TRASERA_DEFAULT,
)


class ZocaloError(ValueError):
    """Error de validación del zócalo."""


def mensaje_zocalo(nombre: str, ancho: float, fondo: float, alto: float) -> str:
    """Texto que informa de las medidas de un zócalo al aceptar su panel (R19-04).

    Se llama con las medidas que el objeto tiene al aceptar, no con las de la factoría.
    """
    return (f"[VDO] Zócalo '{nombre}' aceptado ({ancho:.0f} {SIMBOLO_MULTIPLICAR} "
            f"{fondo:.0f} {SIMBOLO_MULTIPLICAR} {alto:.0f} mm).\n")


NOMBRES_BORDE = {
    "frente": "Zocalo_Frente",
    "izquierda": "Zocalo_Lat_Izq",
    "derecha": "Zocalo_Lat_Der",
    "fondo": "Zocalo_Trasero",
}
ROLES_BORDE = {
    "frente": "frente",
    "izquierda": "lateral_izquierdo",
    "derecha": "lateral_derecho",
    "fondo": "trasero",
}
CANTOS_BORDE = {
    "frente": {"norte": "RIG", "sur": "RIG", "este": "RIG", "oeste": "RIG"},
    "izquierda": {"norte": "RIG", "sur": "RIG", "este": "FX", "oeste": "RIG"},
    "derecha": {"norte": "RIG", "sur": "RIG", "este": "RIG", "oeste": "FX"},
    "fondo": {"norte": "FX", "sur": "FX", "este": "FX", "oeste": "FX"},
    "amarre": {"norte": "FX", "sur": "FX", "este": "FX", "oeste": "FX"},
}


# Rango de una medida positiva: lo que acepta la propiedad (PropertyLength, double finito, sin
# tope). Única fuente de ese rango para la UI: el formulario no escribe su propio máximo
# (R15-03). El mínimo de 1 mm es el de la UI y se conserva; el núcleo solo exige > 0.
RANGO_MEDIDA_POSITIVA: tuple[float, float] = (1.0, sys.float_info.max)


# Regla de medida -> (comparación que rechaza el número frente a 0, mensaje).
_REGLAS_MEDIDA: dict[str, tuple[Callable[[float, float], bool], str]] = {
    "positivo": (operator.le, "'{nombre}' debe ser mayor que 0."),
    "no_negativo": (operator.lt, "'{nombre}' no puede ser negativo."),
}


# Any: valor de usuario, se convierte con float() y se valida con la regla.
def _medida(valor: Any, nombre: str, regla: str) -> float:
    rechaza, mensaje = _REGLAS_MEDIDA[regla]
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise ZocaloError(f"Valor inválido para '{nombre}': {valor!r}.") from exc
    if rechaza(numero, 0.0):
        raise ZocaloError(mensaje.format(nombre=nombre))
    return numero


def _validar_parametros(
    # Any: parametros de usuario, se convierten abajo.
    ancho: Any, fondo: Any, alto_zocalo: Any, espesor_tablero: Any,
    distancia_frente: Any, distancia_costados: Any,
    distancia_trasera: Any, tiene_trasera: Any,
    amarres_intermedios: Any,
) -> tuple[float, float, float, float, float, float, float, bool]:
    """Convierte y valida los parámetros de entrada."""
    ancho = _medida(ancho, "ancho", "positivo")
    fondo = _medida(fondo, "fondo", "positivo")
    alto_zocalo = _medida(alto_zocalo, "alto_zocalo", "positivo")
    espesor = _medida(espesor_tablero, "espesor_tablero", "positivo")
    dist_frente = _medida(distancia_frente, "distancia_frente", "no_negativo")
    dist_costados = _medida(
        distancia_costados, "distancia_costados", "no_negativo")
    dist_trasera = _medida(
        distancia_trasera, "distancia_trasera", "no_negativo")
    tiene_trasera = bool(tiene_trasera)
    try:
        amarres = int(amarres_intermedios)
    except (TypeError, ValueError) as exc:
        raise ZocaloError(
            f"Valor inválido para 'amarres_intermedios': "
            f"{amarres_intermedios!r}.") from exc
    if amarres < 0:
        raise ZocaloError("'amarres_intermedios' no puede ser negativo.")
    return (ancho, fondo, alto_zocalo, espesor, dist_frente,
            dist_costados, dist_trasera, tiene_trasera)


def _validar_distancias(
    ancho: float, fondo: float, espesor: float, dist_frente: float, dist_costados: float,
    dist_trasera: float, tiene_trasera: bool,
) -> None:
    """Comprueba que las distancias dejan el zócalo dentro del mueble."""
    if dist_frente + espesor > fondo + 1e-9:
        raise ZocaloError(
            "La distancia frontal deja el zócalo fuera del fondo del mueble.")
    if dist_costados + espesor > ancho / 2.0 + 1e-9:
        raise ZocaloError(
            "La distancia a los costados deja el zócalo sin luz interior.")
    if tiene_trasera:
        if dist_trasera + espesor > fondo + 1e-9:
            raise ZocaloError(
                "La distancia trasera deja el zócalo fuera del fondo.")
        if dist_frente + 2.0 * espesor >= fondo - dist_trasera - 1e-9:
            raise ZocaloError(
                "Las tiras frontal y trasera se solapan en el fondo.")


def _bordes_zocalo(
    espesor: float, dist_frente: float, dist_costados: float, dist_trasera: float,
    tiene_trasera: bool,
) -> dict[str, dict[str, Any]]:
    """Describe los cuatro bordes del zócalo para el generador de tiras."""
    return {
        "frente": {
            "activo": True,
            "ancho": espesor,
            "distancia_al_canto": dist_frente,
            "largo_tira": "punta_a_punta",
            "espesor": espesor,
        },
        "izquierda": {
            "activo": True,
            "ancho": espesor,
            "distancia_al_canto": dist_costados,
            "largo_tira": "marco_interior",
            "espesor": espesor,
        },
        "derecha": {
            "activo": True,
            "ancho": espesor,
            "distancia_al_canto": dist_costados,
            "largo_tira": "marco_interior",
            "espesor": espesor,
        },
        "fondo": {
            "activo": tiene_trasera,
            "ancho": espesor,
            "distancia_al_canto": dist_trasera,
            "largo_tira": "marco_interior",
            "espesor": espesor,
        },
    }


def _tiras_zocalo(
    ancho: float, fondo: float, bordes: dict[str, dict[str, Any]], espesor: float,
) -> tuple[list[dict[str, Any]], Any, Any, Any, Any]:
    """Genera las tiras y mide el hueco interior entre laterales y tiras."""
    tiras = VDO_RE_TIRAS.generar_tiras_perimetrales(
        ancho, fondo, bordes, espesor, "vertical_domina")
    por_borde = {tira["borde"]: tira for tira in tiras}
    for borde in ("frente", "izquierda", "derecha"):
        if borde not in por_borde:
            raise ZocaloError(
                f"No se pudo generar la tira obligatoria '{borde}'.")

    frente = por_borde["frente"]
    izquierda = por_borde["izquierda"]
    derecha = por_borde["derecha"]
    trasera = por_borde.get("fondo")

    rib_y0 = frente["y"] + frente["h"]
    rib_y1 = trasera["y"] if trasera else fondo
    if rib_y1 <= rib_y0 + 1e-9:
        raise ZocaloError(
            "No hay profundidad útil entre la tira frontal y la trasera.")

    interior_izq = izquierda["x"] + izquierda["w"]
    interior_der = derecha["x"]
    luz = interior_der - interior_izq
    if luz <= 0:
        raise ZocaloError("No hay luz interior entre los laterales.")
    return tiras, rib_y0, rib_y1, interior_izq, interior_der


def _amarres_intermedios(
    # Any: entero de usuario y luces de tiras (valores de diccionario sin tipo fijo).
    amarres_intermedios: Any, interior_izq: Any, interior_der: Any,
    rib_y0: Any, rib_y1: Any, espesor: float,
) -> list[dict[str, Any]]:
    """Calcula los amarres intermedios horizontales del zócalo."""
    amarres: list[dict[str, Any]] = []
    if amarres_intermedios:
        hueco_w = max(0.0, interior_der - interior_izq)
        hueco_h = max(0.0, rib_y1 - rib_y0)
        if hueco_w <= 0 or hueco_h <= 0:
            raise ZocaloError(
                "No hay hueco interior para los amarres intermedios.")
        columnas = [Track(f"col_{i + 1}") for i in range(amarres_intermedios + 1)]
        filas = [Track("fila_1")]
        layout_zocalo = Layout(columns=columnas, rows=filas)
        resuelto = resolve_layout(
            layout_zocalo, hueco_w, hueco_h, espesor, reengroses=None)
        for indice, pieza in enumerate(
                [p for p in resuelto.pieces
                 if getattr(p, "axis", None) == AXIS_X
                 and str(getattr(p, "path", "")).startswith("x")],
                start=1):
            x0 = interior_izq + float(pieza.x)
            amarres.append({
                "nombre": f"Zocalo_Amarre_{indice:02d}",
                "rol": "amarre",
                "borde": "amarre",
                "x": float(x0),
                "y": float(rib_y0),
                "w": float(pieza.w),
                "h": float(hueco_h),
                "d": float(espesor),
                "espesor": float(espesor),
            })
    return amarres


def _piezas_zocalo(
    tiras: list[dict[str, Any]], amarres: list[dict[str, Any]], alto_zocalo: float,
    espesor: float, material_ref: str,
) -> list[dict[str, Any]]:
    """Convierte tiras y amarres en piezas de corte."""
    piezas: list[dict[str, Any]] = []
    for tira in tiras:
        borde = tira["borde"]
        piezas.append({
            "nombre": NOMBRES_BORDE[borde],
            "tipo": "panel",
            "rol": ROLES_BORDE[borde],
            "borde": borde,
            "orientacion": "vertical",
            "largo": float(tira["largo"]),
            "ancho": float(alto_zocalo),
            "espesor": float(espesor),
            "cantidad": 1,
            "material_ref": material_ref,
            "cantos": dict(CANTOS_BORDE[borde]),
            "grupo": "",
            "operacion": "Cantear por separado",
            "largo_tira": tira["largo_tira"],
            "distancia_al_canto": tira["distancia_al_canto"],
        })

    for amarre in amarres:
        piezas.append({
            "nombre": amarre["nombre"],
            "tipo": "panel",
            "rol": "amarre",
            "borde": "amarre",
            "orientacion": "vertical",
            "largo": float(max(amarre["w"], amarre["h"])),
            "ancho": float(alto_zocalo),
            "espesor": float(espesor),
            "cantidad": 1,
            "material_ref": material_ref,
            "cantos": dict(CANTOS_BORDE["amarre"]),
            "grupo": "",
            "operacion": "Cantear por separado",
            "largo_tira": "punta_a_punta",
            "distancia_al_canto": 0.0,
        })
    return piezas


def _resumen_zocalo(
    ancho: float, fondo: float, alto_zocalo: float, espesor: float, tiene_trasera: bool,
    piezas: list[dict[str, Any]],
) -> str:
    """Texto de resumen del zócalo y sus piezas."""
    lineas = [
        f"Zócalo: {ancho:.0f} {SIMBOLO_MULTIPLICAR} {fondo:.0f} {SIMBOLO_MULTIPLICAR} "
        f"{alto_zocalo:.0f} mm "
        f"(e={espesor:.0f}, trasera={'sí' if tiene_trasera else 'no'})"
    ]
    for pieza in piezas:
        lineas.append(
            f"{pieza['nombre']}: {pieza['largo']:.1f} {SIMBOLO_MULTIPLICAR} "
            f"{pieza['ancho']:.1f} {SIMBOLO_MULTIPLICAR} {pieza['espesor']:.0f} mm "
            f"({pieza['largo_tira']}, "
            f"canto={pieza['distancia_al_canto']:.1f})")
    return "\n".join(lineas)


def calcular_geometria_zocalo(
    # Any: parametros de usuario, validados en _validar_parametros.
    ancho: Any, fondo: Any, alto_zocalo: Any, espesor_tablero: Any,
    distancia_frente: Any = BASE_SEPARACION_FRENTE_DEFAULT,
    distancia_costados: Any = 0.0,
    distancia_trasera: Any = ZOCALO_DISTANCIA_TRASERA_DEFAULT,
    tiene_trasera: Any = True,
    amarres_intermedios: Any = 0,
    material_ref: str = MELAMINA_ESTANDAR,
) -> dict[str, Any]:
    """Calcula tiras, amarres y despiece del zócalo (sin FreeCAD).

    Coordenadas del tablero: X = ancho del mueble, Y = fondo del mueble.
    Las tiras se extruyen después de Z=0 a Z=AltoZocalo.
    """
    (ancho, fondo, alto_zocalo, espesor, dist_frente, dist_costados,
     dist_trasera, tiene_trasera) = _validar_parametros(
        ancho, fondo, alto_zocalo, espesor_tablero, distancia_frente,
        distancia_costados, distancia_trasera, tiene_trasera,
        amarres_intermedios)
    _validar_distancias(ancho, fondo, espesor, dist_frente, dist_costados,
                        dist_trasera, tiene_trasera)
    bordes = _bordes_zocalo(espesor, dist_frente, dist_costados,
                            dist_trasera, tiene_trasera)
    tiras, rib_y0, rib_y1, interior_izq, interior_der = _tiras_zocalo(
        ancho, fondo, bordes, espesor)
    amarres = _amarres_intermedios(amarres_intermedios, interior_izq,
                                   interior_der, rib_y0, rib_y1, espesor)
    piezas = _piezas_zocalo(tiras, amarres, alto_zocalo, espesor,
                            material_ref)
    return {
        "tiras": tiras,
        "amarres": amarres,
        "piezas": piezas,
        "resumen": _resumen_zocalo(ancho, fondo, alto_zocalo, espesor,
                                   tiene_trasera, piezas),
        "bordes": bordes,
    }
