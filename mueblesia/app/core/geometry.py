"""Geometria de paneles y deteccion de uniones por contacto.

Convencion de ejes (X ancho, Y altura, Z profundidad; el frente del mueble esta en Z maximo):
  normal 'x': largo -> Y, ancho -> Z | normal 'y': largo -> X, ancho -> Z
  normal 'z': largo -> X, ancho -> Y
position = centro de la pieza.
"""
from dataclasses import dataclass
from app.models import Panel

AX = {"x": 0, "y": 1, "z": 2}
FACE_AXES = {"x": (1, 2), "y": (0, 2), "z": (0, 1)}


def aabb(p: Panel):
    size = [0.0, 0.0, 0.0]
    la, wa = FACE_AXES[p.normal]
    size[la], size[wa], size[AX[p.normal]] = p.length, p.width, p.thickness
    lo = [p.position[i] - size[i] / 2 for i in range(3)]
    hi = [p.position[i] + size[i] / 2 for i in range(3)]
    return lo, hi


@dataclass
class Joint:
    face_panel: Panel
    edge_panel: Panel
    length_mm: float
    axis: int
    offset_mm: float


def find_joints(panels, tol=1.0, min_overlap=10.0):
    joints = []
    for i, a in enumerate(panels):
        alo, ahi = aabb(a)
        for b in panels[i + 1:]:
            blo, bhi = aabb(b)
            for k in range(3):
                if not (abs(ahi[k] - blo[k]) <= tol or abs(bhi[k] - alo[k]) <= tol):
                    continue
                others = [j for j in range(3) if j != k]
                ov = [min(ahi[j], bhi[j]) - max(alo[j], blo[j]) for j in others]
                if min(ov) <= 0 or max(ov) < min_overlap:
                    continue
                j_axis = others[ov.index(max(ov))]
                start = max(alo[j_axis], blo[j_axis])
                a_face, b_face = AX[a.normal] == k, AX[b.normal] == k
                if a_face and not b_face:
                    joints.append(Joint(a, b, max(ov), j_axis, start - blo[j_axis]))
                elif b_face and not a_face:
                    joints.append(Joint(b, a, max(ov), j_axis, start - alo[j_axis]))
    return joints
