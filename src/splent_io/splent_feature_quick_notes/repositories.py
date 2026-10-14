import unicodedata

from splent_framework.repositories.BaseRepository import BaseRepository

from splent_io.splent_feature_quick_notes.models import ElementoNota, Nota


def _normalizar(texto):
    """En minúsculas y sin tildes, para comparar al buscar («Canción» = «cancion»)."""
    descompuesto = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in descompuesto if not unicodedata.combining(c)).casefold()


class NotaRepository(BaseRepository):
    def __init__(self):
        super().__init__(Nota)

    def de_usuario(self, user_id, q=""):
        """Notas del usuario, fijadas primero y luego las editadas más recientemente; con «q»,
        las que lo contienen en el título, el texto o algún elemento. Se busca en lo que se lee
        (sin el HTML del formato), sin distinguir mayúsculas ni tildes."""
        notas = Nota.query.filter_by(user_id=user_id).order_by(Nota.fijada.desc(), Nota.actualizada.desc()).all()
        if not q:
            return notas
        buscado = _normalizar(q)
        return [n for n in notas
                if any(buscado in _normalizar(t) for t in [n.titulo, n.texto_plano] + [e.texto for e in n.elementos])]


class ElementoNotaRepository(BaseRepository):
    def __init__(self):
        super().__init__(ElementoNota)
