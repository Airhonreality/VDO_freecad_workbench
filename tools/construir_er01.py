#!/usr/bin/env python3
"""Reconstruye el mueble de referencia ER-01 sin interfaz gráfica y lo comprueba.

Uso (un solo comando):
    freecadcmd tools/construir_er01.py [ruta_salida.FCStd]

Por defecto la salida es /tmp/er01_script.FCStd. El script no escribe en el repositorio ni en
el Escritorio: la referencia se abre desde una copia temporal que se borra al terminar.

Cómo construye (el mismo camino que la GUI, ui/coco_unified_task.py):
  - Cada COCO lleva su layout real: core/layout_matriz (Layout, set_split, dumps).
  - Puertas y cajones dentro de COCO van por cad/insertos_celda (construir_puerta_en_celda y
    construir_cajones_en_celda), con x, z, w y h de resolve_layout sobre la cavidad interior.
    Ningún inserto de COCO recibe coordenadas a mano.
  - Las fachadas de panel van por construir_fachada_panel_en_celda (Y = -espesor).
  - Las piezas fuera de COCO tienen su posición declarada en PIEZAS_FUERA.

Declaraciones al inicio del script:
  COCOS, CONTENIDO, PIEZAS_FUERA    la geometría que se construye
  CAJON_CFG                         ProfLibre, AltoFrente y AltoCaja explícitos (valores de r37)
  CONFIGURACION_DISTINTA_GUI        parámetros que el script fija y la GUI toma por defecto
  INTENCIONADAS                     piezas cuya caja difiere de r37, con su motivo
  ESPERADO                          conteos esperados

Código de salida: 0 solo si los conteos cuadran, las cajas cuadran (sin diferencias sin declarar,
sin declaraciones obsoletas y sin piezas que falten o sobren) y no hay ningún par con solape.
1 si falla alguna comprobación. 2 si la construcción no se completa.

Marcas en los comentarios:
  AMBIGUO: la receta no fija el valor sin duda, o hay dos fuentes que no coinciden.
  SUPUESTO: valor no medido ni validado (ver DECISIONES.md: S6, S7 y D-49).
"""

import os
import re
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFERENCIA = "/home/javi/Escritorio/VDO_referencia_ER01/ER01_referencia_r37.FCStd"
SALIDA_DEFECTO = "/tmp/er01_script.FCStd"
TOL = 1.0  # mm: tolerancia por eje de caja
ESPESOR = 18.0  # mm, espesor del tablero (receta, ronda 20)
ESPESOR_ENTERO = 18  # las factorías de COCO, puerta y zócalo esperan entero (Espesor es PropertyInteger)
FONDO_COCO = 580.0  # mm, fondo del módulo COCO


def log(msg=""):
    print(msg, flush=True)


sys.path.insert(0, REPO)

try:
    import FreeCAD as App  # noqa: E402
    import freecad as _paquete_freecad  # noqa: E402

    # Como tests/soporte/freecad_repo.py: que freecad.vdo resuelva a ESTE repo y no a una copia
    # instalada de VDO en el perfil del usuario.
    _ruta_repo = os.path.join(REPO, "freecad")
    _paquete_freecad.__path__ = [_ruta_repo] + [
        p for p in _paquete_freecad.__path__ if p != _ruta_repo]

    from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion  # noqa: E402
    from freecad.vdo.cad.insertos_celda import (  # noqa: E402
        construir_cajones_en_celda,
        construir_fachada_panel_en_celda,
        construir_puerta_en_celda,
    )
    from freecad.vdo.core.layout_matriz import Layout  # noqa: E402
    from freecad.vdo.core.layout_modelo import AXIS_X, AXIS_Y, cavidad_interior  # noqa: E402
    from freecad.vdo.core.layout_resolucion import (  # noqa: E402
        resolve_layout,
        subdividir_por_posiciones,
    )
    from freecad.vdo.core.solapes_solidos import solape_significativo  # noqa: E402
    from freecad.vdo.creacion import crear_modulo_interactivo  # noqa: E402
except ImportError as _exc:
    print(f"[ER-01] ERROR: no se puede importar freecad.vdo desde {REPO}: {_exc}", flush=True)
    sys.exit(2)


# ======================================================================
# DECLARACIONES
# ======================================================================

# Cajones (r37): ProfLibre 560, AltoFrente 225, AltoCaja 120. La GUI toma otros por defecto
# (ver CONFIGURACION_DISTINTA_GUI). Van explícitos para que el resultado no dependa del default.
CAJON_CFG = {"prof_libre": 560.0, "alto_frente": 225.0, "alto_caja": 120.0}

# Puertas dentro de COCO: Embebida, como en la receta y en r37.
PUERTA_INFERIOR = {"tipo_sistema": "Batiente Vertical", "tipo_montaje": "Embebida",
                   "sentido_apertura": "Izquierda", "sistema_apertura": "tirador",
                   "espesor": ESPESOR_ENTERO}
