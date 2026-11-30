import pytest
from app import db, servicio
from app.models import Project, Panel, Mueble
from app.core.puertas import crear_puerta_en_vano, guia_puertas, asignar_lados, n_bisagras
from app.core.hardware import calculate_hardware


def tab(i, nombre, normal, lx, ly, lz, hx, hy, hz, role="structure"):
    ext = {"x": (ly, lz), "y": (lx, lz), "z": (lx, ly)}
    dims = {"x": (hy - ly, hz - lz, hx - lx), "y": (hx - lx, hz - lz, hy - ly), "z": (hx - lx, hy - ly, hz - lz)}[normal]
    return Panel(id=i, name=nombre, normal=normal, length=dims[0], width=dims[1], thickness=dims[2], material_id="M",
                 position=((lx + hx) / 2, (ly + hy) / 2, (lz + hz) / 2), role=role)


def marco():
    # caja 600 x 600 x 500, tablas de 18
    return Mueble(id="m1", name="Velador", panels=[
        tab("izq", "Lateral izquierdo", "x", 0, 0, 0, 18, 600, 500),
        tab("der", "Lateral derecho", "x", 582, 0, 0, 600, 600, 500),
        tab("aba", "Base", "y", 18, 0, 0, 582, 18, 500),
        tab("arr", "Tapa", "y", 18, 582, 0, 582, 600, 500)])


ARGS = dict(luz=2, bisagras_n=0, material="M", espesor=18)


def test_puerta_sobrepuesta_completa_cubre_los_cantos():
    m = marco()
    p = crear_puerta_en_vano(m, "izq", "der", "aba", "arr", montaje="sobrepuesta_completa", lado="izquierda", **ARGS)
    assert (p.length, p.width) == (598.0, 598.0)           # 600 - 2 de holgura
    assert p.position[2] == 509 and p.role == "door" and p.bisagra_lado == "izquierda" and p.grupo == "Puerta 1"


def test_puerta_embutida_y_media():
    m = marco()
    e = crear_puerta_en_vano(m, "izq", "der", "aba", "arr", montaje="embutida", lado="derecha", **ARGS)
    assert (e.length, e.width) == (560.0, 560.0) and e.position[2] == 491    # 564 de vano - 2*2 ; al ras del frente
    md = crear_puerta_en_vano(m, "izq", "der", "aba", "arr", montaje="sobrepuesta_media", lado="arriba", **ARGS)
    assert (md.length, md.width) == (580.0, 580.0)


def test_errores_claros():
    m = marco()
    with pytest.raises(ValueError, match="borde arriba"):
        crear_puerta_en_vano(m, "izq", "der", "aba", "nada", montaje="embutida", lado="izquierda", **ARGS)
    with pytest.raises(ValueError, match="vano"):
        crear_puerta_en_vano(m, "der", "izq", "aba", "arr", montaje="embutida", lado="izquierda", **ARGS)
    with pytest.raises(ValueError, match="lado"):
        crear_puerta_en_vano(m, "izq", "der", "aba", "arr", montaje="embutida", lado="", **ARGS)


def test_guia_bisagras_y_apertura():
    m = marco()
    m.panels.append(crear_puerta_en_vano(m, "izq", "der", "aba", "arr", montaje="sobrepuesta_completa", lado="izquierda", **ARGS))
    pr = Project(name="P", muebles=[m])
    g = guia_puertas(pr)[0]
    assert g["n"] == 2 and g["lado"] == "izquierda" and "derecho se abre" in g["apertura"]
    assert g["centro_desde_canto"] == 22.5 and g["placa_frente"] == 37 and g["placa_sep"] == 32
    assert [x["desde_inicio"] for x in g["puntos"]] == [100.0, 498.0] and [x["desde_fin"] for x in g["puntos"]] == [498.0, 100.0]
    assert g["puntos"][0]["en_mueble"] == 101.0              # altura real en el mueble (Y)
    m.panels[-1].bisagra_lado, m.panels[-1].bisagras_n = "arriba", 3
    g = guia_puertas(pr)[0]
    assert g["n"] == 3 and g["inicio_ref"] == "borde izquierdo" and len(g["puntos"]) == 3 and g["puntos"][1]["desde_inicio"] == 299.0


def test_lados_por_defecto_y_conteo_en_herrajes():
    ps = [tab("a", "Puerta 1", "z", 0, 0, 500, 300, 900, 518, "door"), tab("b", "Puerta 2", "z", 300, 0, 500, 600, 900, 518, "door")]
    asignar_lados(ps)
    assert [p.bisagra_lado for p in ps] == ["izquierda", "derecha"]
    pr = Project(name="P", muebles=[Mueble(panels=ps, qty=2)])
    cat = [{"id": 1, "type": "bisagra", "name": "B", "length_mm": None, "active": True, "price": 10}]
    r = calculate_hardware(pr, cat)
    assert next(l for l in r["lines"] if l["type"] == "bisagra")["qty"] == 2 * 2 * n_bisagras(ps[0], pr)
    ps[0].bisagras_n = 4
    r = calculate_hardware(pr, cat)
    assert next(l for l in r["lines"] if l["type"] == "bisagra")["qty"] == 2 * (4 + 2)


def test_servicio_crea_puerta_en_el_proyecto():
    pid = db.save(Project(name="P", muebles=[marco()]))
    p = servicio.puerta_en_vano(pid, "m1", dict(izq="izq", der="der", abajo="aba", arriba="arr", montaje="embutida",
                                                lado="derecha", luz=2, bisagras_n=0, material="M", espesor=18))
    assert p.muebles[0].panels[-1].role == "door" and servicio.obtener(pid).muebles[0].panels[-1].bisagra_lado == "derecha"
    assert servicio.calcular_todo(pid)["guia_puertas"][0]["lado"] == "derecha"
