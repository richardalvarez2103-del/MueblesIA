"""Planos de armado: donde perforar cada pieza (tornillos, tarugos, cazoletas de bisagra).

Para cada union detectada (pieza de CARA + pieza de CANTO) calcula las marcas en coordenadas LOCALES de cada
pieza: u = distancia al borde izquierdo (a lo largo del LARGO), v = distancia al borde inferior (a lo largo del
ANCHO), ambas desde la esquina minima de la pieza dibujada con su largo horizontal.
Los diametros y profundidades salen de TU lista de herrajes (si los cargaste); si no, se indica "ver ficha".
Los detalles finos (broca, profundidad exacta) dependen de cada herraje: sigue siempre la ficha del fabricante.
"""
from app.models import Project, Panel
from app.core.geometry import aabb, find_joints, FACE_AXES, AX
from app.core.hardware import categoria, unidades, metodo_de, METODOS, _pick, _posiciones, CATEGORIAS, TIPO_LABEL
from app.core.puertas import guia_puertas

# etiquetas por metodo: (marca en la CARA, marca en el CANTO)
ETQ = {
    "confirmat": ("Confirmat: paso en la cara", "Confirmat: guía en el canto"),
    "minifix": ("Minifix: marca en la cara (ver ficha)", "Minifix: marca en el canto (ver ficha)"),
    "tarugos": ("Tarugo: taladro en la cara", "Tarugo: taladro en el canto"),
    "tornillo_oculto": ("Tornillo oculto: marca en la cara", "Tornillo oculto: marca en el canto"),
    "perno_anclaje": ("Perno de anclaje: marca en la cara (ver ficha)", "Perno de anclaje: marca en el canto (ver ficha)"),
    "tornillo_directo": ("Tornillo directo: paso en la cara", "Tornillo directo: guía en el canto"),
}


def _local(p: Panel, w):
    lo, _ = aabb(p)
    la, wa = FACE_AXES[p.normal]
    return round(w[la] - lo[la], 1), round(w[wa] - lo[wa], 1)


def _lado_canto(p: Panel, k: int, hacia_max: bool):
    """Borde de la pieza (dibujada con largo horizontal) que mira hacia el eje k."""
    la, wa = FACE_AXES[p.normal]
    if k == la:
        return "der" if hacia_max else "izq"
    return "sup" if hacia_max else "inf"


def _hoyos_union(j, met, project, catalog, n, items):
    F, E = j.face_panel, j.edge_panel
    fl, fh = aabb(F)
    el, eh = aabb(E)
    k, ja = AX[F.normal], j.axis
    m = ({0, 1, 2} - {k, ja}).pop()
    s_pos = (el[k] + eh[k]) / 2 > (fl[k] + fh[k]) / 2          # E queda del lado + de F
    k_cara = fh[k] if s_pos else fl[k]
    k_canto = el[k] if s_pos else eh[k]
    cm = (el[m] + eh[m]) / 2
    r = project.settings.hardware
    t = F.thickness
    rng = (t + r.min_penetration_mm, t + r.max_penetration_mm)
    principal = METODOS[met]["principal"]
    it = _pick(catalog, principal, rng if METODOS[met]["rango"] else None)
    diam = (it or {}).get("diameter_mm")
    largo = (it or {}).get("length_mm")
    etq_c, etq_k = ETQ[met]
    lado_canto = _lado_canto(E, k, not s_pos)
    union = f"{F.name} / {E.name}"
    out = {F.id: [], E.id: []}

    def poner(xs, tipo_extra=""):
        for x in xs:
            wj = el[ja] + j.offset_mm + x
            P = [0, 0, 0]
            P[ja], P[m], P[k] = wj, cm, k_cara
            u, v = _local(F, P)
            out[F.id].append({"lugar": "cara", "u": u, "v": v, "tipo": principal if not tipo_extra else tipo_extra,
                              "etq": etq_c if not tipo_extra else "Tarugo guía: taladro en la cara",
                              "diam": diam if not tipo_extra else None,
                              "prof": "pasante" if met in ("confirmat", "tornillo_directo") and not tipo_extra else None,
                              "union": union, "metodo": METODOS[met]["label"],
                              "contra": f"cara que toca a «{E.name}»"})
            P2 = [0, 0, 0]
            P2[ja], P2[m], P2[k] = wj, cm, k_canto
            u2, v2 = _local(E, P2)
            prof = f"≈ {round(largo - t)} mm" if (largo and met == "confirmat" and not tipo_extra) else None
            out[E.id].append({"lugar": "canto", "canto": lado_canto, "u": u2, "v": v2,
                              "tipo": principal if not tipo_extra else tipo_extra,
                              "etq": etq_k if not tipo_extra else "Tarugo guía: taladro en el canto",
                              "diam": diam if not tipo_extra else None, "prof": prof, "union": union,
                              "metodo": METODOS[met]["label"], "contra": f"canto que toca a «{F.name}»"})

    poner([x for x in _posiciones(j.length_mm, n)])
    if "tarugo" in items and met != "tarugos":
        guia_x = _posiciones(j.length_mm, items["tarugo"])
        principal_x = _posiciones(j.length_mm, n)
        poner([x for x in guia_x if all(abs(x - y) > 15 for y in principal_x)], tipo_extra="tarugo")
    return out


def planos(project: Project, catalog: list) -> dict:
    guia = guia_puertas(project)
    gi = iter(guia)
    muebles, avisos = [], []
    for mu in project.muebles:
        panels = [p for p in mu.panels if not p.exclude_from_cutlist]
        huecos = {p.id: [] for p in panels}
        for j in find_joints(panels):
            cat = categoria(j)
            if cat is None:
                continue
            met = metodo_de(project, cat)
            n, items, _ = unidades(j, met, project)
            for pid, hs in _hoyos_union(j, met, project, catalog, n, items).items():
                huecos[pid] += hs
        for p in panels:
            if p.role != "door":
                continue
            g = next(gi)
            if p.normal != "z":
                avisos.append(f"La puerta «{p.name}» no está de frente: sus cazoletas no se dibujan (ver tabla en Resultados).")
                continue
            W, H = g["ancho"], g["alto"]
            c = g["centro_desde_canto"]
            for x in g["puntos"]:
                a = x["desde_inicio"]
                u, v = {"izquierda": (c, a), "derecha": (W - c, a), "arriba": (a, H - c), "abajo": (a, c)}[g["lado"]]
                huecos[p.id].append({"lugar": "cara", "u": u, "v": v, "tipo": "bisagra", "etq": "Cazoleta de bisagra (cara interior)",
                                     "diam": g["copa_diam"], "prof": f"≈ {g['copa_prof']} mm", "union": f"Bisagra {x['n']}",
                                     "metodo": f"bisagras a la {g['lado']}", "contra": "cara interior de la puerta (la que mira al mueble)"})
        piezas = []
        for p in panels:
            hs = huecos[p.id]
            for i, h in enumerate(hs, 1):
                h["n"] = i
            piezas.append({"id": p.id, "nombre": p.name, "grupo": p.grupo, "rol": p.role, "material": p.material_id,
                           "largo": p.length, "ancho": p.width, "espesor": p.thickness, "cantos": list(p.edges),
                           "huecos": hs})
        muebles.append({"id": mu.id, "nombre": mu.name, "copias": mu.qty, "piezas": piezas})
    return {"muebles": muebles, "avisos": avisos}
