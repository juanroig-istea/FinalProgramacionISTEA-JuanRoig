"""Monitor de Recursos del Sistema (interfaz gráfica con Tkinter).

Es una alternativa a main.py: usa las mismas funciones del paquete
monitor, pero muestra la información en una ventana con pestañas,
barras de uso que se actualizan solas y un gráfico del historial.

Uso:
    python gui.py
"""

import os
import time
import tkinter as tk
from tkinter import messagebox, ttk

from monitor import alertas, almacenamiento, metricas, reportes

TITULO_VENTANA = "Monitor de Recursos del Sistema"
TAMANIO_VENTANA = "760x540"
MARGEN = 8
REFRESCO_PANTALLA_MS = 1000
MEDICIONES_EN_GRAFICO = 60
MARGEN_GRAFICO = 40
MARCAS_EJE_Y = [0, 25, 50, 75, 100]

# Colores de la ventana para cada nivel definido en monitor.alertas.
COLORES_POR_NIVEL = {
    alertas.NIVEL_NORMAL: "#2e8b57",
    alertas.NIVEL_ADVERTENCIA: "#d4a017",
    alertas.NIVEL_ALERTA: "#c0392b",
}
COLORES_GRAFICO = {"cpu": "#1f77b4", "memoria": "#e67e22", "disco": "#7f8c8d"}
COLOR_TEXTO_SECUNDARIO = "#666666"


