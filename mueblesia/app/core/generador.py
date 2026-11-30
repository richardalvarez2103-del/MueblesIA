"""Generadores parametricos de muebles tipo gabinete.

1) generar(): cuerpo simple con modulos, repisas, puertas y cajones (el asistente rapido).
2) generar_distribucion(): DISTRIBUCION POR COLUMNAS. Cada columna es una pila de celdas
   (cajon / puerta / repisa abierta) de abajo hacia arriba, con alturas propias. Sirve para
   velador ancho con cajones en fila, muebles de TV con huecos, etc.
Los cajones y puertas salen como GRUPOS (una sola unidad movible).

Ejes: X ancho, Y alto, Z profundidad (frente en Z maximo). Todo en mm.
"""
import re
import unicodedata
from typing import Literal, Optional
from pydantic import BaseModel, Field
from app.models import Panel
from app.core.geometry import AX, FACE_AXES


class ParamsMueble(BaseModel):
    nombre: str = "Mueble"
    ancho: float = Field(gt=0)
    alto: float = Field(gt=0)
    profundidad: float = Field(gt=0)
    material: str = "Melamina blanca"
    espesor: float = 18
    material_fondo: str = "Fondo HDF"
    espesor_fondo: float = 3
    con_fondo: bool = True
    modulos: int = Field(default=1, ge=1, le=10)
    repisas: int = Field(default=0, ge=0, le=20)
    repisas_regulables: bool = True
    puertas: int = Field(default=0, ge=0, le=10)
    cajones: int = Field(default=0, ge=0, le=10)
    altura_cajon: float = 180
    largo_corredera: float = 400
    holgura_corredera: float = 26
    zocalo: float = 0
    retiro_zocalo: float = 30
    luz: float = 2
    respetar_veta: bool = False
    tapacanto_mm: float = 0.4
    tapar_cantos: bool = True


class ParamsDistribucion(ParamsMueble):
    columnas: list[str] = []      # una linea por columna; ver parsear_columnas()


class _Builder:
    def __init__(self, p: ParamsMueble):
        self.p = p
        self.panels: list[Panel] = []
        self.cnt: dict = {}

    def add(self, name, normal, x0, x1, y0, y1, z0, z1, role, mat, edges=(False,) * 4, grupo="", unico=False):
        self.cnt[name] = self.cnt.get(name, 0) + 1
        nm = name if unico else f"{name} {self.cnt[name]}"
        ext = [x1 - x0, y1 - y0, z1 - z0]
        la, wa = FACE_AXES[normal]
        length, width, thick = ext[la], ext[wa], ext[AX[normal]]
        if min(length, width, thick) <= 0.05:
            raise ValueError(f"La pieza '{nm}' queda con una medida invalida ({length:.0f} x {width:.0f} x {thick:.0f}).")
        grain = ("length" if length >= width else "width") if self.p.respetar_veta else "none"
        self.panels.append(Panel(
            id=f"p{len(self.panels) + 1}", name=nm, normal=normal, length=round(length, 1),
            width=round(width, 1), thickness=round(thick, 1),
            position=(round((x0 + x1) / 2, 1), round((y0 + y1) / 2, 1), round((z0 + z1) / 2, 1)),
            material_id=mat, grain=grain, edges=edges if self.p.tapar_cantos else (False,) * 4,
            edge_band_mm=self.p.tapacanto_mm, role=role, grupo=grupo))

    def cajon(self, k, fx0, fx1, fy0, fy1, bx0, bx1, by0, bh, D, t, tf):
        """Frente + caja de un cajon, agrupados como 'Cajon k'."""
        p, L, g = self.p, self.p.largo_corredera, f"Cajón {k}"
        M, MF = p.material, p.material_fondo
        self.add("Frente de cajon", "z", fx0, fx1, fy0, fy1, D, D + t, "drawer_front", M, (True,) * 4, g)
        self.add("Lado de cajon", "x", bx0, bx0 + t, by0, by0 + bh, D - L, D, "drawer_box", M, grupo=g)
        self.add("Lado de cajon", "x", bx1 - t, bx1, by0, by0 + bh, D - L, D, "drawer_box", M, grupo=g)
        self.add("Trasera de cajon", "z", bx0 + t, bx1 - t, by0, by0 + bh, D - L, D - L + t, "drawer_box", M, grupo=g)
        self.add("Fondo de cajon", "y", bx0 + t, bx1 - t, by0, by0 + p.espesor_fondo, D - L + t, D, "back", MF, grupo=g)