# Cajón con corredera oculta, una unidad por celda.
CAJON_BASE = {"cantidad": 1, "corredera": "Oculta", "apertura": "Tirador", **CAJON_CFG}

# COCO del mueble. posicion = (X, Z) en mundo; Y es 0 para todos. Las X de la fila inferior
# son el ΔX de la receta (D-47: cada COCO empieza donde acaba el anterior).
# layout: ("unica",) | ("dividida", "X"|"Y", n) | ("posiciones", "p1;p2;...") (baldas en Y).
COCOS = [
    {"nombre": "COCO_4C", "posicion": (0.0, 100.0), "ancho": 1070.0, "alto": 780.0,
     "layout": ("dividida", "X", 2)},
    {"nombre": "COCO_4C_001", "posicion": (1070.0, 100.0), "ancho": 955.0, "alto": 780.0,
     "layout": ("dividida", "Y", 2)},
    {"nombre": "COCO_4C_002", "posicion": (2025.0, 100.0), "ancho": 975.0, "alto": 780.0,
     "layout": ("unica",)},
    {"nombre": "COCO_4C_003", "posicion": (3000.0, 100.0), "ancho": 975.0, "alto": 780.0,
     "layout": ("unica",)},
    {"nombre": "COCO_4C_004", "posicion": (3975.0, 100.0), "ancho": 955.0, "alto": 780.0,
     "layout": ("dividida", "Y", 2)},
    {"nombre": "COCO_4C_005", "posicion": (4930.0, 100.0), "ancho": 1070.0, "alto": 780.0,
     "layout": ("dividida", "X", 2)},
    # Columna izquierda, parte superior (Z 898). Baldas 400, 800 y 1606: las tres de r37
    # (la nota de encargo decía 400 y 800; r37 tiene 1606 y las 16 subdivisiones lo cuentan).
    {"nombre": "COCO_4C_006", "posicion": (565.0, 898.0), "ancho": 508.0, "alto": 2250.0,
     "layout": ("posiciones", "400;800;1606")},
    {"nombre": "COCO_4C_008", "posicion": (1073.0, 898.0), "ancho": 1035.0, "alto": 1590.0,
     "layout": ("dividida", "Y", 4)},
    {"nombre": "COCO_4C_009", "posicion": (3892.0, 898.0), "ancho": 1035.0, "alto": 1590.0,
     "layout": ("dividida", "Y", 4)},
    {"nombre": "COCO_4C_007", "posicion": (4927.0, 898.0), "ancho": 508.0, "alto": 2250.0,
     "layout": ("posiciones", "400;800;1606")},
]

# Insertos dentro de cada COCO. "hoja" es el índice de la celda hoja en el orden (Z, X) que da
# resolve_layout. Fachada: envolvente exterior del COCO (nominal -espesor), sin hoja.
CONTENIDO = {
    "COCO_4C": [
        {"tipo": "puerta", "hoja": 0, "cfg": dict(PUERTA_INFERIOR, nombre="Puerta")},
        {"tipo": "puerta", "hoja": 1, "cfg": dict(PUERTA_INFERIOR, nombre="Puerta_001")},
    ],
    "COCO_4C_001": [  # nicho con dos cajones, uno por fila
        {"tipo": "cajon", "hoja": 0, "cfg": dict(CAJON_BASE, nombre="Cajon_Oculta")},
        {"tipo": "cajon", "hoja": 1, "cfg": dict(CAJON_BASE, nombre="Cajon_Oculta_001")},
    ],
    "COCO_4C_002": [  # celda única con un cajón
        {"tipo": "cajon", "hoja": 0, "cfg": dict(CAJON_BASE, nombre="Cajon_Oculta_002")},
    ],
    "COCO_4C_003": [
        {"tipo": "cajon", "hoja": 0, "cfg": dict(CAJON_BASE, nombre="Cajon_Oculta_003")},
    ],
    "COCO_4C_004": [  # nicho con dos cajones, uno por fila
        {"tipo": "cajon", "hoja": 0, "cfg": dict(CAJON_BASE, nombre="Cajon_Oculta_004")},
        {"tipo": "cajon", "hoja": 1, "cfg": dict(CAJON_BASE, nombre="Cajon_Oculta_005")},
    ],
    "COCO_4C_005": [
        {"tipo": "puerta", "hoja": 0, "cfg": dict(PUERTA_INFERIOR, nombre="Puerta_002")},
        {"tipo": "puerta", "hoja": 1, "cfg": dict(PUERTA_INFERIOR, nombre="Puerta_003")},
    ],
    "COCO_4C_008": [
        # SUPUESTO S6: fresado de surcos (N, ancho, profundidad) de la fachada.
        {"tipo": "fachada", "cfg": {"nombre": "Fachada_Principal", "fresado": (3, 10.0, 5.0)}},
    ],
    "COCO_4C_009": [
        {"tipo": "fachada", "cfg": {"nombre": "Fachada_Principal_001", "fresado": (3, 10.0, 5.0)}},
    ],
}

