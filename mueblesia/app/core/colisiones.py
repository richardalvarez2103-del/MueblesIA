"""Deteccion de choques entre piezas de un mismo mueble (cajas alineadas a los ejes) y piezas flotantes."""
from app.core.geometry import aabb


def detectar(panels, tol=0.5, gap=1.0):
    boxes = [(p, *aabb(p)) for p in panels]
    choques, toca = [], set()
    for i, (a, alo, ahi) in enumerate(boxes):
        for b, blo, bhi in boxes[i + 1:]:
            ov = [min(ahi[k], bhi[k]) - max(alo[k], blo[k]) for k in range(3)]
            if all(o > tol for o in ov):
                choques.append({"a": a.id, "b": b.id, "nombre_a": a.name, "nombre_b": b.name,
                                "solape_mm": [round(o, 1) for o in ov],
                                "volumen_mm3": round(ov[0] * ov[1] * ov[2])})
            if all(o >= -gap for o in ov):
                toca.add(a.id)
                toca.add(b.id)
    flotantes = [{"id": p.id, "nombre": p.name} for p in panels if p.id not in toca]
    return {"choques": choques, "flotantes": flotantes}


def detectar_proyecto(project):
    """Revisa cada mueble por separado (los muebles no comparten espacio)."""
    out = {"choques": [], "flotantes": []}
    for m in project.muebles:
        r = detectar(m.panels)
        out["choques"] += [{**c, "mueble": m.id, "mueble_nombre": m.name} for c in r["choques"]]
        out["flotantes"] += [{**f, "mueble": m.id, "mueble_nombre": m.name} for f in r["flotantes"]]
    return out
