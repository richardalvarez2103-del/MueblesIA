# Cómo contribuir

¡Gracias por interesarte! Este proyecto es una herramienta local de carpintería; las mejoras más útiles son las que la hacen más clara para quien no programa.

## Preparar el entorno

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
pytest -q
uvicorn app.main:app --reload
```

## Reglas del proyecto

- **Unidades:** todo en milímetros.
- **Ejes:** X = ancho, Y = alto, Z = profundidad; el frente del mueble está en Z máximo. `position` es el **centro** de la pieza.
- **Idioma:** interfaz, mensajes de error y documentación en español claro, sin jerga.
- **La lógica va en `app/core/`** (funciones puras y probables sin servidor). `servicio.py` la orquesta y `main.py` solo expone HTTP.
- **Nunca inventes medidas de herrajes:** los valores salen del catálogo del usuario; si falta algo, se avisa.
- **IA:** el modelo no calcula ni decide; solo extrae datos o comenta números ya calculados.
- Agrega **pruebas** para cada regla nueva (`tests/`). Las pruebas de HTTP necesitan `httpx`.

## Flujo

1. Haz un fork y crea una rama (`feature/nombre`).
2. Cambios pequeños y enfocados; `pytest -q` en verde.
3. Abre un Pull Request describiendo qué cambia y cómo lo probaste (idealmente con captura).

## Reportar errores

Incluye: pasos para reproducir, lo que esperabas, lo que ocurrió, mensaje de la ventana negra de `INICIAR.bat` y, si puedes, el proyecto (se guarda en `data/muebles.db`; no subas datos privados).
