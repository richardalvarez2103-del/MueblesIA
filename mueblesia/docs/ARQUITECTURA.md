# Arquitectura y funciones

```
Navegador (index.html + planos.js)  ──HTTP/JSON──▶  FastAPI (app/main.py)
                                                       │
                                              app/servicio.py  (orquesta)
                                                       │
                       ┌───────────────────────────────┼───────────────────────────┐
                  app/core/* (lógica pura)        app/db.py (SQLite)         app/core/ia.py (Ollama)
```

**Principios:** todo en mm · lógica pura en `core/` (probable sin servidor) · `servicio.py` coordina · `main.py` solo traduce a HTTP · la IA nunca calcula · los herrajes salen del catálogo del usuario.

**Convención geométrica:** X ancho, Y alto, Z profundidad (frente en Z máximo). `Panel.position` es el **centro**. `normal` indica el eje del espesor; largo/ancho recorren los otros dos ejes: normal `x` → largo en Y, ancho en Z · normal `y` → largo en X, ancho en Z · normal `z` → largo en X, ancho en Y.

---

## `app/models.py` – modelo de datos (Pydantic)
| Clase | Descripción |
|---|---|
| `Panel` | Una pieza: medidas, posición (centro), material, veta, tapacanto (4 cantos), `role`, `grupo`, y para puertas `bisagra_lado`, `bisagras_n`, `montaje` |
| `Mueble` | Lista de piezas + `qty` (copias iguales) |
| `Stock` | Plancha o retazo **asignado** al proyecto (`is_offcut`, `quantity` = ilimitada si es `None`, `inv_id`) |
| `HardwareRules` | Reglas editables de herrajes y bisagras (K, Ø cazoleta, 100 mm, placa 37/32, etc.) |
| `MetodoRule`, `ArmadoRules` | Separación, mínimo, tarugos guía y cola por método; método por categoría |
| `Settings` | Kerf, margen, estilo de corte, retazo mínimo, luz máxima, herrajes y armado |
| `Project` | Muebles + planchas asignadas + ajustes. Migra proyectos antiguos (`panels` → `muebles`) |

Roles: `structure`, `door`, `drawer_front`, `drawer_box`, `shelf`, `shelf_adjustable`, `back`, `other`.

## `app/core/` – motor de cálculo

### `geometry.py`
- `aabb(panel)` → `(lo, hi)` caja alineada a los ejes.
- `find_joints(panels, tol, min_overlap)` → lista de `Joint` (pieza de **cara**, pieza de **canto**, largo de unión, eje, desplazamiento) detectada por contacto.

### `expand.py`
- `expandir(project)` → piezas planas con id único y nombre con prefijo de mueble/copia, y diccionario de información.

### `nesting.py` – optimizador de cortes
- `generate_cutlist(panels, stocks, kerf, margin, style, min_retazo)` → `(grupos, no_ubicadas)`.
  - Agrupa por material/espesor; **primero retazos, luego planchas nuevas**.
  - Prueba varias estrategias (tiras horizontal/transpuesta, guillotina por mejor ajuste, MaxRects en modo libre) y varios órdenes; elige menos plancha nueva y, a igualdad, sobrante más grande y agrupado.
- `usable_leftovers(bin, kerf, margin, min_mm)` → rectángulos de sobrante aprovechable.
- Cada plancha trae `pasos` con la secuencia de cortes.

### `bom.py`
- `calculate(project)` → piezas numeradas, superficie neta por material, tapacanto por espesor, planchas usadas, esquemas con piezas y retazos, aprovechamiento y piezas sin ubicar (con motivo: `no-stock`, `too-big`, `grain-locked`, `no-space`).

### `hardware.py`
- `categoria(joint)` → `estructura | repisa_fija | caja_cajon | frente_cajon | None`.
- `unidades(joint, método, project)` → cantidad por unión, herrajes por tipo y cola.
- `calculate_hardware(project, catálogo)` → líneas de herrajes, cola, advertencias y **guía de armado** (posiciones de perforación por unión). Cuenta bisagras, correderas, soportes, tiradores y tornillos de fondo.
- `comparar_armado(project, catálogo)` → unidades necesarias por método y categoría.
- `metodo_de(project, categoría)`.

