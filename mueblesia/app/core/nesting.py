"""Optimizador de cortes 2D.

Primero se usan los retazos asignados; luego las planchas nuevas. Se prueban varias
estrategias (por TIRAS y guillotina por mejor ajuste) y se elige la que usa menos plancha
nueva y, a igualdad, deja el sobrante mas grande y agrupado (retazos utiles).
Implementacion propia, inspirada en la idea general de Panelizer (MIT).
"""
from dataclasses import dataclass, field
from app.models import Panel

TOL = 0.8


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float


@dataclass
class Placement:
    panel_id: str
    name: str
    x: float
    y: float
    w: float
    h: float
    rotated: bool


@dataclass
class Bin:
    stock_id: str
    length: float
    width: float
    offcut: bool = False
    free: list = field(default_factory=list)
    placements: list = field(default_factory=list)
    used_area: float = 0.0
    pasos: list = field(default_factory=list)

    @property
    def area(self):
        return self.length * self.width

    @property
    def utilization(self):
        return self.used_area / self.area if self.area else 0.0


@dataclass
class Unplaced:
    panel_id: str
    name: str
    reason: str  # no-stock | too-big | grain-locked | no-space


def footprints(p: Panel):
    if p.grain == "length":
        return [(p.length, p.width, False)]
    if p.grain == "width":
        return [(p.width, p.length, True)]
    return [(p.length, p.width, False), (p.width, p.length, True)]


def usable_leftovers(b: Bin, kerf, margin, min_mm):
    uL, uW = b.length - 2 * margin, b.width - 2 * margin
    out = []
    for r in b.free:
        w = r.w - (kerf if r.x + r.w >= uL + kerf - 1e-6 else 0)
        h = r.h - (kerf if r.y + r.h >= uW + kerf - 1e-6 else 0)
        if min(w, h) >= min_mm:
            out.append(Rect(margin + r.x, margin + r.y, w, h))
    return sorted(out, key=lambda r: -r.w * r.h)


def _best_fit(bin_, p, kerf):
    best, key = None, (float("inf"), float("inf"))
    for w, h, rot in footprints(p):
        rw, rh = w + kerf, h + kerf
        for fr in bin_.free:
            if rw > fr.w + 1e-9 or rh > fr.h + 1e-9:
                continue
            lw, lh = fr.w - rw, fr.h - rh
            k = (min(lw, lh), max(lw, lh))
            if k < key:
                key, best = k, (fr, rw, rh, w, h, rot)
    return best


def _carve_guillotine(rule):
    def carve(bin_, fr, rw, rh):
        lw, lh = fr.w - rw, fr.h - rh
        across = (lw <= lh) if rule == "shorter" else (lw > lh)
        if across:
            beside = Rect(fr.x + rw, fr.y, lw, rh)
            below = Rect(fr.x, fr.y + rh, fr.w, lh)
        else:
            beside = Rect(fr.x + rw, fr.y, lw, fr.h)
            below = Rect(fr.x, fr.y + rh, rw, lh)
        bin_.free = [r for r in bin_.free if r is not fr]
        bin_.free += [r for r in (beside, below) if r.w > 1e-9 and r.h > 1e-9]
    return carve


def _split(fr, u):
    if (u.x >= fr.x + fr.w or u.x + u.w <= fr.x or u.y >= fr.y + fr.h or u.y + u.h <= fr.y):
        return [fr]
    out = []
    if u.y > fr.y: out.append(Rect(fr.x, fr.y, fr.w, u.y - fr.y))
    if u.y + u.h < fr.y + fr.h:
        out.append(Rect(fr.x, u.y + u.h, fr.w, fr.y + fr.h - (u.y + u.h)))
    if u.x > fr.x: out.append(Rect(fr.x, fr.y, u.x - fr.x, fr.h))
    if u.x + u.w < fr.x + fr.w:
        out.append(Rect(u.x + u.w, fr.y, fr.x + fr.w - (u.x + u.w), fr.h))
    return out


def _contains(a, b):
    return a.x <= b.x and a.y <= b.y and a.x + a.w >= b.x + b.w and a.y + a.h >= b.y + b.h


def _carve_maxrects(bin_, fr, rw, rh):
    u = Rect(fr.x, fr.y, rw, rh)
    parts = [s for r in bin_.free for s in _split(r, u)]
    bin_.free = [r for i, r in enumerate(parts)
                 if not any(j != i and _contains(o, r) for j, o in enumerate(parts))]


def _commit(b, p, fit, margin, carve):
    fr, rw, rh, w, h, rot = fit
    carve(b, fr, rw, rh)
    b.placements.append(Placement(p.id, p.name, margin + fr.x, margin + fr.y, w, h, rot))
    b.used_area += p.length * p.width


def _classify(p, slots):
    turn = any(min(p.length, p.width) <= min(s["uL"], s["uW"]) and
               max(p.length, p.width) <= max(s["uL"], s["uW"]) for s in slots)
    return "grain-locked" if turn else "too-big"


