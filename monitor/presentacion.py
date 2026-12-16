"""Presentación en consola usando la librería externa rich."""

from rich.console import Group
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from monitor import alertas

ETIQUETAS = {
    "cpu": "CPU",
    "memoria": "Memoria RAM",
    "disco": "Disco",
}

COLORES_POR_NIVEL = {
    alertas.NIVEL_NORMAL: "green",
    alertas.NIVEL_ADVERTENCIA: "yellow",
    alertas.NIVEL_ALERTA: "red",
}


def color_segun_uso(valor: float, umbral: float) -> str:
    """Elige el color de rich para mostrar un porcentaje de uso.

    Args:
        valor (float): Porcentaje de uso medido.
        umbral (float): Umbral de alerta de esa métrica.

    Returns:
        str: "red" si supera el umbral, "yellow" si está cerca y
        "green" si está en un nivel normal.
    """
    return COLORES_POR_NIVEL[alertas.clasificar_uso(valor, umbral)]


def crear_tabla_metricas(metricas: dict, umbrales: dict) -> Table:
    """Arma la tabla con el estado actual del sistema.

    Args:
        metricas (dict): Resultado de metricas.obtener_metricas().
        umbrales (dict): Umbral por métrica.

    Returns:
        rich.table.Table: Tabla lista para imprimir.
    """
    tabla = Table(title=f"Estado del sistema - {metricas['fecha']}")
    tabla.add_column("Recurso", style="bold")
    tabla.add_column("Uso", justify="right")
    tabla.add_column("Umbral", justify="right")

    for clave, etiqueta in ETIQUETAS.items():
        valor = metricas[clave]
        umbral = umbrales.get(clave, 100)
        color = color_segun_uso(valor, umbral)
        tabla.add_row(etiqueta, f"[{color}]{valor:.1f} %[/]", f"{umbral} %")

    tabla.add_row("Red enviados", f"{metricas['red_enviados_mb']} MB", "-")
    tabla.add_row("Red recibidos", f"{metricas['red_recibidos_mb']} MB", "-")
    return tabla


def crear_panel_alertas(alertas: list[str]) -> Panel:
    """Arma un panel con las alertas activas o un mensaje de "todo OK".

    Args:
        alertas (list[str]): Mensajes generados por alertas.evaluar_alertas().

    Returns:
        rich.panel.Panel: Panel rojo con alertas o verde si no hay.
    """
    if not alertas:
        return Panel("Sin alertas: todos los recursos en niveles normales.",
                     border_style="green")
    texto = "\n".join(f"- {alerta}" for alerta in alertas)
    return Panel(texto, title="ALERTAS", border_style="red")


def crear_vista_completa(metricas: dict, umbrales: dict,
                         alertas: list[str]) -> Group:
    """Agrupa la tabla de métricas y el panel de alertas en una sola vista.

    Args:
        metricas (dict): Resultado de metricas.obtener_metricas().
        umbrales (dict): Umbral por métrica.
        alertas (list[str]): Mensajes de alerta.

    Returns:
        rich.console.Group: Grupo de elementos para imprimir o refrescar.
    """
    return Group(crear_tabla_metricas(metricas, umbrales),
                 crear_panel_alertas(alertas))


def crear_tabla_procesos(procesos: list[dict]) -> Table:
    """Arma la tabla con los procesos que más memoria usan.

    Args:
        procesos (list[dict]): Resultado de
            metricas.obtener_procesos_principales().

    Returns:
        rich.table.Table: Tabla con nombre, PID y memoria de cada proceso.
    """
    tabla = Table(title="Procesos que más memoria RAM usan")
    tabla.add_column("#", justify="right")
    tabla.add_column("Proceso", style="bold")
    tabla.add_column("PID", justify="right")
    tabla.add_column("Memoria", justify="right")
    tabla.add_column("% RAM", justify="right")
    for posicion, proceso in enumerate(procesos, start=1):
        tabla.add_row(str(posicion), escape(proceso["nombre"]),
                      str(proceso["pid"]), f"{proceso['memoria_mb']} MB",
                      f"{proceso['memoria']} %")
    return tabla


def crear_tabla_resumen(resumen: dict) -> Table:
    """Arma la tabla con el resumen estadístico del historial.

    Args:
        resumen (dict): Resultado de almacenamiento.calcular_resumen().

    Returns:
        rich.table.Table: Tabla con promedio y máximo por métrica.
    """
    tabla = Table(title=(f"Resumen del historial ({resumen['mediciones']} "
                         f"mediciones, {resumen['con_alertas']} con alertas)"))
    tabla.add_column("Recurso", style="bold")
    tabla.add_column("Promedio", justify="right")
    tabla.add_column("Máximo", justify="right")

    for clave, etiqueta in ETIQUETAS.items():
        datos = resumen.get(clave)
        if datos:
            tabla.add_row(etiqueta, f"{datos['promedio']} %",
                          f"{datos['maximo']} %")
    return tabla
