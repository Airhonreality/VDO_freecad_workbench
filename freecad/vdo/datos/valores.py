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
