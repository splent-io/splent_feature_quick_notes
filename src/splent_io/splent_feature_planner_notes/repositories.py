from splent_framework.db import db
from splent_framework.repositories.BaseRepository import BaseRepository

from splent_io.splent_feature_planner_notes.models import ElementoNota, Nota


class NotaRepository(BaseRepository):
    def __init__(self):
        super().__init__(Nota)

    def de_usuario(self, user_id, q=""):
        """Notas del usuario, fijadas primero y luego las editadas más recientemente; con «q»,
        las que lo contienen en el título, el texto o algún elemento."""
        consulta = Nota.query.filter_by(user_id=user_id)
        if q:
            patron = f"%{q}%"
            consulta = consulta.filter(db.or_(
                Nota.titulo.ilike(patron), Nota.texto.ilike(patron),
                Nota.elementos.any(ElementoNota.texto.ilike(patron))))
        return consulta.order_by(Nota.fijada.desc(), Nota.actualizada.desc()).all()


class ElementoNotaRepository(BaseRepository):
    def __init__(self):
        super().__init__(ElementoNota)