def generar(p: ParamsMueble) -> list[Panel]:
    W, H, D, t = p.ancho, p.alto, p.profundidad, p.espesor
    tf = p.espesor_fondo if p.con_fondo else 0
    zs, nm = p.zocalo, p.modulos
    nd = nm - 1
    Wi = W - 2 * t
    mw = (Wi - nd * t) / nm
    if mw < 100:
        raise ValueError("Los modulos quedan demasiado angostos (menos de 100 mm). Reduce los modulos o aumenta el ancho.")
    if H - zs - 2 * t < 100:
        raise ValueError("El alto es muy pequeno para este espesor y zocalo.")
    if D - tf < 100:
        raise ValueError("La profundidad es muy pequena.")
    if p.cajones and p.largo_corredera > D - tf - 10:
        raise ValueError(f"La corredera de {p.largo_corredera:.0f} mm no cabe en una profundidad de {D:.0f} mm. "
                         "Elige una mas corta o aumenta la profundidad.")
    B = _Builder(p)
    front = (True, False, False, False)
    allc = (True, True, True, True)
    M, MF = p.material, p.material_fondo
    B.add("Lateral izquierdo", "x", 0, t, 0, H, 0, D, "structure", M, front, unico=True)
    B.add("Lateral derecho", "x", W - t, W, 0, H, 0, D, "structure", M, front, unico=True)
    B.add("Tapa", "y", t, W - t, H - t, H, tf, D, "structure", M, front, unico=True)
    B.add("Base", "y", t, W - t, zs, zs + t, tf, D, "structure", M, front, unico=True)
    if zs > 0:
        B.add("Zocalo", "z", t, W - t, 0, zs, D - p.retiro_zocalo - t, D - p.retiro_zocalo, "structure", M, unico=True)
    if p.con_fondo:
        B.add("Fondo", "z", t, W - t, zs, H, 0, tf, "back", MF, unico=True)
    for i in range(1, nd + 1):
        x0 = t + i * mw + (i - 1) * t
        B.add("Division", "x", x0, x0 + t, zs + t, H - t, tf, D, "structure", M, front)

    ncaj, ah = p.cajones, p.altura_cajon
    if ncaj and ncaj * ah > H - zs - 2 * t - 100:
        raise ValueError("Los cajones ocupan casi todo el alto. Reduce la cantidad o la altura de cajon.")
    rol_rep = "shelf_adjustable" if p.repisas_regulables else "shelf"
    for m in range(nm):
        mx0 = t + m * (mw + t)
        ybase = zs + t + (ncaj * ah if m == 0 else 0)
        R = p.repisas
        if R:
            Hc = H - t - ybase
            gap = (Hc - R * t) / (R + 1)
            if gap < 40:
                raise ValueError("Hay demasiadas repisas para el alto disponible.")
            for k in range(1, R + 1):
                y0 = ybase + k * gap + (k - 1) * t
                B.add("Repisa", "y", mx0, mx0 + mw, y0, y0 + t, tf, D, rol_rep, M, front)

    xb = t + mw + t / 2 if nm > 1 else W
    for k in range(ncaj):
        y0 = zs + k * ah + p.luz / 2
        y1 = zs + (k + 1) * ah - p.luz / 2
        bh = ah - 40
        yb = zs + t + k * ah + 5
        bx0 = t + p.holgura_corredera / 2
        bx1 = t + mw - p.holgura_corredera / 2
        B.cajon(k + 1, p.luz / 2, xb - p.luz / 2, y0, y1, bx0, bx1, yb, bh, D, t, tf)

    if p.puertas:
        dx0 = 0 if not ncaj or nm == 1 else xb
        dy0 = zs + (ncaj * ah if ncaj and nm == 1 else 0)
        n = p.puertas
        dw = (W - dx0 - (n - 1) * p.luz) / n
        for i in range(n):
            x0 = dx0 + i * (dw + p.luz)
            B.add("Puerta", "z", x0 + (p.luz / 2 if i == 0 else 0), x0 + dw - (p.luz / 2 if i == n - 1 else 0),
                  dy0 + p.luz / 2, H - p.luz / 2, D, D + t, "door", M, allc, grupo=f"Puerta {i + 1}")
    return B.panels


class CeldaSpec(BaseModel):
    tipo: Literal["cajon", "puerta", "repisa"]
    alto: Optional[float] = None


class ColumnaSpec(BaseModel):
    ancho: Optional[float] = None
    alto: Optional[float] = None
    celdas: list[CeldaSpec] = []


