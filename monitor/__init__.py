"""Paquete monitor: módulo propio del proyecto Monitor de Recursos.

Agrupa la lógica del programa separada por responsabilidad:

- metricas: obtiene el uso de CPU, memoria, disco y red.
- alertas: compara las métricas contra los umbrales configurados.
- almacenamiento: lee la configuración y guarda/lee el historial CSV.
- presentacion: muestra la información en consola con colores y tablas.
"""