# Piezas fuera de COCO: posicion = (X, Y, Z) en mundo, sacada de r37 donde la receta no la fija.
PIEZAS_FUERA = [
    {"nombre": "Zocalo", "clave": "zocalo", "posicion": (0.0, 0.0, 0.0),
     "cfg": {"nombre": "Zocalo", "ancho": 6000.0, "fondo": 580.0, "alto_zocalo": 100.0,
             "espesor_tablero": 18, "distancia_frente": 0.0, "distancia_costados": 0.0,
             "distancia_trasera": 0.0},
     "motivo": "zócalo a Z 0 (receta, ronda 20); distancias 0 como r37 (AMBIGUO: la receta no las fija)"},
    {"nombre": "Panel_Base", "clave": "panel_estandar", "posicion": (0.0, 0.0, 880.0),
     "cfg": {"nombre": "Panel_Base", "orientacion": "horizontal", "usar_params": False,
             "largo": 6000.0, "ancho": 580.0, "espesor": 18.0},
     "motivo": "encimera: Z 880 a 898 (receta, ronda 34)"},
    {"nombre": "Panel_Base_001", "clave": "panel_estandar", "posicion": (0.0, 0.0, 898.0),
     "cfg": {"nombre": "Panel_Base_001", "orientacion": "vertical", "usar_params": False,
             "largo": 2250.0, "ancho": 565.0, "espesor": 18.0},
     "fresado": (4, 6.0, 8.0),  # SUPUESTO S6: 4 surcos 6x8
     "motivo": "columna izquierda, 565 de ancho (receta r34)"},
    {"nombre": "Panel_Base_002", "clave": "panel_estandar", "posicion": (5435.0, 0.0, 898.0),
     "cfg": {"nombre": "Panel_Base_002", "orientacion": "vertical", "usar_params": False,
             "largo": 2250.0, "ancho": 565.0, "espesor": 18.0},
     "fresado": (4, 6.0, 8.0),  # SUPUESTO S6
     "motivo": "columna derecha, 565 de ancho (receta r34)"},
    {"nombre": "Panel_Base_004", "clave": "panel_estandar", "posicion": (1073.0, 0.0, 2488.0),
     "cfg": {"nombre": "Panel_Base_004", "orientacion": "horizontal", "usar_params": False,
             "largo": 3854.0, "ancho": 580.0, "espesor": 18.0},
     "motivo": "travesaño: Z 2488 a 2506, desde X 1073 (receta r34)"},
    {"nombre": "Panel_Base_003", "clave": "panel_estandar", "posicion": (0.0, 0.0, 3148.0),
     "cfg": {"nombre": "Panel_Base_003", "orientacion": "horizontal", "usar_params": False,
             "largo": 6000.0, "ancho": 580.0, "espesor": 18.0},
     "motivo": "tapa: Z 3148 a 3166 (receta r35)"},
    {"nombre": "Puerta_004", "clave": "puerta", "posicion": (1073.0, 18.0, 2524.0),
     "cfg": {"nombre": "Puerta_004", "tipo_sistema": "Basculante Horizontal",
             "tipo_montaje": "Embebida", "sentido_apertura": "Hacia Arriba",
             "sistema_apertura": "tirador", "ancho": 1035.0, "alto": 580.0,
             "espesor": 18},
     "motivo": "basculante Y 18 (r37); ancho 1035 y no 1036 de r37, por simetría con Puerta_005"},
    {"nombre": "Puerta_005", "clave": "puerta", "posicion": (3892.0, 18.0, 2524.0),
     "cfg": {"nombre": "Puerta_005", "tipo_sistema": "Basculante Horizontal",
             "tipo_montaje": "Embebida", "sentido_apertura": "Hacia Arriba",
             "sistema_apertura": "tirador", "ancho": 1035.0, "alto": 580.0,
             "espesor": 18},
     "motivo": "basculante Y 18 (r37); con 1036 solapaba 1 mm COCO_4C_007 (X 3892 + 1036 > 4927)"},
    {"nombre": "Puerta_006", "clave": "puerta", "posicion": (2109.0, 0.0, 2524.0),
     "cfg": {"nombre": "Puerta_006", "tipo_sistema": "Batiente Vertical",
             "tipo_montaje": "Embebida", "sentido_apertura": "Izquierda",
             "sistema_apertura": "tirador", "ancho": 445.0, "alto": 590.0,
             "espesor": 18},
     "props": {"Relleno": "Vidrio", "AnchoMarco": 40.0, "PosicionesBaldas": "300"},
     "motivo": "vidrio: marco 40, balda a 300 (receta r34, punto 11)"},
    {"nombre": "Puerta_007", "clave": "puerta", "posicion": (2555.0, 0.0, 2524.0),
     "cfg": {"nombre": "Puerta_007", "tipo_sistema": "Batiente Vertical",
             "tipo_montaje": "Embebida", "sentido_apertura": "Izquierda",
             "sistema_apertura": "tirador", "ancho": 445.0, "alto": 590.0,
             "espesor": 18},
     "props": {"Relleno": "Vidrio", "AnchoMarco": 40.0, "PosicionesBaldas": "300"},
     "motivo": "vidrio: marco 40, balda a 300 (receta r34, punto 11)"},
    {"nombre": "Puerta_008", "clave": "puerta", "posicion": (3001.0, 0.0, 2524.0),
     "cfg": {"nombre": "Puerta_008", "tipo_sistema": "Batiente Vertical",
             "tipo_montaje": "Embebida", "sentido_apertura": "Izquierda",
             "sistema_apertura": "tirador", "ancho": 445.0, "alto": 590.0,
             "espesor": 18},
     "props": {"Relleno": "Vidrio", "AnchoMarco": 40.0, "PosicionesBaldas": "300"},
     "motivo": "vidrio: marco 40, balda a 300 (receta r34, punto 11)"},
    {"nombre": "Puerta_009", "clave": "puerta", "posicion": (3447.0, 0.0, 2524.0),
     "cfg": {"nombre": "Puerta_009", "tipo_sistema": "Batiente Vertical",
             "tipo_montaje": "Embebida", "sentido_apertura": "Izquierda",
             "sistema_apertura": "tirador", "ancho": 445.0, "alto": 590.0,
             "espesor": 18},
     "props": {"Relleno": "Vidrio", "AnchoMarco": 40.0, "PosicionesBaldas": "300"},
     "motivo": "vidrio: marco 40, balda a 300 (receta r34, punto 11)"},
]