### `puertas.py`
- `crear_puerta_en_vano(mueble, izq, der, abajo, arriba, montaje, lado, luz, …)` → `Panel` de puerta ajustado al vano (sobrepuesta completa/media o embutida).
- `guia_puertas(project)` → por puerta: lado, apertura, nº de bisagras y posiciones (desde extremos y en el mueble).
- `n_bisagras(panel, project)`, `lado_sugerido(panel, mueble)`, `asignar_lados(paneles)`.

### `planos.py`
- `planos(project, catálogo)` → por mueble y pieza, lista de **marcas de perforado** con coordenadas locales (`u` desde el borde izquierdo, `v` desde el inferior), lugar (`cara`/`canto`), tipo, Ø, profundidad y unión. Incluye las cazoletas de bisagra en las puertas.

### `generador.py`
- `ParamsMueble`, `generar(p)` → cuerpo con módulos, repisas, puertas y cajones.
- `ParamsDistribucion`, `generar_distribucion(p)` → distribución por columnas con tablas separadoras y frentes de altura exacta.
- `parsear_columnas(líneas)` → `ColumnaSpec` (acepta `xN`, `ancho`, `alto`, plurales y tildes).
- Valida y devuelve errores legibles (alturas que no calzan, corredera que no cabe, etc.).

### `colisiones.py`
- `detectar(panels)` / `detectar_proyecto(project)` → choques (volumen de solape) y piezas flotantes, por mueble.

### `revision.py`
- `revisar(project, bom, info)` → avisos: repisas con luz excesiva, estructura delgada, mueble alto y poco profundo, choques, flotantes, material sin asignar o piezas que no caben.

### `ia.py` (opcional)
- `modelos()`, `proponer(texto, modelo)` → `Propuesta` (medidas y columnas); `revisar(resumen, modelo)` → comentario.
- El **programa** completa las dimensiones `A x B x C` y decide las preguntas (`_normalizar`). `IAError` si Ollama no responde.

## `app/db.py` – SQLite (`data/muebles.db`)
`save`, `load`, `list_projects`, `delete_project`, `backup`; inventario `st_list/st_add/st_update/st_delete`; herrajes `hw_list/hw_add/hw_update/hw_delete`. Carga datos de ejemplo (`seed_hardware.json`) y agrega tipos nuevos sin pisar lo que editaste.

## `app/servicio.py`
`obtener`, `calcular_todo`, `armado`, `generar_en_proyecto`, `generar_distribucion_en_proyecto`, `puerta_en_vano`, `sugerir_planchas`, `duplicar`, `colisiones`, `fabricar` (descuenta inventario y guarda retazos), `resumen_para_ia`.

## `app/main.py`
Rutas HTTP (ver [API](API.md)). Sirve `index.html` inyectándole `planos.js` y el resto de `app/static/`.

## Frontend

### `app/static/index.html` (sin dependencias)
- **Visor 3D WebGL propio:** `glInit`, `draw`, `pick`, `panBy`, `centrarSel`, cámara orbital con desplazamiento, rayos X, cortes de sección, selección múltiple.
- **Diseño:** `generarM`, `generarD`, `iaProponer`, `crearVano`, `autoAgrupar`, grupos (`selGrupo`, `agruparMulti`), editor flotante (`renderEd`), tabla de piezas.
- **Pasos:** `vProyectos`, `vDiseno`, `vMaterial`, `vArmado`, `vResultados` (`svgSheet`, `htmlPuertas`, `csvCorte`), `vPlanchas`, `vHerrajes`, `vAjustes`.
- Autoguardado con retardo (`guardar` / `guardarYa`).

### `app/static/planos.js`
- `medidas()` – cotas sobre el 3D (superpone un canvas 2D proyectando con la misma cámara).
- `vPlanos`, `cuerpoPlanos` – informe imprimible.
- `isoSVG` – vista isométrica; explota por capas, ordena por **oclusión real** (ordenamiento topológico) y dibuja difuminado lo tapado.
- `vista` (frontal/lateral/planta), `planoPieza` (plano de perforado con cotas en cadena), `agrupar` (piezas iguales).

## Pruebas (`tests/`)
`test_app.py` (flujo completo, migración, métodos de armado, fabricar, HTTP) · `test_distribucion.py` (columnas, casos reales) · `test_ia.py` · `test_puertas.py` · `test_planos.py`. La base se redirige a un archivo temporal (`conftest.py`).

## Ideas pendientes
Piezas no rectangulares · marcado de cazoletas y placas sobre el 3D · exportación DXF/CNC · correderas y soportes en los planos de perforado · autenticación opcional para uso en red.
