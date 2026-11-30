"""Revision automatica del diseno con reglas simples (sin IA). Los umbrales son reglas
generales ajustables en Ajustes; no reemplazan un calculo estructural."""
from app.models import Project
from app.core.colisiones import detectar_proyecto

RAZON = {
    "no-stock": "No asignaste ninguna plancha de '{mat}' de {esp} mm. Hazlo en el paso 3 (Material).",
    "too-big": "La pieza '{n}' es mas grande que cualquiera de las planchas asignadas.",
    "grain-locked": "La pieza '{n}' cabria girada, pero su veta no lo permite.",
    "no-space": "Las planchas asignadas no alcanzan para '{n}'. Aumenta la cantidad o agrega otra en el paso 3.",
}


def revisar(project: Project, bom: dict, info_piezas: dict) -> list[dict]:
    s, out = project.settings, []
    multi = len(project.muebles) > 1
    for m in project.muebles:
        tag = f"[{m.name}] " if multi else ""
        for p in m.panels:
            if p.role in ("shelf", "shelf_adjustable"):
                span = max(p.length, p.width)
                if span > s.max_span_mm:
                    out.append({"nivel": "aviso", "texto":
                        f"{tag}'{p.name}' mide {span:.0f} mm sin apoyo intermedio. Con {p.thickness:.0f} mm de espesor "
                        f"puede combarse con peso (limite que tienes configurado: {s.max_span_mm:.0f} mm). "
                        "Considera una division vertical o un refuerzo."})
            if p.role == "structure" and p.thickness < 15:
                out.append({"nivel": "aviso", "texto": f"{tag}'{p.name}' es estructural y solo tiene {p.thickness:.0f} mm."})
        lat = [p for p in m.panels if p.normal == "x" and p.role == "structure"]
        if lat:
            h = max(max(p.length, p.width) for p in lat)
            d = min(min(p.length, p.width) for p in lat)
            if h > 4 * d and h > 1200:
                out.append({"nivel": "aviso", "texto":
                    f"{tag}El mueble es alto ({h:.0f} mm) y poco profundo ({d:.0f} mm): conviene fijarlo a la pared."})
    col = detectar_proyecto(project)
    for c in col["choques"]:
        sx, sy, sz = c["solape_mm"]
        tag = f"[{c['mueble_nombre']}] " if multi else ""
        out.append({"nivel": "error", "texto":
            f"{tag}Choque: '{c['nombre_a']}' y '{c['nombre_b']}' se cruzan ({sx} x {sy} x {sz} mm). "
            "Revisa posiciones o medidas."})
    for f in col["flotantes"]:
        tag = f"[{f['mueble_nombre']}] " if multi else ""
        out.append({"nivel": "aviso", "texto": f"{tag}'{f['nombre']}' no toca ninguna otra pieza (¿está flotando?)."})
    vistos = set()
    for u in bom["unplaced"]:
        if u["reason"] == "no-stock":
            pz = next((x for x in bom["piezas"] if x["id"] == u["panel_id"]), None)
            clave = (pz["material"], pz["espesor"]) if pz else None
            if clave in vistos:
                continue
            vistos.add(clave)
            out.append({"nivel": "error", "texto": RAZON["no-stock"].format(
                mat=pz["material"] if pz else "?", esp=f"{pz['espesor']:g}" if pz else "?", n=u["name"])})
        else:
            out.append({"nivel": "error", "texto": RAZON[u["reason"]].format(n=u["name"], mat="", esp="")})
    return out
