# API HTTP

Servidor FastAPI en `http://localhost:8000`. Documentación interactiva automática en `/docs` (Swagger). Cuerpos y respuestas en JSON. Errores: `400` (datos inválidos, mensaje legible), `404` (no existe), `503` (Ollama no disponible).

## Proyectos
| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/projects` | Lista proyectos (`id`, `name`, `updated`) |
| POST | `/api/projects` | Crea un proyecto (`Project`) → `{id}` |
| GET | `/api/projects/{pid}` | Devuelve el proyecto completo |
| PUT | `/api/projects/{pid}` | Guarda el proyecto completo |
| DELETE | `/api/projects/{pid}` | Elimina el proyecto |
| POST | `/api/projects/{pid}/duplicar` | Copia el proyecto → `{id}` |

## Generación y edición
| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/projects/{pid}/generar?mueble=ID` | Asistente rápido (`ParamsMueble`) |
| POST | `/api/projects/{pid}/distribucion?mueble=ID` | Distribución por columnas (`ParamsDistribucion` con `columnas: [..]`) |
| POST | `/api/projects/{pid}/puerta_vano?mueble=ID` | Crea una puerta a medida de un vano (`izq, der, abajo, arriba`, `montaje`, `lado`, `luz`, `bisagras_n`, `material`, `espesor`) |
| POST | `/api/projects/{pid}/sugerir_planchas` | Agrega al proyecto las planchas del inventario que coinciden |

## Cálculos
| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/projects/{pid}/calcular` | Lista de cortes, esquemas, herrajes, avisos, costos y guía de puertas |
| POST | `/api/projects/{pid}/armado` | Compara métodos de unión por categoría |
| POST | `/api/projects/{pid}/colisiones` | Choques y piezas flotantes |
| POST | `/api/projects/{pid}/planos` | Marcas de perforado por pieza (tornillos, tarugos, cazoletas) |
| POST | `/api/projects/{pid}/fabricar` | Descuenta inventario y guarda retazos sobrantes |
| POST | `/api/backup` | Copia la base a `data/respaldos/` |

## Inventario y herrajes
| Método | Ruta | Descripción |
|---|---|---|
| GET/POST | `/api/planchas` | Lista / agrega planchas y retazos |
| PUT/DELETE | `/api/planchas/{id}` | Edita / elimina |
| GET/POST | `/api/hardware` | Lista / agrega herrajes |
| PUT/DELETE | `/api/hardware/{id}` | Edita / elimina |

## IA (Ollama, opcional)
| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/ia/modelos` | Modelos disponibles (vacío si Ollama no responde) |
| POST | `/api/ia/proponer` | Extrae medidas y columnas de un texto (`texto`, `modelo`) |
| POST | `/api/projects/{pid}/ia/revisar` | Comentario del diseño con los números ya calculados |

## Interfaz
| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | `index.html` con el módulo `planos.js` inyectado |
| GET | `/planos.js`, … | Archivos estáticos de `app/static/` |
