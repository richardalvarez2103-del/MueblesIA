import pytest
from app.core.generador import (ParamsMueble, ParamsDistribucion, generar, generar_distribucion, parsear_columnas)
from app.core.colisiones import detectar


def _sin_problemas(ps):
    r = detectar(ps)
    assert r["choques"] == [], r["choques"][:3]
    assert r["flotantes"] == [], r["flotantes"][:3]


def test_parser_formatos():
    c = parsear_columnas(["x2: puerta 418, cajon 178", "ancho 300 alto 400: 2 cajones 150, repisa", "# comentario"])
    assert len(c) == 3 and c[0].celdas[0].tipo == "puerta" and c[0].celdas[0].alto == 418
    assert c[2].ancho == 300 and c[2].alto == 400 and [x.tipo for x in c[2].celdas] == ["cajon", "cajon", "repisa"]
    c = parsear_columnas(["Cajón 150 + Repisa"])
    assert [x.tipo for x in c[0].celdas] == ["cajon", "repisa"]
    with pytest.raises(ValueError, match="No entiendo"):
        parsear_columnas(["silla 100"])


def test_caso_del_usuario_600x600x500():
    ps = generar_distribucion(ParamsDistribucion(ancho=600, alto=600, profundidad=500, columnas=["x2: puerta 418, cajon 178"]))
    puertas = [x for x in ps if x.role == "door"]
    frentes = [x for x in ps if x.role == "drawer_front"]
    assert len(puertas) == 2 and len(frentes) == 2
    assert all(abs(max(x.length, x.width) - 418) < 0.6 or abs(min(x.length, x.width) - 418) < 0.6 for x in puertas)
    assert all(abs(min(x.length, x.width) - 178) < 0.6 for x in frentes)
    assert {x.grupo for x in ps if x.role.startswith("drawer")} == {"Cajón 1", "Cajón 2"}
    _sin_problemas(ps)


def test_tv_de_la_imagen():
    cols = ["cajon 300, repisa, repisa, repisa", "alto 300: cajon", "alto 300: repisa, repisa", "alto 300: cajon",
            "cajon 300, repisa, repisa, repisa"]
    ps = generar_distribucion(ParamsDistribucion(ancho=1600, alto=600, profundidad=450, columnas=cols))
    assert sum(1 for x in ps if x.role == "drawer_front") == 4
    assert any(x.name.startswith("Tabla superior") for x in ps) and any(x.name.startswith("Tapa") for x in ps)
    _sin_problemas(ps)


def test_cuatro_cajones_en_fila_velador_ancho():
    ps = generar_distribucion(ParamsDistribucion(ancho=1200, alto=500, profundidad=450, columnas=["x4: cajon"]))
    assert sum(1 for x in ps if x.role == "drawer_front") == 4
    _sin_problemas(ps)


def test_errores_claros():
    with pytest.raises(ValueError, match="alturas suman"):
        generar_distribucion(ParamsDistribucion(ancho=600, alto=600, profundidad=500, columnas=["puerta 300, cajon 100"]))
    with pytest.raises(ValueError, match="no cabe"):
        generar_distribucion(ParamsDistribucion(ancho=600, alto=600, profundidad=300, columnas=["cajon"]))
    with pytest.raises(ValueError, match="no calzan"):
        generar_distribucion(ParamsDistribucion(ancho=600, alto=600, profundidad=500, columnas=["ancho 100: cajon", "ancho 100: cajon"]))


def test_generador_simple_agrupa_cajones():
    ps = generar(ParamsMueble(ancho=450, alto=600, profundidad=450, cajones=2))
    g = {x.grupo for x in ps if x.grupo}
    assert g == {"Cajón 1", "Cajón 2"}
    assert all(sum(1 for x in ps if x.grupo == n) == 5 for n in g)
    _sin_problemas(ps)
