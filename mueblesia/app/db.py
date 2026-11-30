"""Persistencia SQLite: proyectos, inventario de planchas/retazos y catalogo de herrajes."""
import json, sqlite3, shutil, datetime
from pathlib import Path
from app.models import Project

DB_PATH = Path("data/muebles.db")
SEED_HW = Path(__file__).parent / "seed_hardware.json"
HW_FIELDS = ["type", "name", "length_mm", "diameter_mm", "pack_qty", "price", "stock_qty", "active"]
ST_FIELDS = ["material", "thickness", "length", "width", "quantity", "is_offcut", "price"]


def _conn():
    DB_PATH.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS projects(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, data TEXT, updated TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS hardware(
        id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT, name TEXT, length_mm REAL,
        diameter_mm REAL, pack_qty INTEGER DEFAULT 1, price REAL, stock_qty INTEGER DEFAULT 0,
        active INTEGER DEFAULT 1)""")
    c.execute("""CREATE TABLE IF NOT EXISTS planchas(
        id INTEGER PRIMARY KEY AUTOINCREMENT, material TEXT, thickness REAL, length REAL,
        width REAL, quantity INTEGER, is_offcut INTEGER DEFAULT 0, price REAL)""")
    if SEED_HW.exists():
        existentes = {r[0] for r in c.execute("SELECT DISTINCT type FROM hardware")}
        vacio = not existentes
        for it in json.loads(SEED_HW.read_text(encoding="utf-8")):
            if vacio or it["type"] not in existentes:      # agrega tipos nuevos sin tocar lo que ya editaste
                c.execute("INSERT INTO hardware(type,name,length_mm,diameter_mm,pack_qty) VALUES(?,?,?,?,?)",
                          (it["type"], it["name"], it["length_mm"], it["diameter_mm"], it["pack_qty"]))
                if not vacio:
                    existentes.add(it["type"])
    if c.execute("SELECT COUNT(*) FROM planchas").fetchone()[0] == 0:
        c.execute("INSERT INTO planchas(material,thickness,length,width,quantity,is_offcut) VALUES(?,?,?,?,?,0)",
                  ("Melamina blanca", 18, 2500, 1830, None))
        c.execute("INSERT INTO planchas(material,thickness,length,width,quantity,is_offcut) VALUES(?,?,?,?,?,0)",
                  ("Fondo HDF", 3, 2500, 1830, None))
    c.commit()
    return c


def _rows(sql, args=()):
    c = _conn()
    try:
        return [dict(r) for r in c.execute(sql, args).fetchall()]
    finally:
        c.close()


def _exec(sql, args=()):
    c = _conn()
    try:
        cur = c.execute(sql, args)
        c.commit()
        return cur.lastrowid
    finally:
        c.close()


def save(project: Project, pid=None) -> int:
    now = datetime.datetime.now().isoformat(timespec="seconds")
    data = project.model_dump_json()
    if pid is None:
        return _exec("INSERT INTO projects(name,data,updated) VALUES(?,?,?)", (project.name, data, now))
    _exec("UPDATE projects SET name=?,data=?,updated=? WHERE id=?", (project.name, data, now, pid))
    return pid


def load(pid: int):
    r = _rows("SELECT data FROM projects WHERE id=?", (pid,))
    return Project.model_validate_json(r[0]["data"]) if r else None


def list_projects():
    return _rows("SELECT id,name,updated FROM projects ORDER BY updated DESC")


def delete_project(pid: int):
    _exec("DELETE FROM projects WHERE id=?", (pid,))


def backup() -> Path:
    _conn().close()
    dest = DB_PATH.parent / "respaldos"
    dest.mkdir(exist_ok=True)
    out = dest / f"muebles_{datetime.datetime.now():%Y%m%d_%H%M%S}.db"
    shutil.copy2(DB_PATH, out)
    return out


def hw_list():
    return [{**r, "active": bool(r["active"])} for r in _rows("SELECT * FROM hardware ORDER BY type, length_mm")]


def hw_add(item: dict) -> int:
    return _exec(f"INSERT INTO hardware({','.join(HW_FIELDS)}) VALUES({','.join('?' * len(HW_FIELDS))})",
                 [item.get(f) for f in HW_FIELDS])


def hw_update(hid, item):
    _exec(f"UPDATE hardware SET {','.join(f + '=?' for f in HW_FIELDS)} WHERE id=?",
          [item.get(f) for f in HW_FIELDS] + [hid])


def hw_delete(hid):
    _exec("DELETE FROM hardware WHERE id=?", (hid,))


def st_list():
    return [{**r, "is_offcut": bool(r["is_offcut"])} for r in _rows(
        "SELECT * FROM planchas ORDER BY material, thickness, is_offcut, length DESC")]


def st_add(item: dict) -> int:
    return _exec(f"INSERT INTO planchas({','.join(ST_FIELDS)}) VALUES({','.join('?' * len(ST_FIELDS))})",
                 [item.get(f) for f in ST_FIELDS])


def st_update(sid, item):
    _exec(f"UPDATE planchas SET {','.join(f + '=?' for f in ST_FIELDS)} WHERE id=?",
          [item.get(f) for f in ST_FIELDS] + [sid])


def st_delete(sid):
    _exec("DELETE FROM planchas WHERE id=?", (sid,))
