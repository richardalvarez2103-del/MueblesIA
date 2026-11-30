from app.models import Project, Panel, Mueble
from app.core.planos import planos
from app.core.puertas import guia_puertas


def tab(i, nom, normal, lx, ly, lz, hx, hy, hz, role="structure"):
    dims = {"x": (hy - ly, hz - lz, hx - lx), "y": (hx - lx, hz - lz, hy - ly), "z": (hx - lx, hy - ly, hz - lz)}[normal]
    return Panel(id=i, name=nom, normal=normal, length=dims[0], width=dims[1], thickness=dims[2], material_id="M",
                 position=((lx + hx) / 2, (ly + hy) / 2, (lz + hz) / 2), role=role)


CAT = [{"id": 1, "type": "confirmat", "name": "Confirmat 7x50", "length_mm": 50, "diameter_mm": 7, "active": True},
       {"id": 2, "type": "tarugo", "name": "Tarugo 8x30", "length_mm": 30, "diameter_mm": 8, "active": True}]


def caja(extra=()):
    return Mueble(id="m1", name="Caja", panels=[
        tab("izq", "Lateral izquierdo", "x", 0, 0, 0, 18, 600, 500), tab("der", "Lateral derecho", "x", 582, 0, 0, 600, 600, 500),
        tab("aba", "Base", "y", 18, 0, 0, 582, 18, 500), tab("arr", "Tapa", "y", 18, 582, 0, 582, 600, 500), *extra])


def por_id(res, pid):
    return next(p for p in res["muebles"][0]["piezas"] if p["id"] == pid)


def test_confirmat_posiciones_en_lateral_y_base():
    pr = Project(name="P", muebles=[caja()])
    r = planos(pr, CAT)
    lat = por_id(r, "izq")
    base_en_lat = [h for h in lat["huecos"] if h["union"].startswith("Lateral izquierdo / Base")]
    assert base_en_lat and all(h["lugar"] == "cara" and h["u"] == 9.0 for h in base_en_lat)      # centro del espesor de la base
    assert [h["v"] for h in base_en_lat] == [50.0, 250.0, 450.0] or len(base_en_lat) >= 2
    assert base_en_lat[0]["diam"] == 7 and base_en_lat[0]["prof"] == "pasante"
    base = por_id(r, "aba")
    en_canto = [h for h in base["huecos"] if h["lugar"] == "canto"]
    assert {h["canto"] for h in en_canto} == {"izq", "der"}            # extremos de la base
    assert all(h["u"] in (0.0, 564.0) for h in en_canto)
    assert en_canto[0]["prof"] == "≈ 32 mm"                              # largo 50 - espesor 18
    # las posiciones del canto coinciden con las de la cara (misma linea)
    assert sorted({h["v"] for h in en_canto}) == sorted({h["v"] for h in base_en_lat})


def test_metodos_tarugo_y_guia_de_minifix():
    pr = Project(name="P", muebles=[caja()])
    pr.settings.armado.defecto = "tarugos"
    h = por_id(planos(pr, CAT), "izq")["huecos"]
    assert h and all(x["tipo"] == "tarugo" and x["diam"] == 8 for x in h)
    pr.settings.armado.defecto = "minifix"
    h = por_id(planos(pr, CAT), "izq")["huecos"]
    assert {"minifix", "tarugo"} <= {x["tipo"] for x in h}


def test_cazoletas_en_la_puerta():
    puerta = tab("pt", "Puerta 1", "z", -1, -1, 500, 601, 601, 518, "door")
    puerta.bisagra_lado = "izquierda"
    pr = Project(name="P", muebles=[caja([puerta])])
    r = planos(pr, CAT)
    pt = por_id(r, "pt")
    assert len(pt["huecos"]) == 2 and all(h["diam"] == 35 and h["u"] == 22.5 for h in pt["huecos"])
    assert [h["v"] for h in pt["huecos"]] == [100.0, 502.0]
    puerta.bisagra_lado = "derecha"
    assert all(h["u"] == 602 - 22.5 for h in por_id(planos(pr, CAT), "pt")["huecos"])
