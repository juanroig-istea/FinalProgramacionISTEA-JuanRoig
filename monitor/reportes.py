"""Generación de reportes de texto con el estado y el historial del equipo.

Un reporte es un archivo .txt que se puede adjuntar a un ticket de soporte
o enviar por correo, sin necesidad de abrir el programa.
"""

import os
import platform
from datetime import datetime

from monitor.alertas import NOMBRES_LEGIBLES

FORMATO_NOMBRE_ARCHIVO = "reporte_%Y-%m-%d_%H-%M-%S.txt"
SEPARADOR = "=" * 60
ANCHO_ETIQUETA = 14


def crear_linea(etiqueta: str, valor: str) -> str:
    """Arma una línea del reporte con la etiqueta alineada a la izquierda.

    Args:
        etiqueta (str): Nombre del dato, por ejemplo "CPU".
        valor (str): Valor ya formateado, por ejemplo "12.5 %".

    Returns:
        str: Por ejemplo "  CPU             12.5 %".
    """
    return f"  {etiqueta:<{ANCHO_ETIQUETA}} {valor}"


def crear_texto_reporte(medicion: dict, alertas_activas: list[str],
                        resumen: dict, procesos: list[dict]) -> str:
    """Arma el contenido del reporte como texto plano.

    Args:
        medicion (dict): Resultado de metricas.obtener_metricas().
        alertas_activas (list[str]): Alertas de esa medición.
        resumen (dict): Resultado de almacenamiento.calcular_resumen().
        procesos (list[dict]): Resultado de
            metricas.obtener_procesos_principales().

    Returns:
        str: El texto completo del reporte.
    """
    lineas = [
        SEPARADOR,
        "REPORTE DEL MONITOR DE RECURSOS",
        SEPARADOR,
        f"Fecha:   {medicion['fecha']}",
        f"Equipo:  {platform.node()}",
        f"Sistema: {platform.system()} {platform.release()}",
        "",
        "ESTADO ACTUAL",
    ]
    for clave, nombre in NOMBRES_LEGIBLES.items():
        lineas.append(crear_linea(nombre, f"{medicion[clave]:>5.1f} %"))
    lineas.append(crear_linea("Red enviados",
                              f"{medicion['red_enviados_mb']} MB"))
    lineas.append(crear_linea("Red recibidos",
                              f"{medicion['red_recibidos_mb']} MB"))

    lineas += ["", "ALERTAS"]
    if alertas_activas:
        lineas += [f"  - {alerta}" for alerta in alertas_activas]
    else:
        lineas.append("  Sin alertas.")

    lineas += ["", f"HISTORIAL ({resumen['mediciones']} mediciones, "
                   f"{resumen['con_alertas']} con alertas)"]
    for clave, nombre in NOMBRES_LEGIBLES.items():
        datos = resumen.get(clave)
        if datos:
            lineas.append(crear_linea(
                nombre, f"promedio {datos['promedio']:>5} %   "
                        f"máximo {datos['maximo']:>5} %"))
    if resumen["mediciones"] == 0:
        lineas.append("  Todavía no hay mediciones guardadas.")

    lineas += ["", "PROCESOS QUE MÁS MEMORIA USAN"]
    for proceso in procesos:
        lineas.append(f"  {proceso['nombre'][:30]:<30} "
                      f"{proceso['memoria_mb']:>9} MB  (PID {proceso['pid']})")
    return "\n".join(lineas) + "\n"


def guardar_reporte(texto: str, carpeta: str) -> str:
    """Guarda el reporte en un archivo nuevo con la fecha en el nombre.

    Args:
        texto (str): Contenido generado por crear_texto_reporte().
        carpeta (str): Carpeta donde se guarda. Se crea si no existe.

    Returns:
        str: Ruta completa del archivo creado.

    Raises:
        OSError: Si no se puede crear la carpeta o escribir el archivo.
    """
    os.makedirs(carpeta, exist_ok=True)
    nombre = datetime.now().strftime(FORMATO_NOMBRE_ARCHIVO)
    ruta = os.path.join(carpeta, nombre)
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(texto)
    return ruta
