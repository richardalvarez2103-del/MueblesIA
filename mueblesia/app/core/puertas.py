"""Puertas con bisagras de cazoleta: creacion a medida de un vano, direccion de apertura y guia de taladros.

Los valores de referencia (Ø35, K, 100 mm desde los extremos, placa a 37 mm del frente, 32 mm entre tornillos)
son editables en Ajustes y deben contrastarse con la ficha tecnica de TU bisagra.
"""
from app.models import Panel, Mueble, Project
from app.core.geometry import aabb

LADOS = ("izquierda", "derecha", "arriba", "abajo")
APERTURA = {
    "izquierda": "Bisagras en el lado izquierdo (mirando de frente): el borde derecho se abre hacia ti.",
    "derecha": "Bisagras en el lado derecho (mirando de frente): el borde izquierdo se abre hacia ti.",
    "arriba": "Bisagras en el borde superior: la puerta se abre hacia arriba (abatible).",
    "abajo": "Bisagras en el borde inferior: la puerta se abre hacia abajo (abatible).",
}


def _ejes_cara(p: Panel):
    """(eje horizontal, eje vertical) de la cara visible de la puerta."""
    return {"x": (2, 1), "y": (0, 2), "z": (0, 1)}[p.normal]


def _centro_x(mueble: Mueble):
    cajas = [aabb(q) for q in mueble.panels]
    return (min(lo[0] for lo, hi in cajas) + max(hi[0] for lo, hi in cajas)) / 2


def lado_sugerido(p: Panel, mueble: Mueble) -> str:
    lo, hi = aabb(p)
    return "izquierda" if (lo[0] + hi[0]) / 2 <= _centro_x(mueble) else "derecha"


def asignar_lados(panels: list[Panel]) -> None:
    """A las puertas sin lado definido les pone uno razonable (mitad izquierda -> izquierda, resto -> derecha)."""
    mu = Mueble(panels=panels)
    for p in panels:
        if p.role == "door" and not p.bisagra_lado:
            p.bisagra_lado = lado_sugerido(p, mu)


def dimensiones(p: Panel):
    lo, hi = aabb(p)
    h, v = _ejes_cara(p)
    return hi[h] - lo[h], hi[v] - lo[v], lo, hi, h, v


def n_bisagras(p: Panel, project: Project) -> int:
    if p.bisagras_n > 0:
        return p.bisagras_n
    W, H, *_ = dimensiones(p)
    L = H if (p.bisagra_lado or "izquierda") in ("izquierda", "derecha") else W
    reglas = sorted(project.settings.hardware.hinges, key=lambda x: x.max_height_mm)
    return next(x.qty for x in reglas if L <= x.max_height_mm)


def guia_puertas(project: Project) -> list[dict]:
    r = project.settings.hardware
    out = []
    for mu in project.muebles:
        for p in mu.panels:
            if p.role != "door" or p.exclude_from_cutlist:
                continue
            W, H, lo, hi, h, v = dimensiones(p)
            sugerido = not p.bisagra_lado
            lado = p.bisagra_lado or lado_sugerido(p, mu)
            vertical = lado in ("izquierda", "derecha")
            L = H if vertical else W
            n = n_bisagras(p, project)
            d = min(r.bisagra_dist_extremo_mm, L / 4)
            pos = [L / 2] if n == 1 else [d + i * (L - 2 * d) / (n - 1) for i in range(n)]
            eje = v if vertical else h
            puntos = [{"n": i + 1, "desde_inicio": round(x, 1), "desde_fin": round(L - x, 1),
                       "en_mueble": round(lo[eje] + x, 1)} for i, x in enumerate(pos)]
            out.append({
                "mueble": mu.name, "copias": mu.qty, "puerta": p.name, "grupo": p.grupo,
                "lado": lado, "sugerido": sugerido, "apertura": APERTURA[lado],
                "ancho": round(W, 1), "alto": round(H, 1), "n": n,
                "copa_diam": r.bisagra_copa_diam_mm, "copa_prof": r.bisagra_copa_prof_mm, "k": r.bisagra_k_mm,
                "centro_desde_canto": round(r.bisagra_k_mm + r.bisagra_copa_diam_mm / 2, 1),
                "inicio_ref": "borde inferior" if vertical else "borde izquierdo",
                "fin_ref": "borde superior" if vertical else "borde derecho",
                "eje_mueble": f"{'XYZ'[eje]} ({'altura' if eje == 1 else 'ancho' if eje == 0 else 'profundidad'} en el mueble)",
                "placa_frente": r.placa_dist_frente_mm, "placa_sep": r.placa_sep_mm,
                "puntos": puntos})
    return out