# Parámetros que el script fija y que la GUI toma por defecto de otra fuente. No afectan al
# código de salida: quedan documentados aquí y se imprimen en el informe.
CONFIGURACION_DISTINTA_GUI = [
    {"parametro": "ProfLibre (cajones)", "script": "560",
     "gui": "580 (FondoModulo del COCO)",
     "motivo": "valor de r37; la GUI toma el fondo del COCO si no se fija"},
    {"parametro": "AltoFrente (cajones)", "script": "225",
     "gui": "altura de la torre: 363 con dos filas, 744 con una",
     "motivo": "valor de r37; el frente de 225 mm no ocupa toda la celda"},
    {"parametro": "AltoCaja (cajones)", "script": "120",
     "gui": "90 (ALTO_CAJA_COCO)",
     "motivo": "valor de r37 y del manifiesto del cajón de comando"},
    {"parametro": "tipo_montaje (puertas)", "script": "Embebida",
     "gui": "lo elige el usuario por celda (default del adaptador: Parche)",
     "motivo": "montaje de la receta y de r37"},
]

# Piezas cuya caja (tolerancia 1 mm por eje) difiere de r37 a propósito. Clave: nombre de la
# pieza en r37. Valor: motivo. Si una entrada deja de diferir, el script falla (tabla obsoleta).
# En r37 todas estas piezas solapaban sólidos de su propio COCO (solapes_ref de la investigación).
# Nombres de r37: los cajones van sin el _01 del adaptador (ver _alias_r37).
INTENCIONADAS = {
    "Puerta": "celda resuelta del COCO (508 x 744, divisor 18); r37 tenía 534 x 700 a mano en X 0, Z 100",
    "Puerta_001": "celda resuelta de COCO_4C (508 x 744 en X 544); r37 tenía 534 x 700 en X 536",
    "Puerta_002": "celda resuelta de COCO_4C_005 (508 x 744 en X 4948); r37 tenía 534 x 700 en X 4930",
    "Puerta_003": "celda resuelta de COCO_4C_005 (508 x 744 en X 5474); r37 tenía 534 x 700 en X 5466",
    "Cajon_Oculta": "fila inferior de COCO_4C_001: Z +18 (cavidad interior de la celda) y frente de 18 delante del COCO (Y -18)",
    "Cajon_Oculta_001": "fila superior de COCO_4C_001: Z 499 (celda de 363 con divisor 18) en lugar de 323 (paso fijo de 223 de r37); Z +18 y frente Y -18 como Cajon_Oculta",
    "Cajon_Oculta_002": "celda única de COCO_4C_002: Z +18 (cavidad interior) y frente Y -18",
    "Cajon_Oculta_003": "celda única de COCO_4C_003: Z +18 (cavidad interior) y frente Y -18",
    "Cajon_Oculta_004": "fila inferior de COCO_4C_004: Z +18 (cavidad interior) y frente Y -18",
    "Cajon_Oculta_005": "fila superior de COCO_4C_004: Z 499 (celda de 363 con divisor 18) en lugar de 323; frente Y -18",
    "Fachada_Principal": "delante del COCO (Y -espesor, regla de posicion_fachada_panel); r37 la tenía en Y 0 a 18",
    "Fachada_Principal_001": "delante del COCO (Y -espesor, regla de posicion_fachada_panel); r37 la tenía en Y 0 a 18",
}

