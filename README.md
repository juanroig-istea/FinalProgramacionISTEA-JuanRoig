# Monitor de Recursos del Sistema

Programa en Python, con **interfaz gráfica (Tkinter)** y versión de
**consola**, que muestra el uso de **CPU, memoria RAM,
disco y red** del equipo, genera **alertas** cuando un recurso supera un
umbral configurable y guarda un **historial en CSV** para luego consultar un
resumen (promedio y máximo) y un gráfico. También lista los procesos que más
memoria usan y exporta un reporte de texto.

Trabajo Final de **Programación 1** — Soporte de Infraestructuras.

## Para qué sirve

En soporte de infraestructura es habitual tener que saber si un equipo está
sobrecargado. Este programa permite:

1. **Ver el estado actual** del equipo en una tabla con colores
   (verde = normal, amarillo = cerca del umbral, rojo = alerta).
2. **Monitorear de forma continua**: mide cada N segundos, actualiza la
   pantalla y guarda cada medición en `historial.csv`.
3. **Ver un resumen del historial**: promedio y máximo de cada recurso,
   cuántas mediciones tuvieron alertas y (en la ventana) un gráfico de las
   últimas 60 mediciones.
4. **Ver los procesos que más memoria usan**, para saber qué programa
   sobrecarga el equipo.
5. **Exportar un reporte** `.txt` con el estado actual, el historial y los
   procesos, listo para adjuntar a un ticket de soporte.

## Requisitos

- Python 3.10 o superior
- Librerías externas (en `requirements.txt`):

| Librería | Para qué se usa |
|----------|-----------------|
| [psutil](https://pypi.org/project/psutil/) | Lee el uso de CPU, memoria, disco y red. Funciona igual en Windows, Linux y macOS. |
| [rich](https://pypi.org/project/rich/) | Muestra tablas, colores, paneles y la pantalla que se actualiza sola en la consola. |

La interfaz gráfica usa **Tkinter**, que viene incluido con Python (en Linux
puede requerir el paquete `python3-tk`).

## Instalación

```bash
# 1. Clonar el repositorio
git clone https://github.com/juanroig-istea/FinalProgramacionISTEA-JuanRoig.git
cd FinalProgramacionISTEA-JuanRoig

# 2. Crear el entorno virtual
python -m venv venv

# 3. Activarlo
# Windows (PowerShell):
venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

# 4. Instalar las dependencias
pip install -r requirements.txt
```

## Uso

Hay dos formas de usar el programa. Las dos comparten la configuración,
el historial y la carpeta de reportes.

### Interfaz gráfica (recomendada)

```bash
python gui.py
```

Se abre una ventana con tres pestañas:

- **Estado actual**: una barra por recurso que se actualiza cada segundo y
  cambia de color (verde, amarillo, rojo) según el umbral. Una casilla
  activa el registro de mediciones en el historial.
- **Procesos**: los 10 procesos que más memoria usan.
- **Historial**: gráfico de las últimas 60 mediciones y resumen.

El botón **Exportar reporte** genera un archivo en `reportes/`.

### Consola

```bash
python main.py
```

Aparece un menú con 6 opciones. En el monitoreo continuo se vuelve al menú
con **Ctrl+C**.

## Configuración (`config.json`)

```json
{
    "umbrales": {"cpu": 80, "memoria": 85, "disco": 90},
    "intervalo_segundos": 5,
    "archivo_historial": "historial.csv"
}
```

| Clave | Significado |
|-------|-------------|
| `umbrales` | Porcentaje de uso a partir del cual se genera una alerta. |
| `intervalo_segundos` | Cada cuánto se mide en el monitoreo continuo. |
| `archivo_historial` | Archivo CSV donde se guardan las mediciones. |

Si el archivo no existe o tiene un error de formato, el programa avisa y usa
valores por defecto en lugar de cerrarse.

## Estructura del proyecto

```
monitor-sistema/
├── gui.py                  # Interfaz gráfica (Tkinter)
├── main.py                 # Versión de consola (menú con rich)
├── monitor/                # Módulo propio (paquete)
│   ├── __init__.py
│   ├── metricas.py         # Obtiene las métricas con psutil
│   ├── alertas.py          # Compara contra umbrales y clasifica
│   ├── almacenamiento.py   # Rutas, config.json e historial.csv
│   ├── reportes.py         # Arma y guarda el reporte de texto
│   └── presentacion.py     # Tablas y paneles con rich (solo consola)
├── config.json             # Configuración editable
├── requirements.txt        # Dependencias externas con versión fija
├── .gitignore              # Excluye venv/, historial.csv y reportes/
└── README.md
```

Cada módulo tiene **una sola responsabilidad**. `gui.py` y `main.py` solo
muestran información; la lógica (medir, evaluar alertas, guardar) está en el
paquete `monitor`. Por eso la interfaz gráfica se agregó sin cambiar cómo se
mide ni cómo se guarda. Por ejemplo, la regla que decide si un valor es
normal, advertencia o alerta está una sola vez, en
`alertas.clasificar_uso()`, y cada interfaz solo elige sus colores.

## Decisiones técnicas

- **La ventana no se congela:** se actualiza cada segundo con
  `ventana.after()`, que programa la próxima actualización sin bloquear.
  Por eso en la ventana la CPU se mide sin espera (`segundos_cpu=None`):
  psutil compara contra la medición anterior en lugar de esperar 1 segundo.
- **Gráfico sin librerías extra:** se dibuja con el `Canvas` de Tkinter,
  calculando la posición de cada punto a partir del porcentaje.
- **Procesos sin permisos:** algunos procesos del sistema no se pueden
  leer sin ser administrador; se descartan en lugar de cortar el programa.

## Buenas prácticas aplicadas

- **PEP 8**: nombres en `snake_case`, constantes en `MAYUSCULAS`, líneas de
  menos de 80 caracteres, imports agrupados (biblioteca estándar, externas,
  propias).
- **PEP 257**: todas las funciones y módulos tienen docstring con
  descripción, `Args` y `Returns`.
- **Anotaciones de tipo (type hints)**: cada función indica qué tipos recibe y
  devuelve (por ejemplo `def supera_umbral(valor: float, umbral: float) ->
  bool`). Python no las verifica al ejecutar, pero documentan el código y
  permiten que el editor detecte errores.
- **Rutas portables**: `config.json` e `historial.csv` se ubican con
  `os.path.join()` a partir de `__file__`, así el programa funciona en
  Windows y Linux y desde cualquier carpeta.
- **Manejo de errores** (`try/except/else`): configuración inexistente o mal
  escrita, CSV que no se puede escribir (por ejemplo, abierto en Excel),
  filas del historial con datos inválidos y salida con Ctrl+C.
- **Lectura y escritura de archivos**: JSON (configuración) y CSV
  (historial), siempre con `with` para cerrar el archivo automáticamente.
- **Zen de Python**: *"Simple es mejor que complejo"* y *"Los errores nunca
  deberían pasar silenciosamente"* (cada error se informa al usuario).
- **Entorno virtual (venv)**: las dependencias quedan aisladas del resto del
  sistema y cualquier persona puede reproducir el mismo entorno con
  `requirements.txt`.

## Autor

Roig Courtis Juan Manuel, cocreado con Claude