_TIPOS = {"cajon": "cajon", "cajones": "cajon", "gaveta": "cajon", "gavetas": "cajon",
          "puerta": "puerta", "puertas": "puerta",
          "repisa": "repisa", "repisas": "repisa", "estante": "repisa", "estantes": "repisa",
          "hueco": "repisa", "huecos": "repisa", "abierto": "repisa", "abiertos": "repisa",
          "espacio": "repisa", "vacio": "repisa", "vacios": "repisa"}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def parsear_columnas(lineas: list[str]) -> list[ColumnaSpec]:
    """Una linea = una columna, de ABAJO hacia ARRIBA.

    Formato:  [ancho N] [alto N] [xN] : celda, celda, ...
      celda = cajon|puerta|repisa [altura]   (tambien '2 cajones 150')
    Ejemplos:  'x2: puerta 418, cajon 178'   |   'ancho 300 alto 600: cajon 150, repisa, repisa'
    La altura de cajon/puerta es la del FRENTE. Las celdas sin altura se reparten el resto.
    """
    cols: list[ColumnaSpec] = []
    for raw in lineas:
        linea = _norm(raw).strip()
        if not linea or linea.startswith("#"):
            continue
        cab, sep, cuerpo = linea.partition(":")
        if not sep:
            cab, cuerpo = "", linea
        ancho = alto = None
        rep = 1
        for m in re.finditer(r"(ancho|alto|x)\s*(\d+(?:[.,]\d+)?)", cab):
            v = _num(m.group(2))
            if m.group(1) == "ancho":
                ancho = v
            elif m.group(1) == "alto":
                alto = v
            else:
                rep = max(1, int(v))
        celdas: list[CeldaSpec] = []
        for tok in re.split(r"[,;+]", cuerpo):
            tok = tok.strip()
            if not tok:
                continue
            m = re.match(r"^(?:(\d+)\s*)?([a-z]+)\s*(?:de\s*)?(\d+(?:[.,]\d+)?)?\s*(?:mm)?$", tok)
            if not m or m.group(2) not in _TIPOS:
                raise ValueError(f"No entiendo '{tok}'. Usa cajon, puerta o repisa seguido de la altura en mm "
                                 "(ej: 'puerta 418, cajon 178').")
            n = int(m.group(1)) if m.group(1) else 1
            alt = _num(m.group(3)) if m.group(3) else None
            celdas += [CeldaSpec(tipo=_TIPOS[m.group(2)], alto=alt) for _ in range(n)]
        if not celdas:
            raise ValueError(f"La columna '{raw.strip()}' no tiene celdas.")
        cols += [ColumnaSpec(ancho=ancho, alto=alto, celdas=list(celdas)) for _ in range(rep)]
    return cols


