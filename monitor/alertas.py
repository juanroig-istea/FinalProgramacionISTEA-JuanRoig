"""Evaluación de alertas: compara métricas contra umbrales."""

NOMBRES_LEGIBLES = {
    "cpu": "CPU",
    "memoria": "Memoria RAM",
    "disco": "Disco",
}

PORCENTAJE_ADVERTENCIA = 0.8  # Advertencia al llegar al 80 % del umbral.
NIVEL_NORMAL = "normal"
NIVEL_ADVERTENCIA = "advertencia"
NIVEL_ALERTA = "alerta"


def clasificar_uso(valor: float, umbral: float) -> str:
    """Indica en qué nivel está un porcentaje de uso respecto a su umbral.

    Cada interfaz decide cómo mostrar el nivel (la consola y la ventana
    usan colores distintos), pero la regla es una sola y vive acá.

    Args:
        valor (float): Porcentaje de uso medido.
        umbral (float): Umbral de alerta de esa métrica.

    Returns:
        str: NIVEL_ALERTA si alcanza el umbral, NIVEL_ADVERTENCIA si está
        cerca y NIVEL_NORMAL en otro caso.
    """
    if supera_umbral(valor, umbral):
        return NIVEL_ALERTA
    if valor >= umbral * PORCENTAJE_ADVERTENCIA:
        return NIVEL_ADVERTENCIA
    return NIVEL_NORMAL


def supera_umbral(valor: float, umbral: float) -> bool:
    """Indica si un valor alcanza o supera su umbral.

    Args:
        valor (float): Porcentaje de uso medido.
        umbral (float): Porcentaje máximo permitido.

    Returns:
        bool: True si valor >= umbral.
    """
    return valor >= umbral


def evaluar_alertas(metricas: dict, umbrales: dict) -> list[str]:
    """Genera los mensajes de alerta para las métricas que superan su umbral.

    Solo se evalúan las métricas que tienen un umbral definido, por lo
    que las de red se ignoran.

    Args:
        metricas (dict): Resultado de metricas.obtener_metricas().
        umbrales (dict): Umbral por métrica, por ejemplo {"cpu": 80}.

    Returns:
        list[str]: Un mensaje por cada métrica en alerta. La lista está
        vacía si todo está dentro de lo normal.
    """
    alertas = []
    for clave, umbral in umbrales.items():
        valor = metricas.get(clave)
        if valor is not None and supera_umbral(valor, umbral):
            nombre = NOMBRES_LEGIBLES.get(clave, clave)
            alertas.append(f"{nombre} al {valor}% (umbral: {umbral}%)")
    return alertas
