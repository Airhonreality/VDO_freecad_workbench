"""Escáner estático de pares nombre-valor de dominio (modo puro, AST).

Un "par" es un literal numérico de dominio asociado a un nombre: clave de diccionario,
argumento con nombre, valor por defecto de parámetro, asignación, .get(clave, valor) o
getattr(obj, "clave", valor). Los literales de píxeles (márgenes, tamaños de pincel) no
son pares de dominio y no entran aquí.

Límite conocido: un literal posicional sin nombre (p. ej. _spin(70.0)) no se detecta.
Por eso los tests de fuente única lo complementan con revisión de diff.
"""

import ast

# Nombre -> valor de dominio que, escrito a mano junto a ese nombre, es antipatrón.
PARES_DOMINIO = {
    "altura": 100, "AltoZocalo": 100, "alto_zocalo": 100,
    "separacion_frente": 50, "DistanciaFrente": 50, "distancia_frente": 50,
    "distancia_trasera": 20,
    "ancho": 70, "ancho_uniforme": 70, "box_ancho": 70,
    "espesor": 18, "EspesorTablero": 18, "espesor_tablero": 18, "espesor_balda": 18,
    "calibre_fondo": 6, "alto_caja": 120, "grosor_caja": 16,
    "grosor_fondo": 6, "grosor_fachada": 18,
}


def _cadena(nodo):
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
        return nodo.value
    return None


def _numero(nodo):
    return (isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float))
            and not isinstance(nodo.value, bool))


def _nombre_objetivo(nodo):
    if isinstance(nodo, ast.Name):
        return nodo.id
    if isinstance(nodo, ast.Attribute):
        return nodo.attr
    return None


def pares_dominio(fuente, nombre_fichero="<fuente>"):
    """Devuelve [(linea, nombre, valor)] de los pares de dominio de `fuente`."""
    arbol = ast.parse(fuente, filename=nombre_fichero)
    hallazgos = []

    def anade(nombre, valor_nodo):
        if (nombre in PARES_DOMINIO and _numero(valor_nodo)
                and valor_nodo.value == PARES_DOMINIO[nombre]):
            hallazgos.append((valor_nodo.lineno, nombre, valor_nodo.value))

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Dict):
            clave_fila = None
            for k, v in zip(nodo.keys, nodo.values):
                if k is not None and _cadena(k) == "clave":
                    clave_fila = _cadena(v)
            for k, v in zip(nodo.keys, nodo.values):
                if k is None or _cadena(k) is None:
                    continue
                # Filas de formulario: {"clave": "espesor", "valor_defecto": 18}
                if clave_fila and _cadena(k) == "valor_defecto":
                    anade(clave_fila, v)
                elif _cadena(k) != "clave":
                    anade(_cadena(k), v)
        elif isinstance(nodo, ast.Call):
            f = nodo.func
            if isinstance(f, ast.Attribute) and f.attr == "get" and len(nodo.args) >= 2:
                if _cadena(nodo.args[0]):
                    anade(_cadena(nodo.args[0]), nodo.args[1])
            if isinstance(f, ast.Name) and f.id == "getattr" and len(nodo.args) >= 3:
                if _cadena(nodo.args[1]):
                    anade(_cadena(nodo.args[1]), nodo.args[2])
            for kw in nodo.keywords:
                if kw.arg:
                    anade(kw.arg, kw.value)
        elif isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            args = nodo.args
            posicionales = list(args.posonlyargs) + list(args.args)
            for arg, defecto in zip(posicionales[len(posicionales) - len(args.defaults):],
                                    args.defaults):
                anade(arg.arg, defecto)
            for arg, defecto in zip(args.kwonlyargs, args.kw_defaults):
                if defecto is not None:
                    anade(arg.arg, defecto)
        elif isinstance(nodo, ast.Assign):
            for objetivo in nodo.targets:
                anade(_nombre_objetivo(objetivo), nodo.value)
        elif isinstance(nodo, ast.AnnAssign) and nodo.value is not None:
            anade(_nombre_objetivo(nodo.target), nodo.value)
    return sorted(hallazgos)
