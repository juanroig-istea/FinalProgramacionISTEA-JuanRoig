# Monitor de Recursos del Sistema

Programa de consola en Python que muestra el uso de **CPU, memoria RAM,
disco y red** del equipo, genera **alertas** cuando un recurso supera un
umbral configurable y guarda un **historial en CSV** para luego consultar un
resumen (promedio y máximo).

Trabajo Final de **Programación 1** — Soporte de Infraestructuras.

## Para qué sirve

En soporte de infraestructura es habitual tener que saber si un equipo está
sobrecargado. Este programa permite:

1. **Ver el estado actual** del equipo en una tabla con colores
   (verde = normal, amarillo = cerca del umbral, rojo = alerta).
2. **Monitorear de forma continua**: mide cada N segundos, actualiza la
   pantalla y guarda cada medición en `historial.csv`.
3. **Ver un resumen del historial**: promedio y máximo de cada recurso y
   cuántas mediciones tuvieron alertas.

## Requisitos

- Python 3.10 o superior
- Librerías externas (en `requirements.txt`):

| Librería | Para qué se usa |
|----------|-----------------|
| [psutil](https://pypi.org/project/psutil/) | Lee el uso de CPU, memoria, disco y red. Funciona igual en Windows, Linux y macOS. |
| [rich](https://pypi.org/project/rich/) | Muestra tablas, colores, paneles y la pantalla que se actualiza sola en la consola. |

## Instalación

```bash
# 1. Clonar el repositorio
git clone <URL-del-repositorio>
cd monitor-sistema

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

```bash
python main.py
```

Aparece un menú con 4 opciones. En el monitoreo continuo se vuelve al menú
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
├── main.py                 # Punto de entrada: menú y flujo del programa
├── monitor/                # Módulo propio (paquete)
│   ├── __init__.py
│   ├── metricas.py         # Obtiene las métricas con psutil
│   ├── alertas.py          # Compara métricas contra umbrales
│   ├── almacenamiento.py   # Lee config.json, escribe y lee historial.csv
│   └── presentacion.py     # Tablas y paneles con rich
├── config.json             # Configuración editable
├── requirements.txt        # Dependencias externas con versión fija
├── .gitignore              # Excluye venv/, __pycache__/ e historial.csv
└── README.md
```

Cada módulo tiene **una sola responsabilidad**: si mañana se quiere guardar
el historial en una base de datos en vez de un CSV, solo cambia
`almacenamiento.py`; si se quiere una interfaz gráfica, solo cambia
`presentacion.py`.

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
