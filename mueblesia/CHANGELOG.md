# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/). Las fechas y números de versión son orientativos: ajústalos a tu historial real.

## [Sin publicar]
### Agregado
- Vista explotada con **orden de dibujo por oclusión real** y piezas parcialmente tapadas mostradas difuminadas (casilla para apagarlo).

## [0.7] – Planos compactos
- Informe de planos reorganizado: vista explotada al inicio, mueble armado, orden de armado, vistas con medidas y planos de perforado agrupando piezas iguales (≈4 páginas A4 horizontales por mueble de ejemplo).
- Controles de separación (30–250 mm) y esquina derecha/izquierda.

## [0.6] – Medidas y planos
- **Medidas sobre el 3D** (generales y de la selección).
- Pestaña **6. Planos**: vistas acotadas y planos de perforado por pieza.
- Módulo `planos.js` inyectado por el servidor en la pantalla principal.

## [0.5] – Puertas y bisagras
- Puerta a medida de un vano (sobrepuesta completa/media o embutida) con lado de bisagras.
- Guía de taladros de cazoleta y placa; reglas editables en Ajustes.
- Desplazamiento libre de la vista 3D, selección múltiple (Shift) y agrupado automático de cajones y puertas.

## [0.4] – Columnas, grupos e IA
- Distribución por columnas (`x2: puerta 418, cajon 178`), tablas separadoras, cajones en fila.
- Cajones y puertas como **grupos** movibles.
- La IA solo extrae datos; el programa decide qué preguntar y genera automáticamente con medidas suficientes.

## [0.3] – Varios muebles y métodos de armado
- Proyectos con varios muebles y copias.
- Comparador de métodos de unión por categoría (Confirmat, Minifix, tarugos, tornillo oculto, perno de anclaje, tornillo directo).
- Detección de choques y piezas flotantes.

## [0.2] – Material y retazos
- Paso de Material: asignación manual de planchas/retazos; prioridad a retazos y sobrantes agrupados.
- Edición de piezas en 3D con deslizadores; Diseño/Resultados conservan su estado al navegar.

## [0.1] – Base
- Proyectos, generador por medidas, visor 3D, lista de cortes, inventario y catálogo de herrajes (SQLite).