# Conteos esperados por tipo (ver contar()).
ESPERADO = {
    "total de piezas": 34, "COCO": 10, "cajones": 6, "puertas inferiores": 4,
    "nichos sin puerta": 2,
    # Cambió respecto a 16: los layouts reales de COCO_4C, COCO_4C_005, COCO_4C_001 y
    # COCO_4C_004 tienen un divisor cada uno (+4 subdivisiones). No se fuerza el 16.
    "baldas (subdivisiones)": 20,
    "vidrios": 4, "basculantes": 2,
    "paneles fresados": 4, "tapa": 1, "encimera": 1, "travesaño": 1, "zócalo": 1,
}


# ======================================================================
# CONSTRUCCIÓN
# ======================================================================

def _capa(spec, ancho, alto):
    """Layout del COCO (dumps) según la declaración de COCOS."""
    capa = Layout()
    if spec[0] == "unica":
        return capa.dumps()
    if spec[0] == "dividida":
        eje = AXIS_X if spec[1] == "X" else AXIS_Y
        capa.set_split(capa.get_cell(0, 0), eje, spec[2])
        return capa.dumps()
    if spec[0] == "posiciones":
        # Posiciones de baldas en mm desde la cara inferior interior del vano (D-23).
        celda = capa.get_cell(0, 0)
        subdividir_por_posiciones(capa, celda.label, spec[1], AXIS_Y,
                                  ancho - 2 * ESPESOR, alto - 2 * ESPESOR, ESPESOR)
        return capa.dumps()
    raise ValueError(f"layout desconocido: {spec!r}")


def colocar(doc, obj, x, y, z):
    """Coloca un COCO o una pieza fuera de COCO con su anclaje en (x, y, z), mundo.

    Igual que placement.py: preparar_colocacion + aplicar_colocacion. Solo se usa para COCO y
    para piezas fuera de COCO; los insertos de COCO van por cad/insertos_celda.
    """
    plan = preparar_colocacion(obj)
    aplicar_colocacion(obj, App.Vector(x, y, z), plan)
    doc.recompute()
    return obj


def coco(doc, entrada):
    ancho, alto = entrada["ancho"], entrada["alto"]
    obj = crear_modulo_interactivo("coco_4c", {
        "nombre": entrada["nombre"], "ancho": ancho, "alto": alto,
        "fondo_modulo": FONDO_COCO, "espesor": ESPESOR_ENTERO,
        "divisiones": _capa(entrada["layout"], ancho, alto),
    })
    x, z = entrada["posicion"]
    return colocar(doc, obj, x, 0.0, z)


def pieza_fuera(doc, entrada):
    """Pieza fuera de COCO con la posición de PIEZAS_FUERA."""
    obj = crear_modulo_interactivo(entrada["clave"], dict(entrada["cfg"]))
    for clave, valor in entrada.get("props", {}).items():
        setattr(obj, clave, valor)
    if entrada.get("fresado"):
        surcos, ancho_surco, prof = entrada["fresado"]
        obj.VDO_Fresado_Surcos = surcos
        obj.VDO_Fresado_AnchoSurco = ancho_surco
        obj.VDO_Fresado_Profundidad = prof
    doc.recompute()
    x, y, z = entrada["posicion"]
    return colocar(doc, obj, x, y, z)


def _hojas(coco_obj):
    """Celdas hoja resueltas del COCO, en orden (Z, X).

    Igual que la GUI: resolve_layout sobre la cavidad interior del COCO (espesor en cada cara).
    """
    cavidad = cavidad_interior(float(coco_obj.Alto), float(coco_obj.Ancho),
                               float(coco_obj.Espesor))
    layout = Layout.loads(coco_obj.VDO_Divisiones)
    resuelto = resolve_layout(layout, cavidad["ancho"], cavidad["alto"],
                              float(coco_obj.Espesor))
    hojas = [celda for celda in resuelto.walk_cells() if not celda.children]
    return sorted(hojas, key=lambda celda: (celda.nominal_z, celda.nominal_x))


def _alias_r37():
    """Nombre que el adaptador da a cada cajón -> nombre de r37.

    El adaptador añade _01 al nombre del cajón (una unidad por celda) y FreeCAD no permite
    renombrar un objeto (Name es de solo lectura). La comparación por nombre usa esta tabla;
    sale de CONTENIDO, así que no hay una segunda lista que mantener.
    """
    return {f"{e['cfg']['nombre']}_01": e["cfg"]["nombre"]
            for entradas in CONTENIDO.values() for e in entradas if e["tipo"] == "cajon"}


