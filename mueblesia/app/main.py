from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel
from app import db, servicio
from app.models import Project
from app.core.generador import ParamsMueble, ParamsDistribucion
from app.core import ia, planos as planos_mod

app = FastAPI(title="MueblesIA")


def _try(fn, *a):
    try:
        return fn(*a)
    except servicio.NoEncontrado as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except ia.IAError as e:
        raise HTTPException(503, str(e))


@app.get("/api/projects")
def projects():
    return db.list_projects()


@app.post("/api/projects")
def create(project: Project):
    return {"id": db.save(project)}


@app.get("/api/projects/{pid}")
def get(pid: int):
    return _try(servicio.obtener, pid)


@app.put("/api/projects/{pid}")
def update(pid: int, project: Project):
    _try(servicio.obtener, pid)
    return {"id": db.save(project, pid)}


@app.delete("/api/projects/{pid}")
def delete(pid: int):
    db.delete_project(pid)
    return {"ok": True}


@app.post("/api/projects/{pid}/duplicar")
def duplicar(pid: int):
    return {"id": _try(servicio.duplicar, pid)}


@app.post("/api/projects/{pid}/generar")
def generar(pid: int, params: ParamsMueble, mueble: Optional[str] = None):
    return _try(servicio.generar_en_proyecto, pid, params, mueble)


@app.post("/api/projects/{pid}/distribucion")
def distribucion(pid: int, params: ParamsDistribucion, mueble: Optional[str] = None):
    return _try(servicio.generar_distribucion_en_proyecto, pid, params, mueble)


class PuertaVano(BaseModel):
    izq: str
    der: str
    abajo: str
    arriba: str
    montaje: str = "sobrepuesta_completa"
    lado: str = "izquierda"
    luz: float = 2.0
    bisagras_n: int = 0
    material: str
    espesor: float = 18.0
    tapacanto_mm: float = 0.4
    tapar_cantos: bool = True


@app.post("/api/projects/{pid}/puerta_vano")
def puerta_vano(pid: int, req: PuertaVano, mueble: Optional[str] = None):
    return _try(servicio.puerta_en_vano, pid, mueble, req.model_dump())


@app.post("/api/projects/{pid}/planos")
def planos(pid: int):
    return _try(lambda p: planos_mod.planos(servicio.obtener(p), db.hw_list()), pid)


@app.post("/api/projects/{pid}/sugerir_planchas")
def sugerir(pid: int):
    return _try(servicio.sugerir_planchas, pid)


@app.post("/api/projects/{pid}/calcular")
def calcular(pid: int):
    return _try(servicio.calcular_todo, pid)


@app.post("/api/projects/{pid}/armado")
def armado(pid: int):
    return _try(servicio.armado, pid)


@app.post("/api/projects/{pid}/colisiones")
def colisiones(pid: int):
    return _try(servicio.colisiones, pid)


@app.post("/api/projects/{pid}/fabricar")
def fabricar(pid: int):
    return _try(servicio.fabricar, pid)


@app.post("/api/backup")
def make_backup():
    return {"archivo": str(db.backup())}


class Herraje(BaseModel):
    type: str
    name: str
    length_mm: Optional[float] = None
    diameter_mm: Optional[float] = None
    pack_qty: int = 1
    price: Optional[float] = None
    stock_qty: int = 0
    active: bool = True


class Plancha(BaseModel):
    material: str
    thickness: float
    length: float
    width: float
    quantity: Optional[int] = None
    is_offcut: bool = False
    price: Optional[float] = None


@app.get("/api/hardware")
def hw_list():
    return db.hw_list()


@app.post("/api/hardware")
def hw_add(i: Herraje):
    return {"id": db.hw_add({**i.model_dump(), "active": int(i.active)})}


@app.put("/api/hardware/{hid}")
def hw_update(hid: int, i: Herraje):
    db.hw_update(hid, {**i.model_dump(), "active": int(i.active)})
    return {"id": hid}


@app.delete("/api/hardware/{hid}")
def hw_delete(hid: int):
    db.hw_delete(hid)
    return {"ok": True}


@app.get("/api/planchas")
def st_list():
    return db.st_list()


@app.post("/api/planchas")
def st_add(i: Plancha):
    return {"id": db.st_add({**i.model_dump(), "is_offcut": int(i.is_offcut)})}


@app.put("/api/planchas/{sid}")
def st_update(sid: int, i: Plancha):
    db.st_update(sid, {**i.model_dump(), "is_offcut": int(i.is_offcut)})
    return {"id": sid}


@app.delete("/api/planchas/{sid}")
def st_delete(sid: int):
    db.st_delete(sid)
    return {"ok": True}


class PedidoIA(BaseModel):
    texto: str = ""
    modelo: str


@app.get("/api/ia/modelos")
def ia_modelos():
    return {"modelos": ia.modelos()}


@app.post("/api/ia/proponer")
def ia_proponer(p: PedidoIA):
    return _try(ia.proponer, p.texto, p.modelo)


@app.post("/api/projects/{pid}/ia/revisar")
def ia_revisar(pid: int, p: PedidoIA):
    resumen = _try(servicio.resumen_para_ia, pid)
    return {"texto": _try(ia.revisar, resumen, p.modelo)}


STATIC = Path(__file__).parent / "static"


@app.get("/", response_class=HTMLResponse)
@app.get("/index.html", response_class=HTMLResponse)
def inicio():
    """Entrega la pantalla principal y le agrega el modulo de medidas 3D y planos (planos.js)."""
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    extra = '<script src="/planos.js?v=1"></script>'
    return HTMLResponse(html.replace("</body>", extra + "</body>") if "</body>" in html else html + extra,
                        headers={"Cache-Control": "no-store"})


app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
