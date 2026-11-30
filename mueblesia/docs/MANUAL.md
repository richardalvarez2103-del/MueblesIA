# Manual de uso

Todo se mide en **milímetros**. En el 3D: **X = ancho**, **Y = alto**, **Z = profundidad** (el frente del mueble mira hacia Z mayor).

## 1. Proyectos
Crea un proyecto con un nombre (ej. *Pieza de Juan*). Un proyecto puede tener **varios muebles** y varias **copias iguales** de cada uno; los cálculos de material y herrajes consideran todo junto. Desde aquí puedes abrir, duplicar, eliminar y **respaldar la base de datos** (queda en `data/respaldos/`).

## 2. Diseño

### 2.1 Asistente rápido
Elige un tipo de mueble como punto de partida (clóset, cómoda, velador, estantería…), completa ancho/alto/profundidad, material y espesor, módulos, repisas, puertas y cajones, y pulsa **Generar**. Reemplaza las piezas del mueble seleccionado.

### 2.2 Distribución por columnas
Para cajones, puertas o huecos en fila. **Una línea por columna; las celdas van de abajo hacia arriba.**

```
[xN] [ancho N] [alto N]: celda, celda, ...
celda = cajon | puerta | repisa [altura del frente en mm]
```

| Ejemplo | Resultado |
|---|---|
| `x2: puerta 418, cajon 178` | 2 columnas iguales: puerta abajo (418) y cajón arriba (178) |
| `x4: cajon` | 4 cajones en fila (el alto se reparte solo) |
| `cajon 300, repisa, repisa, repisa` | Cajón abajo y 3 huecos arriba |
| `ancho 300 alto 400: 2 cajones 150, repisa` | Columna angosta y más baja |

- Las celdas sin altura se reparten el espacio restante.
- Entre celdas se coloca una **tabla separadora** (soporte para rieles).
- La altura de puertas y cajones es la de su **frente**.
- Si las alturas no calzan, el programa explica cuánto sobra o falta.

