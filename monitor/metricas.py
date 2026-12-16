"""Obtención de métricas del sistema usando la librería externa psutil."""

import os
from datetime import datetime

import psutil

BYTES_POR_MB = 1024 * 1024
FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"


def obtener_ruta_disco() -> str:
    """Devuelve la raíz del disco principal según el sistema operativo.

    Returns:
        str: La unidad C: en Windows o "/" en Linux y macOS.
    """
    return os.path.abspath(os.sep)


def obtener_metricas() -> dict:
    """Toma una "foto" del estado actual del sistema.

    El uso de CPU se mide durante 1 segundo para obtener un valor
    representativo (si se mide en 0 segundos psutil devuelve 0.0).

    Returns:
        dict: Diccionario con las claves fecha, cpu, memoria, disco
        (en porcentaje) y red_enviados_mb, red_recibidos_mb (en MB
        acumulados desde que se encendió el equipo).
    """
    red = psutil.net_io_counters()
    return {
        "fecha": datetime.now().strftime(FORMATO_FECHA),
        "cpu": psutil.cpu_percent(interval=1),
        "memoria": psutil.virtual_memory().percent,
        "disco": psutil.disk_usage(obtener_ruta_disco()).percent,
        "red_enviados_mb": round(red.bytes_sent / BYTES_POR_MB, 2),
        "red_recibidos_mb": round(red.bytes_recv / BYTES_POR_MB, 2),
    }
