import pytest
from app import db, servicio
from app.models import Project, Panel, Stock, Mueble
from app.core.generador import ParamsMueble, ParamsDistribucion, generar
from app.core.colisiones import detectar_proyecto
from app.core.nesting import generate_cutlist
from app.core.hardware import calculate_hardware, METODOS


def _closet(**kw):
    base = dict(ancho=1800, alto=2400, profundidad=600, modulos=3, repisas=4, puertas=4, cajones=3, zocalo=80)
    base.update(kw)
    return ParamsMueble(**base)


def _proyecto(params, extra=None):
    pid = db.save(Project(name="T"))
    servicio.generar_en_proyecto(pid, params)
    if extra:
        p = servicio.obtener(pid)
        extra(p)
        db.save(p, pid)
    servicio.sugerir_planchas(pid)
    return pid


def test_el_programa_arranca_y_responde_por_http():
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    assert c.get("/api/projects").status_code == 200
    assert c.get("/").status_code == 200
    pid = c.post("/api/projects", json={"name": "X"}).json()["id"]
    r = c.post(f"/api/projects/{pid}/distribucion", json={"ancho": 600, "alto": 600, "profundidad": 500,
                                                           "columnas": ["x2: puerta 418, cajon 178"]})
    assert r.status_code == 200 and len(r.json()["muebles"][0]["panels"]) == 20
    assert c.post(f"/api/projects/{pid}/sugerir_planchas").status_code == 200
    calc = c.post(f"/api/projects/{pid}/calcular").json()
    assert calc["bom"]["unplaced"] == []
    assert c.post(f"/api/projects/{pid}/armado").status_code == 200
    assert c.post(f"/api/projects/{pid}/colisiones").json() == {"choques": [], "flotantes": []}
    bad = c.post(f"/api/projects/{pid}/distribucion", json={"ancho": 600, "alto": 600, "profundidad": 500, "columnas": ["silla 3"]})
    assert bad.status_code == 400 and "No entiendo" in bad.json()["detail"]


def test_migracion_proyecto_antiguo():
    viejo = {"name": "Viejo", "panels": [{"id": "a", "name": "p", "length": 500, "width": 300, "thickness": 18,
                                          "material_id": "m"}], "settings": {"hardware": {"strategy": "minifix"}}}
    p = Project.model_validate(viejo)
    assert len(p.muebles) == 1 and p.muebles[0].panels[0].grupo == "" and p.settings.armado.defecto == "minifix"


def test_sin_asignar_planchas_avisa():
    pid = db.save(Project(name="X"))
    servicio.generar_en_proyecto(pid, _closet())
    r = servicio.calcular_todo(pid)
    assert any("No asignaste ninguna plancha" in x["texto"] for x in r["revision"])


def test_dos_muebles_iguales_mas_repisa():
    def extra(p):
        p.muebles[0].qty = 2
        p.muebles.append(Mueble(id="m2", name="Repisa pequeña", panels=generar(
            ParamsMueble(ancho=600, alto=300, profundidad=200, repisas=1, nombre="Repisa pequeña"))))
    pid = _proyecto(ParamsMueble(ancho=450, alto=600, profundidad=450, cajones=2, nombre="Velador"), extra)
    p = servicio.obtener(pid)
    r = servicio.calcular_todo(pid)
    assert r["bom"]["piece_count"] == 2 * len(p.muebles[0].panels) + len(p.muebles[1].panels)
    assert r["bom"]["unplaced"] == [] and not [x for x in r["revision"] if x["nivel"] == "error"]


def test_metodos_de_armado():
    pid = _proyecto(ParamsMueble(ancho=450, alto=600, profundidad=450, cajones=2))
    p = servicio.obtener(pid)
    cat = db.hw_list()
    for m in METODOS:
        p.settings.armado.defecto = m
        r = calculate_hardware(p, cat)
        assert any(l["qty"] > 0 for l in r["lines"])


def _piezas(n, l=500, a=300, mat="m"):
    return [Panel(id=f"q{i}", name=f"pieza{i}", length=l, width=a, thickness=18, material_id=mat) for i in range(n)]


def test_retazo_primero():
    st = [Stock(id="nueva", material_id="m", thickness=18, length=2500, width=1830),
          Stock(id="ret", material_id="m", thickness=18, length=1500, width=1000, quantity=1, is_offcut=True)]
    g, un = generate_cutlist(_piezas(6), st, 3.2, 10, "guillotine", 150)
    assert not un and [b.stock_id for gr in g for b in gr["bins"]] == ["ret"]


def test_fabricar():
    s = db.st_list()[0]
    db.st_update(s["id"], {**s, "quantity": 5})
    pid = _proyecto(ParamsMueble(ancho=450, alto=600, profundidad=450, cajones=1))
    usadas = servicio.calcular_todo(pid)["bom"]["sheets_by_stock"]
    res = servicio.fabricar(pid)
    assert next(x for x in db.st_list() if x["id"] == s["id"])["quantity"] == 5 - usadas[f"I{s['id']}"]
    assert res["retazos_guardados"] > 0


def test_resumen_ia_y_catalogo():
    pid = _proyecto(_closet())
    assert "Metodo de union elegido" in servicio.resumen_para_ia(pid)
    assert {"tornillo_oculto", "perno_anclaje"} <= {h["type"] for h in db.hw_list()}
