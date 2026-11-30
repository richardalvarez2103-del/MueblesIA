"""Armado y herrajes.

- Detecta las UNIONES entre piezas (por contacto) de cada mueble y las agrupa en categorias.
- Para cada categoria puedes elegir un METODO de union (Confirmat, Minifix, Tarugos, Tornillo oculto,
  Perno de anclaje, Tornillo directo) y el programa cuenta las unidades de cada caso.
- Elige los items de TU lista de herrajes: nunca inventa medidas.
- Las bisagras se cuentan por puerta segun el lado de bisagras y la altura (o la cantidad que fijes).
Todo se multiplica por la cantidad de copias de cada mueble.
"""
import math
from collections import defaultdict
from app.models import Project
from app.core.geometry import find_joints
from app.core.puertas import n_bisagras

DESDE = {0: "el extremo izquierdo", 1: "el extremo de abajo", 2: "el extremo de atras"}

METODOS = {
    "confirmat": {"label": "Confirmat (tornillo)", "principal": "confirmat", "rango": True},
    "minifix": {"label": "Minifix (excéntrico + perno)", "principal": "minifix", "rango": False},
    "tarugos": {"label": "Tarugos + cola", "principal": "tarugo", "rango": False},
    "tornillo_oculto": {"label": "Tornillo oculto (de bolsillo)", "principal": "tornillo_oculto", "rango": True},
    "perno_anclaje": {"label": "Perno de anclaje + tuerca", "principal": "perno_anclaje", "rango": False},
    "tornillo_directo": {"label": "Tornillo directo", "principal": "tornillo_fondo", "rango": False},
}
CATEGORIAS = {
    "estructura": "Estructura principal (laterales, tapa, base, divisiones, zócalo)",
    "repisa_fija": "Repisas fijas",
    "caja_cajon": "Cajas de cajón (lados y trasera)",
    "frente_cajon": "Frente de cajón a su caja",
}
TIPO_LABEL = {"confirmat": "Confirmat", "minifix": "Minifix", "tarugo": "Tarugo", "bisagra": "Bisagra",
              "corredera (par)": "Corredera (par)", "soporte_repisa": "Soporte de repisa",
              "tornillo_fondo": "Tornillo directo / fondos", "tirador": "Tirador",
              "tornillo_oculto": "Tornillo oculto", "perno_anclaje": "Perno de anclaje"}


def _pick(catalog, type_, length_range=None, exact_length=None):
    items = [c for c in catalog if c["type"] == type_ and c["active"]]
    if exact_length is not None:
        items = [c for c in items if c["length_mm"] == exact_length]
    if length_range:
        lo, hi = length_range
        ok = [c for c in items if c["length_mm"] is not None and lo <= c["length_mm"] <= hi]
        items = ok or [c for c in items if c["length_mm"] is None]
    items.sort(key=lambda c: (c["length_mm"] or 0))
    return items[0] if items else None


def _add(acc, type_, item, qty, note=""):
    d = acc[(type_, item["id"] if item else None)]
    d["type"], d["qty"] = type_, d["qty"] + qty
    d["item_id"] = item["id"] if item else None
    d["name"] = item["name"] if item else "(falta en tu lista de herrajes)"
    d["price"] = item.get("price") if item else None
    if note and note not in d["notes"]:
        d["notes"].append(note)


def _posiciones(length, n):
    if n <= 1:
        return [round(length / 2)]
    inset = min(50.0, length / 4)
    step = (length - 2 * inset) / (n - 1)
    return [round(inset + i * step) for i in range(n)]


def categoria(j):
    roles = {j.edge_panel.role, j.face_panel.role}
    if roles & {"back", "door", "shelf_adjustable"}:
        return None
    if "drawer_front" in roles:
        return "frente_cajon" if "drawer_box" in roles else None
    if "drawer_box" in roles:
        return "caja_cajon"
    if "shelf" in roles:
        return "repisa_fija"
    return "estructura"


def unidades(j, metodo, project):
    """Unidades de cada tipo de herraje para UNA union con el metodo dado."""
    s = project.settings
    m = s.armado.metodos[metodo]
    n = max(m.minimo, round(j.length_mm / m.espaciado_mm) + 1)
    items = {METODOS[metodo]["principal"]: n}
    if m.tarugos_guia and metodo != "tarugos":
        items["tarugo"] = max(2, round(j.length_mm / s.hardware.dowels_spacing_mm) + 1)
    cola = j.length_mm / 1000 * s.hardware.glue_ml_per_m if m.cola else 0.0
    return n, items, cola


def metodo_de(project, cat):
    a = project.settings.armado
    return a.por_categoria.get(cat, a.defecto)