def _new_bin(slot, kerf):
    st = slot["stock"]
    return Bin(st.id, st.length, st.width, st.is_offcut,
               free=[Rect(0, 0, slot["uL"] + kerf, slot["uW"] + kerf)])


def _pack(panels, slots, kerf, margin, carve):
    bins, unplaced = [], []
    for p in panels:
        fits = [s for s in slots if any(w <= s["uL"] and h <= s["uW"] for w, h, _ in footprints(p))]
        if not fits:
            unplaced.append(Unplaced(p.id, p.name, _classify(p, slots)))
            continue
        placed = False
        for b in sorted(bins, key=lambda b: b.area):
            fit = _best_fit(b, p, kerf)
            if fit:
                _commit(b, p, fit, margin, carve)
                placed = True
                break
        if placed:
            continue
        slot = next((s for s in fits if s["left"] > 0), None)
        if not slot:
            unplaced.append(Unplaced(p.id, p.name, "no-space"))
            continue
        slot["left"] -= 1
        b = _new_bin(slot, kerf)
        _commit(b, p, _best_fit(b, p, kerf), margin, carve)
        bins.append(b)
    return bins, unplaced, {s["stock"].id: s["left"] for s in slots}


def _pack_shelves(panels, slots, kerf, margin, transposed):
    """Tiras a lo largo de la plancha (o a lo ancho si transposed). Deja un sobrante grande."""
    bins, unplaced, info = [], [], {}

    def ab(w, h):
        return (h, w) if transposed else (w, h)

    for p in panels:
        fps = footprints(p)
        fits = [s for s in slots if any(
            (lambda a, b: a <= (s["uW"] if transposed else s["uL"]) and b <= (s["uL"] if transposed else s["uW"]))(*ab(w, h))
            for w, h, _ in fps)]
        if not fits:
            unplaced.append(Unplaced(p.id, p.name, _classify(p, slots)))
            continue
        done = False
        for b in sorted(bins, key=lambda b: b.area):
            A = (b.width if transposed else b.length) - 2 * margin
            B = (b.length if transposed else b.width) - 2 * margin
            sh = info[id(b)]
            best = None
            for s in sh["shelves"]:
                for w, h, rot in fps:
                    a, bb = ab(w, h)
                    if bb + kerf <= s["h"] + 1e-9 and a + kerf <= A + kerf - s["x"] + 1e-9:
                        k = (A + kerf - s["x"] - (a + kerf), s["h"] - (bb + kerf))
                        if best is None or k < best[0]:
                            best = (k, s, w, h, rot, a, bb)
            if best is None:
                ycur = sh["ycur"]
                cand = None
                for w, h, rot in fps:
                    a, bb = ab(w, h)
                    if a <= A and ycur + bb + kerf <= B + kerf + 1e-9:
                        if cand is None or bb < cand[4]:
                            cand = (w, h, rot, a, bb)
                if cand:
                    w, h, rot, a, bb = cand
                    s = {"x": 0.0, "y": ycur, "h": bb + kerf, "items": []}
                    sh["shelves"].append(s)
                    sh["ycur"] = ycur + bb + kerf
                    best = (None, s, w, h, rot, a, bb)
            if best:
                _, s, w, h, rot, a, bb = best
                _place_shelf(b, s, p, w, h, rot, a, kerf, margin, transposed)
                done = True
                break
        if done:
            continue
        slot = next((s for s in fits if s["left"] > 0), None)
        if not slot:
            unplaced.append(Unplaced(p.id, p.name, "no-space"))
            continue
        slot["left"] -= 1
        b = _new_bin(slot, kerf)
        info[id(b)] = {"shelves": [], "ycur": 0.0}
        bins.append(b)
        A = (b.width if transposed else b.length) - 2 * margin
        cand = None
        for w, h, rot in fps:
            a, bb = ab(w, h)
            if a <= A and bb <= (b.length if transposed else b.width) - 2 * margin:
                if cand is None or bb < cand[4]:
                    cand = (w, h, rot, a, bb)
        w, h, rot, a, bb = cand
        s = {"x": 0.0, "y": 0.0, "h": bb + kerf, "items": []}
        info[id(b)]["shelves"].append(s)
        info[id(b)]["ycur"] = bb + kerf
        _place_shelf(b, s, p, w, h, rot, a, kerf, margin, transposed)

    for b in bins:
        A = (b.width if transposed else b.length) - 2 * margin
        B = (b.length if transposed else b.width) - 2 * margin
        sh = info[id(b)]
        free = []
        for s in sh["shelves"]:
            if A + kerf - s["x"] > 1e-6:
                free.append((s["x"], s["y"], A + kerf - s["x"], s["h"]))
        if B + kerf - sh["ycur"] > 1e-6:
            free.append((0.0, sh["ycur"], A + kerf, B + kerf - sh["ycur"]))
        b.free = [Rect(y, x, h, w) if transposed else Rect(x, y, w, h) for x, y, w, h in free]
        b.pasos = _pasos(b, sh["shelves"], transposed, margin)
    return bins, unplaced, {s["stock"].id: s["left"] for s in slots}