class MonitorGrafico:
    """Ventana principal del monitor, con una pestaña por función.

    La pantalla se actualiza cada REFRESCO_PANTALLA_MS milisegundos con
    ventana.after(), que programa una función para más tarde sin
    bloquear la ventana. Por eso la CPU se mide sin espera
    (segundos_cpu=None): si se midiera durante 1 segundo, la ventana se
    congelaría ese segundo en cada actualización.
    """

    def __init__(self, ventana: tk.Tk) -> None:
        """Carga la configuración, arma las pestañas y empieza a medir.

        Args:
            ventana (tk.Tk): Ventana principal de Tkinter.
        """
        self.ventana = ventana
        self.configuracion, aviso = (
            almacenamiento.cargar_configuracion_del_proyecto())
        self.umbrales = self.configuracion["umbrales"]
        self.ruta_historial = self.configuracion["archivo_historial"]

        self.registrando = tk.BooleanVar(value=False)
        self.mediciones_guardadas = 0
        self.momento_ultimo_guardado = 0.0
        self.ultima_medicion = None
        self.series = {}

        self.ventana.title(TITULO_VENTANA)
        self.ventana.geometry(TAMANIO_VENTANA)
        self.ventana.minsize(640, 460)
        self.configurar_estilos()

        pestanias = ttk.Notebook(self.ventana)
        pestanias.pack(fill="both", expand=True, padx=MARGEN, pady=MARGEN)
        pestanias.add(self.crear_pestania_estado(pestanias),
                      text="Estado actual")
        pestanias.add(self.crear_pestania_procesos(pestanias),
                      text="Procesos")
        pestanias.add(self.crear_pestania_historial(pestanias),
                      text="Historial")
        self.crear_barra_inferior()

        if aviso:
            messagebox.showwarning("Configuración", aviso)

        # La primera lectura de CPU sin espera siempre da 0: se descarta.
        metricas.obtener_metricas(segundos_cpu=None)
        self.actualizar_procesos()
        self.actualizar_historial()
        self.actualizar_estado()

    def configurar_estilos(self) -> None:
        """Crea un estilo de barra de progreso por cada nivel de uso.

        Se usa el tema "clam" porque el tema de Windows ignora el color
        que se le asigna a las barras.
        """
        estilo = ttk.Style(self.ventana)
        estilo.theme_use("clam")
        for nivel, color in COLORES_POR_NIVEL.items():
            estilo.configure(f"{nivel}.Horizontal.TProgressbar",
                             background=color, troughcolor="#e6e6e6")

    # ------------------------------------------------------------------
    # Pestaña "Estado actual"
    # ------------------------------------------------------------------

    def crear_pestania_estado(self, pestanias: ttk.Notebook) -> ttk.Frame:
        """Arma la pestaña con una barra de uso por recurso y las alertas.

        Args:
            pestanias (ttk.Notebook): Contenedor de pestañas.

        Returns:
            ttk.Frame: La pestaña armada.
        """
        marco = ttk.Frame(pestanias, padding=MARGEN * 2)
        marco.columnconfigure(1, weight=1)

        self.barras = {}
        self.textos_porcentaje = {}
        for fila, (clave, nombre) in enumerate(
                alertas.NOMBRES_LEGIBLES.items()):
            ttk.Label(marco, text=nombre, width=12).grid(
                row=fila, column=0, sticky="w", pady=MARGEN)
            barra = ttk.Progressbar(marco, maximum=100)
            barra.grid(row=fila, column=1, sticky="we", padx=MARGEN)
            texto = ttk.Label(marco, width=8, anchor="e",
                              font=("Segoe UI", 11, "bold"))
            texto.grid(row=fila, column=2)
            ttk.Label(marco, text=f"umbral {self.umbrales.get(clave, 100)} %",
                      foreground=COLOR_TEXTO_SECUNDARIO).grid(
                row=fila, column=3, padx=(MARGEN, 0))
            self.barras[clave] = barra
            self.textos_porcentaje[clave] = texto

        fila_red = len(alertas.NOMBRES_LEGIBLES)
        self.texto_red = tk.StringVar()
        ttk.Label(marco, textvariable=self.texto_red,
                  foreground=COLOR_TEXTO_SECUNDARIO).grid(
            row=fila_red, column=0, columnspan=4, sticky="w",
            pady=(MARGEN, 0))

        self.texto_alertas = ttk.Label(marco, wraplength=600, justify="left",
                                       font=("Segoe UI", 10, "bold"))
        self.texto_alertas.grid(row=fila_red + 1, column=0, columnspan=4,
                                sticky="w", pady=MARGEN * 2)

        intervalo = self.configuracion["intervalo_segundos"]
        ttk.Checkbutton(
            marco, variable=self.registrando,
            text=f"Guardar una medición en el historial cada {intervalo} s",
        ).grid(row=fila_red + 2, column=0, columnspan=4, sticky="w")
        self.texto_guardadas = tk.StringVar(
            value="Mediciones guardadas en esta sesión: 0")
        ttk.Label(marco, textvariable=self.texto_guardadas,
                  foreground=COLOR_TEXTO_SECUNDARIO).grid(
            row=fila_red + 3, column=0, columnspan=4, sticky="w")
        return marco

    def actualizar_estado(self) -> None:
        """Mide, actualiza las barras y, si corresponde, guarda en CSV.

        Al final se vuelve a programar con ventana.after(), así se repite
        cada REFRESCO_PANTALLA_MS milisegundos mientras la ventana esté
        abierta.
        """
        medicion = metricas.obtener_metricas(segundos_cpu=None)
        alertas_activas = alertas.evaluar_alertas(medicion, self.umbrales)
        self.ultima_medicion = medicion

        for clave, barra in self.barras.items():
            valor = medicion[clave]
            nivel = alertas.clasificar_uso(valor,
                                           self.umbrales.get(clave, 100))
            barra.configure(value=valor,
                            style=f"{nivel}.Horizontal.TProgressbar")
            self.textos_porcentaje[clave].configure(
                text=f"{valor:.1f} %", foreground=COLORES_POR_NIVEL[nivel])

        self.texto_red.set(
            f"Red (desde que se encendió el equipo): "
            f"enviados {medicion['red_enviados_mb']} MB · "
            f"recibidos {medicion['red_recibidos_mb']} MB")
        self.mostrar_alertas(alertas_activas)

        if self.registrando.get() and self.toca_guardar():
            self.guardar_medicion(medicion, alertas_activas)

        self.ventana.after(REFRESCO_PANTALLA_MS, self.actualizar_estado)

    def mostrar_alertas(self, alertas_activas: list[str]) -> None:
        """Muestra las alertas en rojo o un mensaje verde si no hay.

        Args:
            alertas_activas (list[str]): Resultado de evaluar_alertas().
        """
        if alertas_activas:
            texto = "ALERTAS:\n" + "\n".join(
                f"• {alerta}" for alerta in alertas_activas)
            color = COLORES_POR_NIVEL[alertas.NIVEL_ALERTA]
        else:
            texto = "Sin alertas: todos los recursos en niveles normales."
            color = COLORES_POR_NIVEL[alertas.NIVEL_NORMAL]
        self.texto_alertas.configure(text=texto, foreground=color)

    def toca_guardar(self) -> bool:
        """Indica si ya pasó el intervalo configurado desde el último guardado.

        Returns:
            bool: True si hay que guardar una medición ahora.
        """
        transcurrido = time.monotonic() - self.momento_ultimo_guardado
        return transcurrido >= self.configuracion["intervalo_segundos"]

    def guardar_medicion(self, medicion: dict,
                         alertas_activas: list[str]) -> None:
        """Guarda una medición en el historial y actualiza el contador.

        Si el archivo no se puede escribir (por ejemplo, está abierto en
        Excel), se deja de registrar y se avisa, para no mostrar el mismo
        error cada pocos segundos.

        Args:
            medicion (dict): Medición a guardar.
            alertas_activas (list[str]): Alertas de esa medición.
        """
        self.momento_ultimo_guardado = time.monotonic()
        if almacenamiento.guardar_en_historial(medicion, alertas_activas,
                                               self.ruta_historial):
            self.mediciones_guardadas += 1
            self.texto_guardadas.set(
                f"Mediciones guardadas en esta sesión: "
                f"{self.mediciones_guardadas}")
        else:
            self.registrando.set(False)
            nombre = os.path.basename(self.ruta_historial)
            messagebox.showerror(
                "Historial",
                f"No se pudo escribir en '{nombre}'. "
                "¿Está abierto en otro programa?")

    # ------------------------------------------------------------------
    # Pestaña "Procesos"
    # ------------------------------------------------------------------

    def crear_pestania_procesos(self, pestanias: ttk.Notebook) -> ttk.Frame:
        """Arma la pestaña con la tabla de procesos que más memoria usan.

        Args:
            pestanias (ttk.Notebook): Contenedor de pestañas.

        Returns:
            ttk.Frame: La pestaña armada.
        """
        marco = ttk.Frame(pestanias, padding=MARGEN)
        columnas = {"nombre": ("Proceso", 260), "pid": ("PID", 80),
                    "memoria_mb": ("Memoria (MB)", 120),
                    "memoria": ("% RAM", 80)}
        self.tabla_procesos = ttk.Treeview(
            marco, columns=list(columnas), show="headings", height=12)
        for clave, (titulo, ancho) in columnas.items():
            self.tabla_procesos.heading(clave, text=titulo)
            alineacion = "w" if clave == "nombre" else "e"
            self.tabla_procesos.column(clave, width=ancho, anchor=alineacion)
        self.tabla_procesos.pack(fill="both", expand=True)

        ttk.Button(marco, text="Actualizar",
                   command=self.actualizar_procesos).pack(
            anchor="e", pady=(MARGEN, 0))
        return marco

    def actualizar_procesos(self) -> None:
        """Vuelve a leer los procesos y recarga la tabla."""
        self.tabla_procesos.delete(*self.tabla_procesos.get_children())
        for proceso in metricas.obtener_procesos_principales():
            self.tabla_procesos.insert("", "end", values=(
                proceso["nombre"], proceso["pid"], proceso["memoria_mb"],
                proceso["memoria"]))

    # ------------------------------------------------------------------
    # Pestaña "Historial"
    # ------------------------------------------------------------------

    def crear_pestania_historial(self, pestanias: ttk.Notebook) -> ttk.Frame:
        """Arma la pestaña con el gráfico y el resumen del historial.

        Args:
            pestanias (ttk.Notebook): Contenedor de pestañas.

        Returns:
            ttk.Frame: La pestaña armada.
        """
        marco = ttk.Frame(pestanias, padding=MARGEN)
        self.lienzo = tk.Canvas(marco, background="white",
                                highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        # Cuando la ventana cambia de tamaño, el gráfico se redibuja.
        self.lienzo.bind("<Configure>", lambda _evento: self.dibujar_grafico())

        inferior = ttk.Frame(marco)
        inferior.pack(fill="x", pady=(MARGEN, 0))
        self.texto_resumen = tk.StringVar()
        ttk.Label(inferior, textvariable=self.texto_resumen,
                  justify="left").pack(side="left")
        ttk.Button(inferior, text="Actualizar",
                   command=self.actualizar_historial).pack(side="right")
        return marco

    def actualizar_historial(self) -> None:
        """Lee el CSV, recalcula el resumen y redibuja el gráfico."""
        registros = almacenamiento.leer_historial(self.ruta_historial)
        resumen = almacenamiento.calcular_resumen(registros)
        self.series = almacenamiento.obtener_series(registros,
                                                    MEDICIONES_EN_GRAFICO)

        if resumen["mediciones"] == 0:
            self.texto_resumen.set("Todavía no hay mediciones guardadas.")
        else:
            lineas = [f"{resumen['mediciones']} mediciones, "
                      f"{resumen['con_alertas']} con alertas."]
            for clave, nombre in alertas.NOMBRES_LEGIBLES.items():
                datos = resumen[clave]
                lineas.append(f"{nombre}: promedio {datos['promedio']} % · "
                              f"máximo {datos['maximo']} %")
            self.texto_resumen.set("\n".join(lineas))
        self.dibujar_grafico()

    def dibujar_grafico(self) -> None:
        """Dibuja en el lienzo una línea por recurso, de 0 a 100 %.

        El eje X son las últimas mediciones guardadas (la más nueva a la
        derecha); el eje Y es el porcentaje de uso.
        """
        self.lienzo.delete("all")
        ancho = self.lienzo.winfo_width()
        alto = self.lienzo.winfo_height()
        izquierda, arriba = MARGEN_GRAFICO, MARGEN_GRAFICO // 2
        derecha, abajo = ancho - MARGEN_GRAFICO // 2, alto - MARGEN_GRAFICO

        for marca in MARCAS_EJE_Y:
            y = abajo - (abajo - arriba) * marca / 100
            self.lienzo.create_line(izquierda, y, derecha, y, fill="#e6e6e6")
            self.lienzo.create_text(izquierda - 6, y, text=f"{marca} %",
                                    anchor="e", fill=COLOR_TEXTO_SECUNDARIO)

        cantidad = len(self.series.get("cpu", []))
        if cantidad < 2:
            self.lienzo.create_text(
                ancho / 2, alto / 2, fill=COLOR_TEXTO_SECUNDARIO,
                text="Se necesitan al menos 2 mediciones guardadas.\n"
                     "Activá «Guardar en el historial» en Estado actual.",
                justify="center")
            return

        paso_x = (derecha - izquierda) / (cantidad - 1)
        for clave, valores in self.series.items():
            puntos = []
            for indice, valor in enumerate(valores):
                puntos += [izquierda + indice * paso_x,
                           abajo - (abajo - arriba) * valor / 100]
            self.lienzo.create_line(*puntos, fill=COLORES_GRAFICO[clave],
                                    width=2)

        self.dibujar_leyenda(izquierda, abajo + MARGEN_GRAFICO // 2)
        self.lienzo.create_text(
            derecha, abajo + MARGEN_GRAFICO // 2, anchor="e",
            fill=COLOR_TEXTO_SECUNDARIO,
            text=f"Últimas {cantidad} mediciones →")

    def dibujar_leyenda(self, x: float, y: float) -> None:
        """Dibuja la referencia de colores de cada recurso.

        Args:
            x (float): Posición horizontal donde empieza la leyenda.
            y (float): Posición vertical de la leyenda.
        """
        for clave, nombre in alertas.NOMBRES_LEGIBLES.items():
            self.lienzo.create_line(x, y, x + 18, y, width=3,
                                    fill=COLORES_GRAFICO[clave])
            texto = self.lienzo.create_text(x + 24, y, text=nombre,
                                            anchor="w")
            x = self.lienzo.bbox(texto)[2] + 16

    # ------------------------------------------------------------------
    # Barra inferior y reporte
    # ------------------------------------------------------------------

    def crear_barra_inferior(self) -> None:
        """Agrega abajo el botón para exportar un reporte."""
        barra = ttk.Frame(self.ventana, padding=(MARGEN, 0, MARGEN, MARGEN))
        barra.pack(fill="x")
        ttk.Label(barra, text="La pantalla se actualiza cada segundo.",
                  foreground=COLOR_TEXTO_SECUNDARIO).pack(side="left")
        ttk.Button(barra, text="Exportar reporte",
                   command=self.exportar_reporte).pack(side="right")

    def exportar_reporte(self) -> None:
        """Genera un reporte de texto y avisa dónde quedó guardado."""
        resumen = almacenamiento.calcular_resumen(
            almacenamiento.leer_historial(self.ruta_historial))
        texto = reportes.crear_texto_reporte(
            self.ultima_medicion,
            alertas.evaluar_alertas(self.ultima_medicion, self.umbrales),
            resumen, metricas.obtener_procesos_principales())
        try:
            ruta = reportes.guardar_reporte(texto,
                                            almacenamiento.CARPETA_REPORTES)
        except OSError as error:
            messagebox.showerror("Reporte",
                                 f"No se pudo guardar el reporte: {error}")
        else:
            ruta_relativa = os.path.relpath(ruta,
                                            almacenamiento.CARPETA_PROYECTO)
            messagebox.showinfo("Reporte",
                                f"Reporte guardado en:\n{ruta_relativa}")


def main() -> None:
    """Abre la ventana principal del monitor."""
    ventana = tk.Tk()
    MonitorGrafico(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