def calculate_hardware(project: Project, catalog: list) -> dict:
    r = project.settings.hardware
    acc = defaultdict(lambda: {"qty": 0, "notes": []})
    warnings, guia, glue_ml = [], [], 0.0
    multi = len(project.muebles) > 1

    for mu in project.muebles:
        q = mu.qty
        tag = f"{mu.name}: " if multi else ""
        panels = [p for p in mu.panels if not p.exclude_from_cutlist]
        for j in find_joints(panels):
            cat = categoria(j)
            if cat is None:
                continue
            met = metodo_de(project, cat)
            n, items, cola = unidades(j, met, project)
            t = j.face_panel.thickness
            rng = (t + r.min_penetration_mm, t + r.max_penetration_mm)
            label = f"{tag}{j.face_panel.name} / {j.edge_panel.name}"
            principal = METODOS[met]["principal"]
            it = _pick(catalog, principal, rng if METODOS[met]["rango"] else None)
            _add(acc, principal, it, items[principal] * q, label)
            if not it:
                extra = f" con largo entre {rng[0]:.0f} y {rng[1]:.0f} mm" if METODOS[met]["rango"] else ""
                warnings.append(f"Falta en tu lista de herrajes: {TIPO_LABEL.get(principal, principal)}{extra} "
                                f"(método «{METODOS[met]['label']}», unión {label}).")
            if "tarugo" in items and principal != "tarugo":
                d = _pick(catalog, "tarugo")
                _add(acc, "tarugo", d, items["tarugo"] * q, label)
                if not d:
                    warnings.append("Falta el tarugo en tu lista de herrajes.")
            glue_ml += cola * q
            herraje = it["name"] if it else f"{TIPO_LABEL.get(principal, principal)} (falta en tu lista)"
            pos = [round(j.offset_mm + x) for x in _posiciones(j.length_mm, n)]
            guia.append({"mueble": mu.name, "copias": q, "union": label, "categoria": CATEGORIAS[cat],
                         "metodo": METODOS[met]["label"], "pieza_canto": j.edge_panel.name,
                         "pieza_cara": j.face_panel.name, "herraje": herraje, "cantidad": n,
                         "desde": DESDE[j.axis], "posiciones_mm": pos, "con_cola": cola > 0})

        fronts = 0
        for p in panels:
            nm = f"{tag}{p.name}"
            if p.role == "door":
                k = n_bisagras(p, project)
                it = _pick(catalog, "bisagra")
                _add(acc, "bisagra", it, k * q, nm)
                if not it:
                    warnings.append("Falta una bisagra en tu lista de herrajes.")
                fronts += 1
            elif p.role == "drawer_front":
                it = _pick(catalog, "corredera", exact_length=r.slide_length_mm)
                _add(acc, "corredera (par)", it, q, nm)
                if not it:
                    warnings.append(f"Falta una corredera de {r.slide_length_mm:.0f} mm en tu lista de herrajes.")
                fronts += 1
            elif p.role == "shelf_adjustable":
                it = _pick(catalog, "soporte_repisa")
                _add(acc, "soporte_repisa", it, r.shelf_supports_per_shelf * q, nm)
                if not it:
                    warnings.append("Falta el soporte de repisa en tu lista de herrajes.")
            elif p.role == "back":
                it = _pick(catalog, "tornillo_fondo")
                _add(acc, "tornillo_fondo", it, math.ceil(2 * (p.length + p.width) / r.back_screw_spacing_mm) * q, nm)
        if fronts and r.handles_per_front:
            _add(acc, "tirador", _pick(catalog, "tirador"), fronts * r.handles_per_front * q, f"{tag}puertas y frentes")

    return {"lines": list(acc.values()), "glue_ml": round(glue_ml, 1),
            "warnings": list(dict.fromkeys(warnings)), "guia": guia}


def comparar_armado(project: Project, catalog: list) -> dict:
    """Para cada categoria de union y cada metodo: cuantas unidades se necesitarian."""
    tipos_disp = {c["type"] for c in catalog if c["active"]}
    cats = {}
    for mu in project.muebles:
        panels = [p for p in mu.panels if not p.exclude_from_cutlist]
        for j in find_joints(panels):
            c = categoria(j)
            if c is None:
                continue
            d = cats.setdefault(c, {"uniones": 0, "metros": 0.0, "joints": []})
            d["uniones"] += mu.qty
            d["metros"] += j.length_mm / 1000 * mu.qty
            d["joints"].append((j, mu.qty))
    out, totales = [], {m: defaultdict(float) for m in METODOS}
    for cid, d in cats.items():
        metodos = []
        for m, info in METODOS.items():
            it, cola = defaultdict(int), 0.0
            for j, q in d["joints"]:
                _, items, cl = unidades(j, m, project)
                for k, v in items.items():
                    it[k] += v * q
                cola += cl * q
            faltan = [TIPO_LABEL.get(k, k) for k in it if k not in tipos_disp]
            metodos.append({"metodo": m, "label": info["label"],
                            "items": [{"tipo": k, "label": TIPO_LABEL.get(k, k), "qty": v} for k, v in it.items()],
                            "cola_ml": round(cola, 1), "faltan": faltan})
            for k, v in it.items():
                totales[m][k] += v
            totales[m]["_cola_ml"] += cola
        out.append({"id": cid, "nombre": CATEGORIAS[cid], "uniones": d["uniones"],
                    "metros": round(d["metros"], 2), "elegido": metodo_de(project, cid), "metodos": metodos})
    tot = [{"metodo": m, "label": METODOS[m]["label"], "cola_ml": round(v.pop("_cola_ml", 0), 1),
            "items": [{"tipo": k, "label": TIPO_LABEL.get(k, k), "qty": int(q)} for k, q in v.items()]}
           for m, v in totales.items()]
    return {"categorias": out, "totales_todo_con": tot, "defecto": project.settings.armado.defecto}
