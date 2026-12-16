"""Lectura de la configuración (JSON) y manejo del historial (CSV)."""

import csv
import json
import os
from statistics import mean

CONFIGURACION_POR_DEFECTO = {
    "umbrales": {"cpu": 80, "memoria": 85, "disco": 90},
    "intervalo_segundos": 5,
    "archivo_historial": "historial.csv",
}

COLUMNAS_HISTORIAL = [
    "fecha", "cpu", "memoria", "disco",
    "red_enviados_mb", "red_recibidos_mb", "alertas",
]

METRICAS_RESUMEN = ["cpu", "memoria", "disco"]


def cargar_configuracion(ruta: str) -> tuple[dict, str | None]:
    """Carga la configuración desde un archivo JSON.

    Si el archivo no existe o tiene un formato inválido, se avisa y se
    usa la configuración por defecto, así el programa nunca se detiene
    por un problema de configuración. Las claves que falten en el
    archivo se completan con los valores por defecto.

    Args:
        ruta (str): Ruta al archivo de configuración.

    Returns:
        tuple[dict, str | None]: La configuración final y un mensaje de
        advertencia (None si se cargó sin problemas).
    """
    try:
        with open(ruta, encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except FileNotFoundError:
        aviso = (f"No se encontró '{ruta}'. "
                 "Se usa la configuración por defecto.")
        return dict(CONFIGURACION_POR_DEFECTO), aviso
    except json.JSONDecodeError as error:
        aviso = (f"'{ruta}' tiene un error de formato (línea {error.lineno}). "
                 "Se usa la configuración por defecto.")
        return dict(CONFIGURACION_POR_DEFECTO), aviso

    configuracion = dict(CONFIGURACION_POR_DEFECTO)
    configuracion.update(datos)

    intervalo = configuracion["intervalo_segundos"]
    if not isinstance(intervalo, (int, float)) or intervalo <= 0:
        configuracion["intervalo_segundos"] = (
            CONFIGURACION_POR_DEFECTO["intervalo_segundos"])
        return configuracion, ("'intervalo_segundos' debe ser un número "
                               "mayor a 0. Se usa el valor por defecto.")
    return configuracion, None


def guardar_en_historial(metricas: dict, alertas: list[str],
                         ruta: str) -> bool:
    """Agrega una fila con las métricas al archivo CSV de historial.

    Si el archivo todavía no existe, primero escribe la fila de
    encabezados.

    Args:
        metricas (dict): Resultado de metricas.obtener_metricas().
        alertas (list[str]): Mensajes de alerta de esa medición.
        ruta (str): Ruta del archivo CSV.

    Returns:
        bool: True si se guardó correctamente, False si hubo un error
        de escritura (por ejemplo, el archivo está abierto en Excel).
    """
    es_nuevo = not os.path.exists(ruta)
    fila = dict(metricas)
    fila["alertas"] = " | ".join(alertas)
    try:
        with open(ruta, "a", newline="", encoding="utf-8") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_HISTORIAL)
            if es_nuevo:
                escritor.writeheader()
            escritor.writerow(fila)
    except OSError:
        return False
    else:
        return True


def leer_historial(ruta: str) -> list[dict]:
    """Lee todas las mediciones guardadas en el historial CSV.

    Args:
        ruta (str): Ruta del archivo CSV.

    Returns:
        list[dict]: Una entrada por fila. Lista vacía si el archivo no
        existe todavía.
    """
    try:
        with open(ruta, newline="", encoding="utf-8") as archivo:
            return list(csv.DictReader(archivo))
    except FileNotFoundError:
        return []


def calcular_resumen(registros: list[dict]) -> dict:
    """Calcula promedio y máximo de cada métrica del historial.

    Las filas con valores no numéricos (por ejemplo, si alguien editó el
    CSV a mano) se descartan en lugar de cortar el programa.

    Args:
        registros (list[dict]): Resultado de leer_historial().

    Returns:
        dict: Por cada métrica, un diccionario con "promedio" y "maximo".
        Además incluye "mediciones" y "con_alertas" (cantidades).
    """
    valores = {clave: [] for clave in METRICAS_RESUMEN}
    con_alertas = 0
    for registro in registros:
        try:
            fila = {clave: float(registro[clave])
                    for clave in METRICAS_RESUMEN}
        except (KeyError, ValueError, TypeError):
            continue
        for clave, valor in fila.items():
            valores[clave].append(valor)
        if registro.get("alertas"):
            con_alertas += 1

    resumen = {
        "mediciones": len(valores["cpu"]),
        "con_alertas": con_alertas,
    }
    for clave, lista in valores.items():
        if lista:
            resumen[clave] = {"promedio": round(mean(lista), 1),
                              "maximo": max(lista)}
    return resumen