def crear_puerta_en_vano(mueble: Mueble, izq: str, der: str, abajo: str, arriba: str, *, montaje: str,
                         lado: str, luz: float, bisagras_n: int, material: str, espesor: float,
                         tapacanto_mm: float = 0.4, tapar_cantos: bool = True) -> Panel:
    """Crea una puerta que calza en el vano definido por 4 piezas (izquierda, derecha, abajo, arriba)."""
    por_id = {q.id: q for q in mueble.panels}
    lados = {"izquierda": izq, "derecha": der, "abajo": abajo, "arriba": arriba}
    for nombre, pid in lados.items():
        if pid not in por_id:
            raise ValueError(f"Elige la pieza del borde {nombre} del vano.")
    if montaje not in ("sobrepuesta_completa", "sobrepuesta_media", "embutida"):
        raise ValueError("Elige el tipo de montaje de la puerta.")
    if lado not in LADOS:
        raise ValueError("Elige el lado de las bisagras.")
    bi, bd, bb, bt = (aabb(por_id[izq]), aabb(por_id[der]), aabb(por_id[abajo]), aabb(por_id[arriba]))
    x0, x1 = bi[1][0], bd[0][0]
    y0, y1 = bb[1][1], bt[0][1]
    zf = max(b[1][2] for b in (bi, bd, bb, bt))
    if x1 - x0 < 50 or y1 - y0 < 50:
        raise ValueError(f"El vano es demasiado pequeño o está mal definido ({x1 - x0:.0f} x {y1 - y0:.0f} mm). "
                         "Revisa que izquierda/derecha/abajo/arriba estén en su lugar.")
    t = espesor
    if montaje == "embutida":
        fx0, fx1, fy0, fy1 = x0 + luz, x1 - luz, y0 + luz, y1 - luz
        z0, z1 = zf - t, zf
    else:
        f = 1.0 if montaje == "sobrepuesta_completa" else 0.5
        grosor = lambda b, e: (b[1][e] - b[0][e]) * f
        fx0, fx1 = x0 - grosor(bi, 0) + luz / 2, x1 + grosor(bd, 0) - luz / 2
        fy0, fy1 = y0 - grosor(bb, 1) + luz / 2, y1 + grosor(bt, 1) - luz / 2
        z0, z1 = zf, zf + t
    if fx1 - fx0 < 20 or fy1 - fy0 < 20:
        raise ValueError("La puerta resultante es demasiado pequeña. Revisa el vano.")
    usados = {q.id for q in mueble.panels}
    k = 1
    while f"pd{k}" in usados:
        k += 1
    n_puerta = 1 + len({q.grupo for q in mueble.panels if q.grupo.startswith("Puerta")})
    return Panel(
        id=f"pd{k}", name=f"Puerta {n_puerta}", normal="z", length=round(fx1 - fx0, 1), width=round(fy1 - fy0, 1),
        thickness=t, position=(round((fx0 + fx1) / 2, 1), round((fy0 + fy1) / 2, 1), round((z0 + z1) / 2, 1)),
        material_id=material, grain="none", edges=(True,) * 4 if tapar_cantos else (False,) * 4,
        edge_band_mm=tapacanto_mm, role="door", grupo=f"Puerta {n_puerta}", bisagra_lado=lado,
        bisagras_n=bisagras_n, montaje=montaje)
