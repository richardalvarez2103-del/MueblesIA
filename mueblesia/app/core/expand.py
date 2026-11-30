"""Expande un proyecto con varios muebles (y copias) en una lista plana de piezas para calcular."""
from app.models import Project, Panel


def expandir(project: Project):
    """Devuelve (piezas, info). Cada copia de cada mueble genera sus propias piezas con id unico."""
    multi = len(project.muebles) > 1 or any(m.qty > 1 for m in project.muebles)
    out, info = [], {}
    for m in project.muebles:
        for k in range(1, m.qty + 1):
            pref = ""
            if multi:
                pref = f"{m.name}{f' #{k}' if m.qty > 1 else ''} · "
            for p in m.panels:
                if p.exclude_from_cutlist:
                    continue
                q = p.model_copy(update={"id": f"{m.id}.{k}.{p.id}", "name": pref + p.name})
                out.append(q)
                info[q.id] = {"mueble": m.name, "copia": k, "pieza": p.name}
    return out, info
