"""Logica de la aplicacion (separada de FastAPI para poder probarla sola)."""
from app import db
from app.models import Project, Stock, Mueble
from app.core.bom import calculate
from app.core.expand import expandir
from app.core.hardware import calculate_hardware, comparar_armado, METODOS, CATEGORIAS
from app.core.revision import revisar
from app.core.generador import ParamsMueble, ParamsDistribucion, generar, generar_distribucion
from app.core.colisiones import detectar_proyecto
from app.core.geometry import aabb
from app.core.nesting import TOL
from app.core.puertas import asignar_lados, guia_puertas, crear_puerta_en_vano


class NoEncontrado(Exception):
    pass


def obtener(pid: int) -> Project:
    p = db.load(pid)
    if not p:
        raise NoEncontrado("Proyecto no encontrado")
    return p


def calcular_todo(pid: int) -> dict:
    p = obtener(pid)
    stocks = {s.id: s for s in p.stocks}
    bom = calculate(p)
    hw = calculate_hardware(p, db.hw_list())
    rev = revisar(p, bom, {})
    planchas, costo = [], 0.0
    for sid, n in bom["sheets_by_stock"].items():
        s = stocks[sid]
        sub = (s.price or 0) * n if not s.is_offcut else 0
        costo += sub
        planchas.append({"stock_id": sid, "material": s.material_id, "espesor": s.thickness,
                         "largo": s.length, "ancho": s.width, "retazo": s.is_offcut,
                         "cantidad": n, "precio": s.price, "subtotal": sub})
    costo_hw = sum((l.get("price") or 0) * l["qty"] for l in hw["lines"])
    muebles = [{"nombre": m.name, "copias": m.qty, "piezas_por_copia": len([x for x in m.panels if not x.exclude_from_cutlist])}
               for m in p.muebles]
    a = p.settings.armado
    armado = {c: METODOS[a.por_categoria.get(c, a.defecto)]["label"] for c in CATEGORIAS}
    return {"bom": bom, "herrajes": hw, "revision": rev, "planchas": planchas, "muebles": muebles, "armado": armado,
            "guia_puertas": guia_puertas(p),
            "costo_planchas": costo, "costo_herrajes": costo_hw, "costo_total": costo + costo_hw}


def armado(pid: int) -> dict:
    return comparar_armado(obtener(pid), db.hw_list())


def _poner_paneles(pid: int, paneles, params, mueble_id):
    p = obtener(pid)
    if not p.muebles:
        p.muebles.append(Mueble(id="m1", name=params.nombre or "Mueble 1"))
    m = next((x for x in p.muebles if x.id == mueble_id), p.muebles[0])
    asignar_lados(paneles)
    m.panels = paneles
    if params.nombre:
        m.name = params.nombre
    p.settings.hardware.slide_length_mm = params.largo_corredera
    db.save(p, pid)
    return p


def generar_en_proyecto(pid: int, params: ParamsMueble, mueble_id: str | None = None) -> Project:
    return _poner_paneles(pid, generar(params), params, mueble_id)


def generar_distribucion_en_proyecto(pid: int, params: ParamsDistribucion, mueble_id: str | None = None) -> Project:
    return _poner_paneles(pid, generar_distribucion(params), params, mueble_id)


def puerta_en_vano(pid: int, mueble_id: str | None, req: dict) -> Project:
    p = obtener(pid)
    m = next((x for x in p.muebles if x.id == mueble_id), p.muebles[0] if p.muebles else None)
    if m is None:
        raise ValueError("El proyecto no tiene muebles.")
    m.panels.append(crear_puerta_en_vano(m, **req))
    db.save(p, pid)
    return p


def sugerir_planchas(pid: int) -> Project:
    """Agrega al proyecto las planchas/retazos del inventario que coinciden con los materiales usados."""
    p = obtener(pid)
    ya = {s.inv_id for s in p.stocks if s.inv_id is not None}
    grupos = {(q.material_id, q.thickness) for m in p.muebles for q in m.panels if not q.exclude_from_cutlist}
    for r in db.st_list():
        if r["id"] in ya or (r["quantity"] is not None and r["quantity"] <= 0):
            continue
        if any(r["material"] == m and abs(r["thickness"] - t) < TOL for m, t in grupos):
            p.stocks.append(Stock(id=f"I{r['id']}", inv_id=r["id"], material_id=r["material"],
                                  thickness=r["thickness"], length=max(r["length"], r["width"]),
                                  width=min(r["length"], r["width"]), quantity=r["quantity"],
                                  is_offcut=r["is_offcut"], price=r["price"]))
    db.save(p, pid)
    return p