def _insertar_contenido(doc, coco_obj, contenido):
    """Inserta puertas, cajones y fachadas de un COCO.

    Mismo camino que CocoUnifiedTaskPanel._insertar_hijos_vanos: cada celda hoja con su
    nominal_x, nominal_z, w y h de resolve_layout, y vdo_vano_id = id de la celda.
    """
    hojas = _hojas(coco_obj)
    for entrada in contenido:
        if entrada["tipo"] == "fachada":
            cfg = dict(entrada["cfg"])
            fresado = cfg.pop("fresado")
            panel = construir_fachada_panel_en_celda(
                coco_obj, cfg, -ESPESOR, -ESPESOR,
                float(coco_obj.Ancho), float(coco_obj.Alto))
            surcos, ancho_surco, prof = fresado
            panel.VDO_Fresado_Surcos = surcos
            panel.VDO_Fresado_AnchoSurco = ancho_surco
            panel.VDO_Fresado_Profundidad = prof
            doc.recompute()
            continue
        celda = hojas[entrada["hoja"]]
        x, z = float(celda.nominal_x), float(celda.nominal_z)
        w, h = float(celda.w), float(celda.h)
        cfg = dict(entrada["cfg"], vdo_vano_id=celda.id)
        if entrada["tipo"] == "puerta":
            construir_puerta_en_celda(coco_obj, cfg, x, z, w, h,
                                      recorte_izq=0.0, recorte_der=0.0,
                                      adjuntar_vista=None)
            doc.recompute()
        elif entrada["tipo"] == "cajon":
            construir_cajones_en_celda(coco_obj, cfg, x, z, w, h, adjuntar_vista=None)
            doc.recompute()
        else:
            raise ValueError(f"tipo de inserto desconocido: {entrada['tipo']!r}")


def construir(doc):
    App.setActiveDocument(doc.Name)
    cocos = {}
    for entrada in COCOS:
        cocos[entrada["nombre"]] = coco(doc, entrada)
    for entrada in COCOS:
        _insertar_contenido(doc, cocos[entrada["nombre"]], CONTENIDO.get(entrada["nombre"], []))
    for entrada in PIEZAS_FUERA:
        pieza_fuera(doc, entrada)
    doc.recompute()


# ======================================================================
# COMPROBACIONES
# ======================================================================

def _piezas(doc):
    """Objetos con forma sólida del documento (COCO incluido, sin hojas Params)."""
    salida = []
    for o in doc.Objects:
        if not o.TypeId.startswith("Part::"):
            continue
        if not hasattr(o, "Shape") or o.Shape.isNull():
            continue
        salida.append(o)
    return salida


def _padre(obj):
    return getattr(getattr(obj, "ParentCOCO", None), "Name", None)


def _posiciones_puerta(puerta):
    texto = str(getattr(puerta, "PosicionesBaldas", "") or "").strip()
    return [t for t in texto.split(";") if t.strip()]


def _baldas_coco(coco_obj):
    m = re.search(r"Paneles internos:\s*(\d+)", str(getattr(coco_obj, "ResumenEspacios", "")))
    return int(m.group(1)) if m else 0


def _centro_x(obj):
    bb = obj.Shape.BoundBox
    return (bb.XMin + bb.XMax) / 2.0


def contar(doc):
    """Conteos por tipo. Cada tipo sale de atributos del módulo, no del nombre."""
    piezas = _piezas(doc)
    cocos = [o for o in piezas if hasattr(o, "VDO_Divisiones")]
    cajones = [o for o in piezas if hasattr(o, "TipoCorredera")]
    puertas = [o for o in piezas if hasattr(o, "TipoSistema")]
    paneles = [o for o in piezas if hasattr(o, "VDO_Fresado_Surcos")]
    zocalos = [o for o in piezas if hasattr(o, "AltoZocalo")]
    inferiores = [p for p in puertas if _padre(p) is not None]
    vidrios = [p for p in puertas if str(getattr(p, "Relleno", "")) == "Vidrio"]
    basculantes = [p for p in puertas if str(p.TipoSistema).startswith("Basculante")]
    fresados = [p for p in paneles if int(p.VDO_Fresado_Surcos) > 0]
    # "Nicho sin puerta": COCO inferior sin puerta con un único cajón centrado en X
    # (criterio de la verificación de r25).
    nichos = 0
    for c in cocos:
        if any(_padre(p) == c.Name for p in inferiores):
            continue
        hijos = [k for k in cajones if _padre(k) == c.Name]
        if len(hijos) == 1 and abs(_centro_x(hijos[0]) - _centro_x(c)) <= TOL:
            nichos += 1
    baldas = sum(_baldas_coco(c) for c in cocos) + sum(len(_posiciones_puerta(v)) for v in vidrios)
    nombres = {p.Name for p in paneles}
    return {
        "total de piezas": len(piezas),
        "COCO": len(cocos),
        "cajones": len(cajones),
        "puertas inferiores": len(inferiores),
        "nichos sin puerta": nichos,
        "baldas (subdivisiones)": baldas,
        "vidrios": len(vidrios),
        "basculantes": len(basculantes),
        "paneles fresados": len(fresados),
        "tapa": int("Panel_Base_003" in nombres),
        "encimera": int("Panel_Base" in nombres),
        "travesaño": int("Panel_Base_004" in nombres),
        "zócalo": len(zocalos),
    }


