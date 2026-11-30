from app.core.ia import Propuesta, _normalizar, _dimensiones


def test_extrae_dimensiones_del_texto_y_no_pregunta():
    t = "el mueble es 600 x 600 x 500 profundidad, 2 columnas una puerta abajo de 418 y arriba un cajon de 178"
    pr = _normalizar(Propuesta(preguntas=["¿La altura del cajon es 178?", "¿Seguro?"], columnas=["x2: puerta 418, cajon 178"]), t)
    assert (pr.ancho, pr.alto, pr.profundidad) == (600, 600, 500)
    assert pr.preguntas == [] and pr.columnas == ["x2: puerta 418, cajon 178"]


def test_solo_pregunta_lo_que_falta():
    pr = _normalizar(Propuesta(ancho=800), "un mueble de 800")
    assert len(pr.preguntas) == 1 and "alto" in pr.preguntas[0] and "profundidad" in pr.preguntas[0]
    assert _dimensiones("sin medidas") is None
