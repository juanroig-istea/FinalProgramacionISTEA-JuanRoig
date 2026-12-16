"""Obtención de métricas del sistema usando la librería externa psutil."""

import os
from datetime import datetime

import psutil

BYTES_POR_MB = 1024 * 1024
FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"
SEGUNDOS_MEDICION_CPU = 1
CANTIDAD_PROCESOS = 10


def obtener_ruta_disco() -> str:
    """Devuelve la raíz del disco principal según el sistema operativo.

    Returns:
        str: La unidad C: en Windows o "/" en Linux y macOS.
    """
    return os.path.abspath(os.sep)


def obtener_metricas(segundos_cpu: float | None = SEGUNDOS_MEDICION_CPU
                     ) -> dict:
    """Toma una "foto" del estado actual del sistema.

    El uso de CPU se mide durante segundos_cpu segundos para obtener un
    valor representativo. Con None no se espera: psutil compara contra
    la llamada anterior. Esto lo usa la interfaz gráfica, que no puede
    quedarse esperando porque la ventana se congelaría.

    Args:
        segundos_cpu (float | None): Tiempo de medición de la CPU.

    Returns:
        dict: Diccionario con las claves fecha, cpu, memoria, disco
        (en porcentaje) y red_enviados_mb, red_recibidos_mb (en MB
        acumulados desde que se encendió el equipo).
    """
    red = psutil.net_io_counters()
    return {
        "fecha": datetime.now().strftime(FORMATO_FECHA),
        "cpu": psutil.cpu_percent(interval=segundos_cpu),
        "memoria": psutil.virtual_memory().percent,
        "disco": psutil.disk_usage(obtener_ruta_disco()).percent,
        "red_enviados_mb": round(red.bytes_sent / BYTES_POR_MB, 2),
        "red_recibidos_mb": round(red.bytes_recv / BYTES_POR_MB, 2),
    }


def obtener_procesos_principales(cantidad: int = CANTIDAD_PROCESOS
                                 ) -> list[dict]:
    """Devuelve los procesos que más memoria RAM están usando.

    psutil.process_iter() recorre todos los procesos del sistema. Si uno
    termina mientras se lo lee, o el sistema no deja consultarlo (por
    ejemplo, procesos del sistema sin permisos de administrador), psutil
    deja ese dato en None y el proceso se descarta.

    Args:
        cantidad (int): Cuántos procesos devolver.

    Returns:
        list[dict]: Ordenada de mayor a menor consumo. Cada elemento
        tiene las claves pid, nombre, memoria_mb y memoria (porcentaje).
    """
    procesos = []
    for proceso in psutil.process_iter(
            ["pid", "name", "memory_info", "memory_percent"]):
        datos = proceso.info
        if datos["memory_info"] is None or datos["memory_percent"] is None:
            continue  # Sin permisos para leerlo, o ya terminó.
        procesos.append({
            "pid": datos["pid"],
            "nombre": datos["name"] or "(sin nombre)",
            "memoria_mb": round(datos["memory_info"].rss / BYTES_POR_MB, 1),
            "memoria": round(datos["memory_percent"], 1),
        })
    procesos.sort(key=lambda proceso: proceso["memoria_mb"], reverse=True)
    return procesos[:cantidad]