def _place_shelf(b, s, p, w, h, rot, a, kerf, margin, transposed):
    ax, ay = s["x"], s["y"]
    if transposed:
        b.placements.append(Placement(p.id, p.name, margin + ay, margin + ax, w, h, rot))
    else:
        b.placements.append(Placement(p.id, p.name, margin + ax, margin + ay, w, h, rot))
    b.used_area += p.length * p.width
    s["x"] += a + kerf
    s["items"].append((p.name, ax + a))


def _pasos(b, shelves, transposed, margin):
    pasos = []
    n = 1
    if margin > 0:
        pasos.append(f"Paso {n}: sanea la plancha recortando {margin:g} mm en cada borde (o descuenta ese margen al medir).")
        n += 1
    direc = "a lo ancho (paralelo al lado corto)" if transposed else "a lo largo (paralelo al lado largo)"
    ref = "borde izquierdo" if transposed else "borde superior"
    ref2 = "borde superior" if transposed else "borde izquierdo"
    for i, s in enumerate(shelves, 1):
        pasos.append(f"Paso {n}: corta {direc} a {margin + s['y'] + s['h']:.0f} mm del {ref} → tira {i}.")
        n += 1
    for i, s in enumerate(shelves, 1):
        cortes = ", ".join(f"{nm}: a {margin + pos:.0f} mm" for nm, pos in s["items"])
        pasos.append(f"Paso {n}: en la tira {i}, cortes cruzados medidos desde el {ref2}: {cortes}.")
        n += 1
    pasos.append("Corta siempre por el lado del sobrante y mide de nuevo si tu sierra no es exacta.")
    return pasos


ORDERS = [
    lambda p: -max(p.length, p.width),
    lambda p: -p.length * p.width,
    lambda p: -(p.length + p.width),
    lambda p: -min(p.length, p.width),
]


def _slots(stocks, remaining, margin):
    return [{"stock": s, "uL": s.length - 2 * margin, "uW": s.width - 2 * margin, "left": remaining[s.id]}
            for s in sorted(stocks, key=lambda s: s.length * s.width)]


def _run(variant, panels, slots, kerf, margin):
    kind, arg = variant
    if kind == "s":
        return _pack_shelves(panels, slots, kerf, margin, arg)
    return _pack(panels, slots, kerf, margin, arg)


def _consol(bins, kerf, margin, min_mm):
    tot = sum(b.area for b in bins) or 1.0
    return sum((r.w * r.h) ** 2 for b in bins for r in usable_leftovers(b, kerf, margin, min_mm)) / tot ** 2


def generate_cutlist(panels, stocks, kerf, margin, style="guillotine", min_retazo=150.0):
    remaining = {s.id: (float("inf") if s.quantity is None else s.quantity) for s in stocks}
    groups, unplaced = [], []
    keyed: dict = {}
    for p in panels:
        if p.exclude_from_cutlist:
            continue
        m = [s for s in stocks if s.material_id == p.material_id and abs(s.thickness - p.thickness) < TOL]
        key = (p.material_id + "#" + ",".join(sorted(s.id for s in m))) if m else f"{p.material_id}@{p.thickness}"
        keyed.setdefault(key, [m, []])[1].append(p)

    variants = ([("s", False), ("s", True), ("g", _carve_guillotine("shorter")),
                 ("g", _carve_guillotine("longer"))] if style == "guillotine" else [("m", _carve_maxrects)])
    for key, (matching, group) in keyed.items():
        if not matching:
            unplaced += [Unplaced(p.id, p.name, "no-stock") for p in group]
            continue
        offs = [s for s in matching if s.is_offcut]
        mains = [s for s in matching if not s.is_offcut]
        best, best_score = None, None
        for variant in variants:
            for order in ORDERS:
                ordered = sorted(group, key=order)
                if offs:
                    b1, un1, l1 = _run(variant, ordered, _slots(offs, remaining, margin), kerf, margin)
                    pend_ids = {u.panel_id for u in un1}
                    pend = [p for p in ordered if p.id in pend_ids]
                else:
                    b1, l1, pend = [], {}, ordered
                if pend and mains:
                    b2, un2, l2 = _run(variant, pend, _slots(mains, remaining, margin), kerf, margin)
                elif pend:
                    b2, l2 = [], {}
                    un2 = [Unplaced(p.id, p.name, "no-space") for p in pend]
                else:
                    b2, un2, l2 = [], [], {}
                score = (len(un2), sum(b.area for b in b2), len(b2),
                         -round(_consol(b1 + b2, kerf, margin, min_retazo), 2))
                if best_score is None or score < best_score:
                    best, best_score = (b1 + b2, un2, {**l1, **l2}), score
        bins, un, left = best
        remaining.update(left)
        unplaced += un
        if bins:
            groups.append({"material_id": group[0].material_id, "thickness": group[0].thickness, "bins": bins})
    return groups, unplaced