def comparar_cajas(doc, ref):
    """Caja (BoundBox) de cada pieza frente a r37, tolerancia TOL por eje.

    Devuelve {"faltan": [...], "sobran": [...], "difieren": {nombre: detalle}}.
    """
    alias = _alias_r37()
    construido = {alias.get(o.Name, o.Name): o for o in _piezas(doc)}
    referencia = {o.Name: o for o in _piezas(ref)}
    difieren = {}
    for nombre in sorted(set(construido) & set(referencia)):
        a = construido[nombre].Shape.BoundBox
        b = referencia[nombre].Shape.BoundBox
        fallos = []
        for eje in ("XMin", "YMin", "ZMin", "XMax", "YMax", "ZMax"):
            va, vb = getattr(a, eje), getattr(b, eje)
            if abs(va - vb) > TOL:
                fallos.append(f"{eje} {va:.1f} (r37 {vb:.1f})")
        if fallos:
            difieren[nombre] = "; ".join(fallos)
    return {
        "faltan": sorted(set(referencia) - set(construido)),
        "sobran": sorted(set(construido) - set(referencia)),
        "difieren": difieren,
    }


def comparar_pertenencia(doc, ref):
    """Informativo: ParentCOCO de cada pieza frente a r37."""
    construido = {o.Name: _padre(o) for o in _piezas(doc)}
    referencia = {o.Name: _padre(o) for o in _piezas(ref)}
    return [f"{n}: COCO {construido[n]} (r37 {referencia[n]})"
            for n in sorted(set(construido) & set(referencia))
            if construido[n] != referencia[n]]


def _cajas_se_intersecan(a, b):
    """Prefiltro con BoundBox: si las cajas no se cruzan, los sólidos no pueden intersecar."""
    return not (a.XMax <= b.XMin or b.XMax <= a.XMin
                or a.YMax <= b.YMin or b.YMax <= a.YMin
                or a.ZMax <= b.ZMin or b.ZMax <= a.ZMin)


def solapes(doc):
    """Pares de piezas con sólido cuya intersección supera 1 mm³, COCO-hijo incluido.

    Cada objeto se compara por su Shape completo (un COCO es el compuesto de sus sólidos), así
    que una puerta que cruza el lateral de su COCO da un par. Criterio: solape_significativo
    (core/solapes_solidos), el mismo que usa la GUI.
    """
    piezas = _piezas(doc)
    resultado = []
    for i, a in enumerate(piezas):
        for b in piezas[i + 1:]:
            if not _cajas_se_intersecan(a.Shape.BoundBox, b.Shape.BoundBox):
                continue
            volumen = float(a.Shape.common(b.Shape).Volume)
            if solape_significativo(volumen):
                resultado.append((a.Name, b.Name, volumen))
    return resultado


# ======================================================================
# PROGRAMA PRINCIPAL
# ======================================================================

def _argumento_salida():
    args = [a for a in sys.argv[1:] if not a.endswith(".py")]
    return os.path.abspath(args[0]) if args else SALIDA_DEFECTO


