"""Calculo de planchas, superficies y tapacantos (considera todos los muebles y sus copias)."""
from collections import defaultdict
from app.models import Project
from app.core.expand import expandir
from app.core.nesting import generate_cutlist, usable_leftovers


def calculate(project: Project) -> dict:
    s = project.settings
    pieces, info = expandir(project)
    stocks = {x.id: x for x in project.stocks}

    area_m2 = defaultdict(float)
    for p in pieces:
        area_m2[(p.material_id, p.thickness)] += p.length * p.width / 1e6

    edge_m = defaultdict(float)
    for p in pieces:
        la, lb, wa, wb = p.edges
        edge_m[p.edge_band_mm] += (p.length * (la + lb) + p.width * (wa + wb)) / 1000

    groups, unplaced = generate_cutlist(pieces, project.stocks, s.kerf, s.margin, s.style, s.retazo_min_mm)
    sheets, new_area, new_used = [], 0.0, 0.0
    for g in groups:
        for i, b in enumerate(g["bins"], 1):
            if not b.offcut:
                new_area += b.area
                new_used += b.used_area
            left = usable_leftovers(b, s.kerf, s.margin, s.retazo_min_mm)
            sheets.append({
                "material_id": g["material_id"], "thickness": g["thickness"],
                "stock_id": b.stock_id, "offcut": b.offcut, "index": i,
                "length": b.length, "width": b.width,
                "utilization_pct": round(b.utilization * 100, 1),
                "placements": [vars(pl) for pl in b.placements],
                "retazos": [{"x": round(r.x, 1), "y": round(r.y, 1), "w": round(r.w, 1), "h": round(r.h, 1)} for r in left],
                "pasos": b.pasos,
            })
    sheets.sort(key=lambda x: (not x["offcut"]))
    count = defaultdict(int)
    for sh in sheets:
        count[sh["stock_id"]] += 1
    piezas = [{"n": i + 1, "id": p.id, "nombre": p.name, "mueble": info[p.id]["mueble"],
               "material": p.material_id, "largo": p.length, "ancho": p.width, "espesor": p.thickness,
               "cantos": list(p.edges), "canto_mm": p.edge_band_mm} for i, p in enumerate(pieces)]
    return {
        "piece_count": len(pieces),
        "piezas": piezas,
        "net_area_m2": [{"material_id": m, "thickness": t, "m2": round(a, 4)}
                        for (m, t), a in area_m2.items()],
        "edge_banding_m": {str(k): round(v, 3) for k, v in edge_m.items()},
        "sheets_by_stock": dict(count),
        "sheets": sheets,
        "overall_utilization_pct": round(100 * new_used / new_area, 1) if new_area else 0.0,
        "unplaced": [vars(u) for u in unplaced],
    }
