"""Monitor de Recursos del Sistema (versión de consola).

Muestra un menú en consola que permite ver el estado actual del equipo,
monitorearlo de forma continua guardando un historial en CSV, consultar
un resumen de ese historial, ver los procesos que más memoria usan y
exportar un reporte de texto.

Uso:
    python main.py
"""

import os
import time

from rich.console import Console
from rich.live import Live
from rich.prompt import Prompt

from monitor import alertas, almacenamiento, metricas, presentacion, reportes

OPCION_SALIR = "6"
OPCIONES_MENU = ["1", "2", "3", "4", "5", OPCION_SALIR]

consola = Console()


class PromptEnEspanol(Prompt):
    """Prompt de rich con el mensaje de opción inválida en español."""

    illegal_choice_message = ("[prompt.invalid.choice]Opción inválida, "
                              "elegí una de las disponibles.")


def mostrar_menu() -> str:
    """Muestra el menú principal y devuelve la opción elegida.

    Returns:
        str: Una de las opciones de OPCIONES_MENU.
    """
    consola.print("\n[bold cyan]=== Monitor de Recursos del Sistema ===[/]")
    consola.print("1. Ver estado actual")
    consola.print("2. Monitoreo continuo (guarda historial)")
    consola.print("3. Ver resumen del historial")
    consola.print("4. Ver procesos que más memoria usan")
    consola.print("5. Exportar reporte")
    consola.print("6. Salir")
    return PromptEnEspanol.ask("Elegí una opción", choices=OPCIONES_MENU)


def ver_estado_actual(configuracion: dict) -> None:
    """Toma una medición, la muestra y no la guarda en el historial.

    Args:
        configuracion (dict): Configuración cargada desde config.json.
    """
    umbrales = configuracion["umbrales"]
    with consola.status("Midiendo..."):
        medicion = metricas.obtener_metricas()
    alertas_activas = alertas.evaluar_alertas(medicion, umbrales)
    consola.print(presentacion.crear_vista_completa(
        medicion, umbrales, alertas_activas))


def monitoreo_continuo(configuracion: dict) -> None:
    """Mide cada cierto intervalo, refresca la pantalla y guarda en CSV.

    El ciclo se repite hasta que el usuario presiona Ctrl+C, que se
    captura con try/except para volver al menú sin mostrar un error.

    Args:
        configuracion (dict): Configuración cargada desde config.json.
    """
    umbrales = configuracion["umbrales"]
    intervalo = configuracion["intervalo_segundos"]
    ruta_historial = configuracion["archivo_historial"]
    nombre_historial = os.path.basename(ruta_historial)
    mediciones_guardadas = 0

    consola.print(f"Midiendo cada {intervalo} s. "
                  "Presioná [bold]Ctrl+C[/] para volver al menú.")
    try:
        with Live(console=consola, refresh_per_second=2) as pantalla:
            while True:
                medicion = metricas.obtener_metricas()
                alertas_activas = alertas.evaluar_alertas(medicion, umbrales)
                pantalla.update(presentacion.crear_vista_completa(
                    medicion, umbrales, alertas_activas))

                if almacenamiento.guardar_en_historial(
                        medicion, alertas_activas, ruta_historial):
                    mediciones_guardadas += 1
                else:
                    consola.print(f"[red]No se pudo escribir en "
                                  f"'{nombre_historial}'. ¿Está abierto "
                                  f"en otro programa?[/]")
                time.sleep(intervalo)
    except KeyboardInterrupt:
        consola.print(f"\nMonitoreo detenido. Se guardaron "
                      f"{mediciones_guardadas} mediciones en "
                      f"'{nombre_historial}'.")


def ver_resumen(configuracion: dict) -> None:
    """Lee el historial CSV y muestra promedio y máximo por recurso.

    Args:
        configuracion (dict): Configuración cargada desde config.json.
    """
    registros = almacenamiento.leer_historial(
        configuracion["archivo_historial"])
    resumen = almacenamiento.calcular_resumen(registros)
    if resumen["mediciones"] == 0:
        consola.print("[yellow]Todavía no hay mediciones guardadas. "
                      "Usá la opción 2 primero.[/]")
        return
    consola.print(presentacion.crear_tabla_resumen(resumen))


def ver_procesos(configuracion: dict) -> None:
    """Muestra los procesos que más memoria RAM están usando.

    Args:
        configuracion (dict): No se usa; se recibe para que todas las
            opciones del menú tengan la misma firma.
    """
    with consola.status("Leyendo procesos..."):
        procesos = metricas.obtener_procesos_principales()
    consola.print(presentacion.crear_tabla_procesos(procesos))


def exportar_reporte(configuracion: dict) -> None:
    """Genera un reporte de texto con el estado actual y el historial.

    Args:
        configuracion (dict): Configuración cargada desde config.json.
    """
    with consola.status("Generando reporte..."):
        medicion = metricas.obtener_metricas()
        alertas_activas = alertas.evaluar_alertas(
            medicion, configuracion["umbrales"])
        resumen = almacenamiento.calcular_resumen(
            almacenamiento.leer_historial(configuracion["archivo_historial"]))
        texto = reportes.crear_texto_reporte(
            medicion, alertas_activas, resumen,
            metricas.obtener_procesos_principales())
    try:
        ruta = reportes.guardar_reporte(texto, almacenamiento.CARPETA_REPORTES)
    except OSError as error:
        consola.print(f"[red]No se pudo guardar el reporte: {error}[/]")
    else:
        ruta_relativa = os.path.relpath(ruta, almacenamiento.CARPETA_PROYECTO)
        consola.print(f"[green]Reporte guardado en:[/] {ruta_relativa}")


def main() -> None:
    """Carga la configuración y ejecuta el menú hasta que se elija salir."""
    configuracion, aviso = almacenamiento.cargar_configuracion_del_proyecto()
    if aviso:
        consola.print(f"[yellow]Aviso: {aviso}[/]")

    acciones = {
        "1": ver_estado_actual,
        "2": monitoreo_continuo,
        "3": ver_resumen,
        "4": ver_procesos,
        "5": exportar_reporte,
    }

    try:
        while True:
            opcion = mostrar_menu()
            if opcion == OPCION_SALIR:
                break
            acciones[opcion](configuracion)
    except KeyboardInterrupt:
        pass  # Ctrl+C en el menú también cierra el programa.
    consola.print("¡Hasta luego!")


if __name__ == "__main__":
    main()