def main():
    salida = _argumento_salida()
    # freecadcmd abre como documento cada argumento que sea un archivo (p. ej. la salida si ya
    # existe). Este script trabaja solo con su propio documento: se cierran los demás.
    for nombre in list(App.listDocuments().keys()):
        App.closeDocument(nombre)
    log(f"[ER-01] Repositorio: {REPO}")
    log(f"[ER-01] freecad.vdo cargado desde: {os.path.dirname(sys.modules['freecad.vdo'].__file__)}")
    log(f"[ER-01] Salida: {salida}")
    if not os.path.isfile(REFERENCIA):
        log(f"[ER-01] ERROR: no existe la referencia {REFERENCIA}")
        return 2

    doc = App.newDocument("ER01_construido")
    try:
        construir(doc)
    except Exception as exc:  # error de construcción: se informa y se sale con 2
        import traceback
        traceback.print_exc()
        log(f"[ER-01] ERROR de construcción: {type(exc).__name__}: {exc}")
        App.closeDocument(doc.Name)
        return 2

    carpeta = os.path.dirname(salida)
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)
    doc.saveAs(salida)
    log(f"[ER-01] Documento guardado: {salida}")

    log("\n== Configuración distinta de la GUI (informativo) ==")
    for fila in CONFIGURACION_DISTINTA_GUI:
        log(f"  {fila['parametro']}: script {fila['script']} | GUI {fila['gui']} | {fila['motivo']}")

    # a. Conteos
    log("\n== a. Conteos ==")
    obtenido = contar(doc)
    ok_conteos = True
    for clave, esperado in ESPERADO.items():
        valor = obtenido[clave]
        estado = "OK" if valor == esperado else "FALLA"
        ok_conteos = ok_conteos and valor == esperado
        log(f"  {clave:<24} esperado {esperado:>3}  obtenido {valor:>3}  {estado}")
    log(f"  Conteos: {'OK' if ok_conteos else 'FALLA'}")

    # b. Cajas frente a r37 (copia temporal: la original no se abre ni se modifica)
    log(f"\n== b. Cajas frente a r37 (tolerancia {TOL:g} mm por eje) ==")
    tmp = tempfile.mkdtemp(prefix="er01_ref_")
    ref = None
    try:
        copia = os.path.join(tmp, "referencia.FCStd")
        shutil.copy2(REFERENCIA, copia)
        ref = App.openDocument(copia)
        cajas = comparar_cajas(doc, ref)
        pertenencia = comparar_pertenencia(doc, ref)
    finally:
        if ref is not None:
            App.closeDocument(ref.Name)
        shutil.rmtree(tmp, ignore_errors=True)

    for nombre in cajas["faltan"]:
        log(f"  - {nombre}: FALTA en el script (existe en r37)")
    for nombre in cajas["sobran"]:
        log(f"  - {nombre}: SOBRA en el script (no existe en r37)")
    sin_declarar = []
    for nombre, detalle in cajas["difieren"].items():
        if nombre in INTENCIONADAS:
            log(f"  - {nombre}: {detalle} [intencionada: {INTENCIONADAS[nombre]}]")
        else:
            sin_declarar.append(nombre)
            log(f"  - {nombre}: {detalle} [NO DECLARADA]")
    obsoletas = [n for n in INTENCIONADAS if n not in cajas["difieren"]]
    for nombre in obsoletas:
        log(f"  - {nombre}: en INTENCIONADAS pero ya no difiere de r37 (tabla obsoleta)")
    n_diferencias = len(cajas["difieren"]) + len(cajas["faltan"]) + len(cajas["sobran"])
    log(f"  Diferencias de caja con r37: {n_diferencias} pieza(s); "
        f"{len(cajas['difieren']) - len(sin_declarar)} intencionada(s), "
        f"{len(sin_declarar)} sin declarar, {len(obsoletas)} obsoleta(s)")
    ok_cajas = not (cajas["faltan"] or cajas["sobran"] or sin_declarar or obsoletas)
    log(f"  Cajas: {'OK' if ok_cajas else 'FALLA'}")
    log("  Pertenencia a COCO (informativo, no afecta al código de salida):")
    for linea in pertenencia:
        log(f"    {linea}")
    if not pertenencia:
        log("    sin diferencias")

    # c. Solapes entre todos los pares de piezas con sólido (COCO-hijo incluido)
    log("\n== c. Solapes entre todos los pares de piezas (volumen > 1 mm3) ==")
    pares = solapes(doc)
    for a, b, vol in pares:
        log(f"  - {a} / {b}: {vol:.0f} mm3")
    log(f"  Pares con solape: {len(pares)}")
    ok_solapes = not pares

    # d. Resultado
    log("\n== d. Resultado ==")
    ok = ok_conteos and ok_cajas and ok_solapes
    log(f"  Conteos: {'OK' if ok_conteos else 'FALLA'} | Cajas: {'OK' if ok_cajas else 'FALLA'}"
        f" | Solapes: {'OK' if ok_solapes else 'FALLA'}")
    log(f"  Código de salida: {0 if ok else 1}")
    App.closeDocument(doc.Name)
    return 0 if ok else 1


def _lanzado_como_script():
    """True si el fichero se ejecuta directamente.

    python3 lo ejecuta como __main__; freecadcmd, con el nombre del fichero como __name__. Las
    pruebas lo importan con otro nombre y así no construyen nada al cargarlo.
    """
    nombre_fichero = os.path.splitext(os.path.basename(globals().get("__file__", "")))[0]
    return __name__ in ("__main__", nombre_fichero)


if _lanzado_como_script():
    try:
        _codigo = main()
    except Exception:  # cualquier fallo inesperado debe dar código distinto de 0
        import traceback
        traceback.print_exc()
        _codigo = 2
    sys.stdout.flush()
    sys.exit(_codigo)