def generar_distribucion(p: ParamsDistribucion) -> list[Panel]:
    cols = parsear_columnas(p.columnas)
    if not cols:
        raise ValueError("Escribe al menos una columna. Ejemplo: 'x2: puerta 418, cajon 178'.")
    W, H, D, t, luz = p.ancho, p.alto, p.profundidad, p.espesor, p.luz
    tf = p.espesor_fondo if p.con_fondo else 0
    zs, n = p.zocalo, len(cols)
    if D - tf < 100:
        raise ValueError("La profundidad es muy pequena.")
    if any(c.tipo == "cajon" for col in cols for c in col.celdas) and p.largo_corredera > D - tf - 10:
        raise ValueError(f"La corredera de {p.largo_corredera:.0f} mm no cabe en una profundidad de {D:.0f} mm. "
                         "Elige una mas corta o aumenta la profundidad.")

    k = n - 1
    fijo = sum(c.ancho for c in cols if c.ancho)
    libres = [c for c in cols if not c.ancho]
    rem = (W - 2 * t) - k * t - fijo
    if libres:
        wl = rem / len(libres)
        if wl < 100:
            raise ValueError(f"Las columnas quedan muy angostas ({wl:.0f} mm). Reduce columnas o ajusta anchos.")
    elif abs(rem) > 2:
        raise ValueError(f"Los anchos de columna no calzan con el ancho total: sobran/faltan {rem:.0f} mm. "
                         "Deja una columna sin ancho para que complete.")
    else:
        wl = 0
    widths = [c.ancho or wl for c in cols]
    xs, x = [], t
    for w_ in widths:
        xs.append((x, x + w_))
        x += w_ + t

    tops = [c.alto if c.alto else H for c in cols]
    for i, tp in enumerate(tops):
        if tp > H + 0.5 or tp - zs < 2 * t + 60:
            raise ValueError(f"La columna {i + 1} tiene una altura invalida ({tp:.0f} mm; el mueble mide {H:.0f}).")

    limites = []
    for i, col in enumerate(cols):
        avail = tops[i] - zs
        celdas = col.celdas
        slots = [(c.alto + luz) if c.alto else None for c in celdas]
        dado = sum(s for s in slots if s)
        libres_n = sum(1 for s in slots if s is None)
        resto = avail - dado
        if libres_n:
            each = resto / libres_n
            if each < 40 + luz:
                raise ValueError(f"Columna {i + 1}: no queda espacio para las celdas sin altura "
                                 f"(las alturas dadas suman {dado:.0f} de {avail:.0f} mm).")
            slots = [s if s else each for s in slots]
        else:
            if abs(resto) > 6:
                raise ValueError(f"Columna {i + 1}: las alturas suman {dado - luz * len(celdas):.0f} mm + holguras "
                                 f"pero la columna mide {avail:.0f} mm. Ajusta las alturas o deja una celda sin altura.")
            slots[-1] += resto
        Bs = [zs]
        for s in slots:
            Bs.append(Bs[-1] + s)
        Bs[-1] = tops[i]
        limites.append(Bs)

    B = _Builder(p)
    front = (True, False, False, False)
    M, MF = p.material, p.material_fondo
    B.add("Lateral izquierdo", "x", 0, t, 0, tops[0], 0, D, "structure", M, front, unico=True)
    B.add("Lateral derecho", "x", W - t, W, 0, tops[-1], 0, D, "structure", M, front, unico=True)
    B.add("Base", "y", t, W - t, zs, zs + t, tf, D, "structure", M, front, unico=True)
    if zs > 0:
        B.add("Zocalo", "z", t, W - t, 0, zs, D - p.retiro_zocalo - t, D - p.retiro_zocalo, "structure", M, unico=True)
    for i in range(n - 1):
        ytop = max(tops[i], tops[i + 1]) - t
        B.add("Division", "x", xs[i][1], xs[i][1] + t, zs + t, ytop, tf, D, "structure", M, front)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(tops[j + 1] - tops[i]) < 0.5:
            j += 1
        top = tops[i]
        gx0 = xs[i][0] - (t if i > 0 and tops[i - 1] < top else 0)
        gx1 = xs[j][1] + (t if j < n - 1 and tops[j + 1] < top else 0)
        B.add("Tapa" if abs(top - H) < 0.5 else "Tabla superior", "y", gx0, gx1, top - t, top, tf, D, "structure", M, front)
        if p.con_fondo:
            bx1 = xs[j][1] + (t if j < n - 1 else 0)
            B.add("Fondo", "z", xs[i][0], bx1, zs, top, 0, tf, "back", MF)
        i = j + 1
    kc = kp = 0
    for i, col in enumerate(cols):
        Bs = limites[i]
        m = len(col.celdas)
        for j in range(1, m):
            B.add("Tabla separadora", "y", xs[i][0], xs[i][1], Bs[j] - t / 2, Bs[j] + t / 2, tf, D, "structure", M, front)
        fx0 = (luz / 2) if i == 0 else xs[i][0] - t / 2 + luz / 2
        fx1 = (W - luz / 2) if i == n - 1 else xs[i][1] + t / 2 - luz / 2
        for j, c in enumerate(col.celdas):
            lo = zs + t if j == 0 else Bs[j] + t / 2
            hi = tops[i] - t if j == m - 1 else Bs[j + 1] - t / 2
            if hi - lo < 40:
                raise ValueError(f"Columna {i + 1}, celda {j + 1}: queda muy baja ({hi - lo:.0f} mm libres).")
            fy0, fy1 = Bs[j] + luz / 2, Bs[j + 1] - luz / 2
            if c.tipo == "puerta":
                kp += 1
                B.add("Puerta", "z", fx0, fx1, fy0, fy1, D, D + t, "door", M, (True,) * 4, grupo=f"Puerta {kp}")
            elif c.tipo == "cajon":
                bh = (hi - lo) - 35
                if bh < 40:
                    raise ValueError(f"Columna {i + 1}, celda {j + 1}: el cajon queda muy bajo "
                                     f"({hi - lo:.0f} mm libres). Aumenta la altura de la celda.")
                kc += 1
                B.cajon(kc, fx0, fx1, fy0, fy1, xs[i][0] + p.holgura_corredera / 2,
                        xs[i][1] - p.holgura_corredera / 2, lo + 5, bh, D, t, tf)
    return B.panels