def duplicar(pid: int) -> int:
    p = obtener(pid)
    p.name = p.name + " (copia)"
    return db.save(p)


def colisiones(pid: int) -> dict:
    return detectar_proyecto(obtener(pid))


def fabricar(pid: int) -> dict:
    """Descuenta del inventario lo usado (planchas con origen en inventario) y guarda los retazos sobrantes."""
    p = obtener(pid)
    res = calcular_todo(pid)
    usadas = res["bom"]["sheets_by_stock"]
    filas = {r["id"]: r for r in db.st_list()}
    stocks = {s.id: s for s in p.stocks}
    for sid, n in usadas.items():
        inv = stocks[sid].inv_id
        r = filas.get(inv) if inv is not None else None
        if r and r["quantity"] is not None:
            nq = max(0, r["quantity"] - n)
            if nq == 0 and r["is_offcut"]:
                db.st_delete(r["id"])
            else:
                db.st_update(r["id"], {**r, "quantity": nq})
    nuevos = 0
    for sh in res["bom"]["sheets"]:
        for rz in sh["retazos"]:
            db.st_add({"material": sh["material_id"], "thickness": sh["thickness"],
                       "length": max(rz["w"], rz["h"]), "width": min(rz["w"], rz["h"]),
                       "quantity": 1, "is_offcut": 1, "price": None})
            nuevos += 1
    return {"planchas_descontadas": sum(usadas.values()), "retazos_guardados": nuevos}


def resumen_para_ia(pid: int) -> str:
    p = obtener(pid)
    r = calcular_todo(pid)
    b = r["bom"]
    lineas = [f"Proyecto: {p.name}", f"Piezas totales a cortar: {b['piece_count']}"]
    for m in r["muebles"]:
        lineas.append(f"Mueble: {m['nombre']} x{m['copias']} ({m['piezas_por_copia']} piezas por copia)")
    for a in b["net_area_m2"]:
        lineas.append(f"Superficie neta {a['material_id']} {a['thickness']:g} mm: {a['m2']} m2")
    for pl in r["planchas"]:
        tipo = "retazo" if pl["retazo"] else "plancha"
        lineas.append(f"Se usan: {pl['cantidad']} x {tipo} {pl['material']} {pl['espesor']:g} mm ({pl['largo']:g}x{pl['ancho']:g})")
    lineas.append(f"Aprovechamiento de planchas nuevas: {b['overall_utilization_pct']} %")
    lineas.append(f"Tapacanto (m por espesor mm): {b['edge_banding_m']}")
    for c, met in r["armado"].items():
        lineas.append(f"Metodo de union elegido - {CATEGORIAS[c]}: {met}")
    for l in r["herrajes"]["lines"]:
        lineas.append(f"Herraje: {l['qty']} x {l['name']}")
    for g in r["guia_puertas"]:
        lineas.append(f"Puerta {g['puerta']} ({g['mueble']}): {g['ancho']} x {g['alto']} mm, bisagras a la {g['lado']}, {g['n']} bisagras")
    lineas.append(f"Cola: {r['herrajes']['glue_ml']} ml")
    for x in r["revision"]:
        lineas.append(f"Aviso del programa: {x['texto']}")
    for x in r["herrajes"]["warnings"]:
        lineas.append(f"Falta: {x}")
    for m in p.muebles:
        if not m.panels:
            continue
        lo = [min(aabb(q)[0][i] for q in m.panels) for i in range(3)]
        hi = [max(aabb(q)[1][i] for q in m.panels) for i in range(3)]
        lineas.append(f"== {m.name} (x{m.qty}) dimensiones totales (X ancho, Y alto, Z prof., mm): "
                      f"{hi[0]-lo[0]:.0f} x {hi[1]-lo[1]:.0f} x {hi[2]-lo[2]:.0f}")
        lineas.append("Piezas (nombre | tipo | grupo | espesor en eje | largo x ancho x espesor mm | centro X,Y,Z mm):")
        for q in m.panels:
            lineas.append(f"- {q.name} | {q.role} | {q.grupo or '-'} | {q.normal} | {q.length:g} x {q.width:g} x {q.thickness:g} | "
                          f"{q.position[0]:g}, {q.position[1]:g}, {q.position[2]:g}"
                          + (f" | nota: {q.note}" if q.note else ""))
    col = detectar_proyecto(p)
    lineas.append(f"Choques entre piezas: {len(col['choques'])}; piezas flotantes: {len(col['flotantes'])}")
    return "\n".join(lineas)
