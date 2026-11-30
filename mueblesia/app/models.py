"""Modelo de datos del proyecto (todo en milimetros).

Un PROYECTO contiene uno o mas MUEBLES (cada uno con su cantidad de copias iguales).
Cada pieza puede pertenecer a un GRUPO (por ejemplo un cajon completo) para moverlo en conjunto.
Las puertas guardan el lado de sus bisagras (direccion de apertura).
"""
from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

Axis = Literal["x", "y", "z"]
Grain = Literal["length", "width", "none"]
Role = Literal["structure", "door", "drawer_front", "drawer_box", "shelf",
               "shelf_adjustable", "back", "other"]
Metodo = Literal["confirmat", "minifix", "tarugos", "tornillo_oculto", "perno_anclaje", "tornillo_directo"]
LadoBisagra = Literal["", "izquierda", "derecha", "arriba", "abajo"]
Montaje = Literal["", "sobrepuesta_completa", "sobrepuesta_media", "embutida"]


class Panel(BaseModel):
    id: str
    name: str
    normal: Axis = "y"
    length: float = Field(gt=0)
    width: float = Field(gt=0)
    thickness: float = Field(gt=0)
    position: tuple[float, float, float] = (0, 0, 0)   # centro de la pieza
    material_id: str
    grain: Grain = "none"
    edges: tuple[bool, bool, bool, bool] = (False, False, False, False)
    edge_band_mm: float = 0.4
    role: Role = "structure"
    grupo: str = ""                 # nombre del grupo (ej. "Cajón 1"); vacío = pieza suelta
    bisagra_lado: LadoBisagra = ""  # solo puertas: lado donde van las bisagras ("" = sugerido)
    bisagras_n: int = Field(default=0, ge=0, le=8)   # 0 = automatico segun altura
    montaje: Montaje = ""           # solo informativo: como se creo la puerta
    note: str = ""
    exclude_from_cutlist: bool = False


class Mueble(BaseModel):
    id: str = "m1"
    name: str = "Mueble 1"
    qty: int = Field(default=1, ge=1, le=99)
    panels: list[Panel] = []


class Stock(BaseModel):
    """Plancha o retazo ASIGNADO a este proyecto."""
    id: str
    material_id: str
    thickness: float = Field(gt=0)
    length: float = Field(gt=0)
    width: float = Field(gt=0)
    quantity: Optional[int] = None
    is_offcut: bool = False
    price: Optional[float] = None
    inv_id: Optional[int] = None


class HingeRule(BaseModel):
    max_height_mm: float
    qty: int


class HardwareRules(BaseModel):
    """Reglas editables. Los valores iniciales son un PUNTO DE PARTIDA, validalos con la ficha de tu herraje."""
    strategy: str = "confirmat"
    min_penetration_mm: float = 25.0
    max_penetration_mm: float = 40.0
    dowels_spacing_mm: float = 150.0
    glue_ml_per_m: float = 10.0
    back_screw_spacing_mm: float = 200.0
    hinges: list[HingeRule] = [HingeRule(max_height_mm=900, qty=2),
                               HingeRule(max_height_mm=1600, qty=3),
                               HingeRule(max_height_mm=2000, qty=4),
                               HingeRule(max_height_mm=99999, qty=5)]
    slide_length_mm: float = 400.0
    shelf_supports_per_shelf: int = 4
    handles_per_front: int = 1
    # bisagras de cazoleta
    bisagra_copa_diam_mm: float = 35.0
    bisagra_k_mm: float = 5.0            # canto de la puerta -> borde de la cazoleta (centro = K + radio)
    bisagra_copa_prof_mm: float = 12.5
    bisagra_dist_extremo_mm: float = 100.0   # extremo de la puerta -> centro de la primera/ultima bisagra
    placa_dist_frente_mm: float = 37.0       # frente del mueble -> linea de tornillos de la placa
    placa_sep_mm: float = 32.0               # separacion entre los 2 tornillos de la placa


class MetodoRule(BaseModel):
    espaciado_mm: float = 200.0
    minimo: int = 2
    tarugos_guia: bool = False
    cola: bool = False


def _metodos_def() -> dict:
    return {
        "confirmat": MetodoRule(espaciado_mm=200, minimo=2, tarugos_guia=False, cola=False),
        "minifix": MetodoRule(espaciado_mm=200, minimo=2, tarugos_guia=True, cola=True),
        "tarugos": MetodoRule(espaciado_mm=150, minimo=2, tarugos_guia=False, cola=True),
        "tornillo_oculto": MetodoRule(espaciado_mm=200, minimo=2, tarugos_guia=False, cola=True),
        "perno_anclaje": MetodoRule(espaciado_mm=200, minimo=2, tarugos_guia=True, cola=False),
        "tornillo_directo": MetodoRule(espaciado_mm=200, minimo=2, tarugos_guia=False, cola=False),
    }


class ArmadoRules(BaseModel):
    defecto: Metodo = "confirmat"
    por_categoria: dict[str, Metodo] = {}
    metodos: dict[str, MetodoRule] = Field(default_factory=_metodos_def)


class Settings(BaseModel):
    kerf: float = 3.2
    margin: float = 10.0
    style: Literal["guillotine", "free"] = "guillotine"
    retazo_min_mm: float = 150.0
    max_span_mm: float = 800.0
    hardware: HardwareRules = HardwareRules()
    armado: ArmadoRules = Field(default_factory=ArmadoRules)

    @model_validator(mode="before")
    @classmethod
    def _migrar(cls, d):
        if isinstance(d, dict) and "armado" not in d:
            est = (d.get("hardware") or {}).get("strategy")
            if est in ("confirmat", "minifix", "tarugos"):
                d = {**d, "armado": {"defecto": est}}
        return d


class Project(BaseModel):
    name: str
    muebles: list[Mueble] = []
    stocks: list[Stock] = []
    settings: Settings = Field(default_factory=Settings)

    @model_validator(mode="before")
    @classmethod
    def _migrar(cls, d):
        if isinstance(d, dict) and "panels" in d and "muebles" not in d:
            d = dict(d)
            d["muebles"] = [{"id": "m1", "name": d.get("name", "Mueble 1"), "qty": 1, "panels": d.pop("panels")}]
        return d
