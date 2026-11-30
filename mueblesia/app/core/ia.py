"""Conexion con Ollama local (http://localhost:11434). Si no esta disponible, la app sigue funcionando.

El modelo SOLO extrae lo que dijo el usuario. Las preguntas las decide el programa (no el modelo):
solo se pregunta por lo que realmente falta (ancho, alto, profundidad).
"""
import json
import re
import urllib.request
import urllib.error
from typing import Optional
from pydantic import BaseModel

OLLAMA = "http://localhost:11434"


class IAError(Exception):
    pass


class Propuesta(BaseModel):
    resumen: str = ""
    ancho: Optional[float] = None
    alto: Optional[float] = None
    profundidad: Optional[float] = None
    espesor: Optional[float] = None
    columnas: list[str] = []
    modulos: Optional[int] = None
    repisas_por_modulo: Optional[int] = None
    puertas: Optional[int] = None
    cajones: Optional[int] = None
    zocalo: Optional[float] = None
    preguntas: list[str] = []


def _post(path, payload, timeout=180):
    req = urllib.request.Request(OLLAMA + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise IAError("No pude hablar con Ollama. Verifica que este abierto (ollama serve) "
                      f"y que el modelo exista. Detalle: {e}")


def modelos() -> list[str]:
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3) as r:
            return [m["name"] for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return []


SYSTEM_PROPONER = """Eres un asistente de carpinteria de muebles de melamina. Extrae SOLO lo que el usuario dijo, en milimetros. No inventes, no calcules y NO hagas preguntas.
Campos: ancho, alto, profundidad (si dice 'A x B x C' son ancho x alto x profundidad), espesor, zocalo.
Si el usuario describe columnas con puertas/cajones/repisas, llena 'columnas': una linea por columna, celdas de ABAJO hacia ARRIBA separadas por coma.
Formato de linea: [xN] [ancho N] [alto N]: cajon|puerta|repisa [altura del frente en mm], ...
 - 'x2' repite la misma columna 2 veces. 'repisa' es un hueco abierto. Celdas sin altura se reparten el resto.
 - La altura que da el usuario para una puerta o cajon es la altura de su FRENTE.
Ejemplos:
 'dos columnas, puerta abajo de 418 y cajon arriba de 178' -> columnas: ["x2: puerta 418, cajon 178"]
 'cuatro cajones en fila' -> columnas: ["x4: cajon"]
 'una columna con cajon de 150 y tres repisas encima' -> columnas: ["cajon 150, repisa, repisa, repisa"]
Si no hay columnas claras, deja 'columnas' vacio y usa cajones, puertas, modulos y repisas_por_modulo (numeros enteros).
'resumen' = una frase corta. Deja 'preguntas' vacio. Responde solo JSON."""


def _dimensiones(texto: str):
    m = re.search(r"(\d{2,4})\s*[x×*]\s*(\d{2,4})\s*[x×*]\s*(\d{2,4})", texto.lower())
    return tuple(float(g) for g in m.groups()) if m else None


def _normalizar(pr: Propuesta, texto: str) -> Propuesta:
    """Completa con reglas fijas lo que el modelo no entrego y decide las preguntas (sin repetirse)."""
    dims = _dimensiones(texto)
    if dims:
        if pr.ancho is None:
            pr.ancho = dims[0]
        if pr.alto is None:
            pr.alto = dims[1]
        if pr.profundidad is None:
            pr.profundidad = dims[2]
    pr.columnas = [c.strip() for c in pr.columnas if c and c.strip()]
    faltan = [n for n, v in (("el ancho", pr.ancho), ("el alto", pr.alto), ("la profundidad", pr.profundidad)) if v is None]
    pr.preguntas = [f"Falta {', '.join(faltan)} del mueble (en mm)."] if faltan else []
    return pr


def proponer(texto: str, modelo: str) -> Propuesta:
    r = _post("/api/chat", {
        "model": modelo, "stream": False, "format": Propuesta.model_json_schema(),
        "options": {"temperature": 0},
        "messages": [{"role": "system", "content": SYSTEM_PROPONER},
                     {"role": "user", "content": texto}]})
    try:
        pr = Propuesta.model_validate_json(r["message"]["content"])
    except Exception as e:
        raise IAError(f"La IA devolvio una respuesta que no pude interpretar: {e}")
    return _normalizar(pr, texto)


SYSTEM_REVISAR = (
    "Eres un carpintero experto explicando a un aficionado, en espanol claro. Te entrego el resumen de un "
    "proyecto (uno o varios muebles, con su cantidad de copias) con los numeros YA calculados por el programa. "
    "NO recalcules ni inventes cifras: usa solo las entregadas. Explica en pocas lineas que se necesita comprar, "
    "senala riesgos o errores de diseno y sugiere mejoras concretas, incluyendo si el metodo de union elegido "
    "es razonable para cada tipo de union. Ejes: X ancho, Y alto, Z profundidad (el frente esta en Z mayor); "
    "cada pieza lista su centro y su espesor. Si hay choques o piezas flotantes, explica cual es el problema "
    "probable y como corregirlo. Si falta informacion, dilo.")


def revisar(resumen: str, modelo: str) -> str:
    r = _post("/api/chat", {"model": modelo, "stream": False, "options": {"temperature": 0.2},
                            "messages": [{"role": "system", "content": SYSTEM_REVISAR},
                                         {"role": "user", "content": resumen}]})
    return r["message"]["content"]
