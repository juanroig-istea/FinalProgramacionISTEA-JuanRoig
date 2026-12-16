"""Evaluación de alertas: compara métricas contra umbrales."""

NOMBRES_LEGIBLES = {
    "cpu": "CPU",
    "memoria": "Memoria RAM",
    "disco": "Disco",
}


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