### 2.3 Asistente de IA (opcional)
Con [Ollama](https://ollama.com) abierto, describe el mueble con tus palabras (*"600 x 600 x 500, dos columnas, puerta abajo de 418 y cajón arriba de 178"*). Las medidas se interpretan como **ancho × alto × profundidad**. La IA solo rellena datos; el programa pregunta únicamente lo que falta (ancho, alto o profundidad) y, si marcas **Generar automáticamente**, crea el mueble.

### 2.4 Vista 3D

| Acción | Cómo |
|---|---|
| Girar | Arrastrar |
| **Desplazar la vista** | Clic derecho, botón central o **Shift + arrastrar** (celular: dos dedos) |
| Acercar / alejar | Rueda o pellizco |
| Seleccionar pieza | Clic / toque |
| **Seleccionar varias** | **Shift + clic** (o casilla *Sel.* de la tabla) |
| Mover pieza | Deslizadores o números del panel; flechas ← → ↑ ↓ y AvPág/RePág con el 3D enfocado (Shift = ×10) |
| Cambiar tamaño | Deslizador *Tamaño* (elige qué borde queda fijo) |
| Centrar | *Centrar en la selección* / *Centrar vista* |
| Medidas | Casilla **Mostrar medidas** (azul: mueble; naranja: selección) |
| Cortes | *Corte de sección* en X, Y o Z; *Rayos X*; ocultar/aislar piezas |

### 2.5 Grupos (cajones y puertas)
- Los cajones y puertas generados ya son **grupos** (*Cajón 1*, *Puerta 1*…).
- Con **Seleccionar: grupo completo** los mueves, renombras, ocultas, aíslas o desagrupas. El grupo se **traslada** (no se redimensiona).
- Muebles antiguos o armados a mano: usa **Agrupar cajones y puertas automáticamente**, o selecciona piezas con Shift, escribe un nombre y pulsa **Agrupar**.

### 2.6 Puerta a medida de un vano
1. Toca una pieza en el 3D y pulsa **← selección** junto a *izquierdo / derecho / inferior / superior*.
2. Elige el **montaje**: sobrepuesta cubriendo el canto, sobrepuesta a medias (puertas contiguas) o embutida al ras.
3. Elige el **lado de las bisagras** (define hacia dónde se abre), la cantidad (0 = automática por altura) y la holgura.
4. **Crear puerta.** Los taladros aparecen en *Resultados* y en *Planos*.

También puedes cambiar el lado y la cantidad de bisagras en la ficha de cualquier puerta.

### 2.7 Choques
**Detectar choques** marca en rojo piezas que se cruzan y avisa de piezas flotantes. **Ver** deja visibles solo esas piezas.

## 3. Material
Tú decides con qué planchas y retazos se calcula:
- **Plancha nueva:** formato de tu tienda (ej. 2500 × 1830).
- **Retazo mío:** medidas reales; se usa **primero**. Un retazo en L se ingresa como dos rectángulos.
- **Traer coincidencias de mi inventario** agrega lo que ya registraste.
- Cantidad vacía = *las que hagan falta*.

## 4. Armado
El programa detecta cada **unión** (donde dos piezas se tocan), las agrupa (estructura, repisas fijas, cajas de cajón, frentes) y, para cada grupo, compara cuántas unidades necesitas con cada método. Elige uno por categoría o **aplica el mismo a todo**. Los herrajes salen de **tu lista de Herrajes**; si falta uno compatible, se avisa.

| Método | Idea |
|---|---|
| Confirmat | Tornillo firme, cabeza visible |
| Minifix | Excéntrico + perno, oculto y desarmable |
| Tarugos + cola | Oculto, depende de la cola |
| Tornillo oculto | De bolsillo, en ángulo |
| Perno de anclaje | Perno pasante + tuerca |
| Tornillo directo | Simple y visible |

## 5. Resultados
Resumen (piezas, planchas nuevas, retazos usados, aprovechamiento, tapacanto, cola, costo), avisos, qué comprar, herrajes, **bisagras y taladros de puertas**, **esquemas de corte** (con secuencia de cortes y sobrantes en rayado), lista de corte (descargable a CSV/Excel) y guía de dónde perforar. **Confirmar fabricación** descuenta del inventario y guarda los sobrantes como retazos (úsalo **una vez** por proyecto).

## 6. Planos
Por cada mueble:
1. **Vista explotada:** cada pieza separada en el aire (separación 30–250 mm, esquina derecha/izquierda). Las piezas numeradas se explican en la leyenda; cajones y puertas llevan etiqueta verde. Lo que queda **detrás** de otra pieza se ve difuminado con borde punteado (se puede apagar).
2. **Mueble armado**, **orden de armado** y cantidad de perforaciones por tipo.
3. **Vistas** frontal, lateral y planta con medidas.
4. **Planos de perforado** por tipo de pieza (las iguales van juntas): `←` distancia desde el borde izquierdo, `↑` desde el borde inferior; círculo hueco = perforación en la **cara**, relleno = en el **canto**. Ø y profundidad salen de tu lista de herrajes (si no, dice *ficha*).

Botón **Imprimir / guardar PDF** (A4 horizontal).

## Inventario, Herrajes y Ajustes
- **Inventario:** biblioteca general de planchas y retazos (cantidad vacía = ilimitada).
- **Herrajes:** registra lo que realmente puedes comprar (con largo y diámetro). Los datos iniciales dicen *EJEMPLO*: cámbialos.
- **Ajustes (por proyecto):** grosor de sierra (kerf, 3,2 mm), margen de saneado (10 mm), tipo de corte, sobrante mínimo (150 mm), luz máxima de repisa (800 mm), penetración del tornillo, reglas de cada método, **bisagras** (Ø cazoleta 35, K 5, profundidad 12,5, 100 mm desde los extremos, placa a 37 mm del frente con tornillos a 32 mm) y cantidad de bisagras por altura. Son puntos de partida: ajústalos con tu experiencia o con la ficha del fabricante.

## Solución de problemas

| Síntoma | Qué hacer |
|---|---|
| `INICIAR.bat` se cierra solo | Ejecuta la versión actual (muestra los errores y hace pausa). Revisa el mensaje. |
| *No encontré Python* | Instala Python desde python.org con **Add to PATH**. La versión de la Microsoft Store no sirve. |
| `No module named 'app.core.…'` | Faltan archivos del programa: copia **todas** las carpetas del repositorio (`app/`, `tests/`). |
| Pantalla sin cambios tras actualizar | Recarga con **Ctrl + F5**. |
| El celular no abre la página | Misma red WiFi, IP correcta (`ipconfig`), permitir el Firewall en red privada. |
| *Address already in use* | Otra ventana del programa está abierta (puerto 8000): ciérrala. |
| No aparece la IA | Abre Ollama y recarga; el resto del programa funciona sin ella. |
| El 3D no se ve | Usa un navegador con WebGL (Edge, Chrome, Firefox). |
