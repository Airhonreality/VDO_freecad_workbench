"""Valores de dominio que el código compara o escribe (D-16).

Cada valor se escribe aquí una sola vez. El código de core/, cad/, ui/ y app/ los
importa. Los JSON de datos/ conservan sus literales, porque ahí son datos.
"""

MELAMINA_ESTANDAR = "melamina_standar"
BLUM_TANDEM = "blum_tandem"
OCULTA = "oculta"
TIRADOR = "tirador"

# Telescópica: holgura lateral 12.7 mm por lado -> reducción de ancho 25.4 mm (QA-D11, H3).
DELTA_TELESCOPICA = 25.4

# Alto de la caja del cajón creado desde el COCO: intención 90 mm, independiente del espesor
# del COCO. OJO: datos/manifest.json tiene parametros_cajon.alto_caja = 120 para el cajón de
# comando; son defaults distintos a propósito y la discrepancia queda pendiente de decisión
# del usuario.
ALTO_CAJA_COCO = 90.0

# Base del chasis (zócalo o patas): altura y separación frente por defecto, en mm.
# Son los mismos valores que usa el zócalo del núcleo.
BASE_ALTURA_DEFAULT = 100.0
BASE_SEPARACION_FRENTE_DEFAULT = 50.0
# Ancho por defecto de la tira de refuerzo / reengrose, en mm.
ANCHO_TIRA_DEFAULT = 70.0
# Distancia trasera por defecto del zócalo del núcleo, en mm.
ZOCALO_DISTANCIA_TRASERA_DEFAULT = 20.0
