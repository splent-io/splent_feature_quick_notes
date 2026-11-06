from flask import abort
from splent_framework.db import db
from splent_framework.services.BaseService import BaseService

from splent_io.splent_feature_quick_notes import formato
from splent_io.splent_feature_quick_notes.models import ElementoNota, Nota, ahora
from splent_io.splent_feature_quick_notes.repositories import ElementoNotaRepository, NotaRepository


class NotaService(BaseService):
    """Notas del cuaderno de cada usuario (privadas: nadie más las ve)."""

    def __init__(self):
        super().__init__(NotaRepository())

    def de_usuario(self, user, q=""):
        return self.repository.de_usuario(user.id, q.strip())

    def propia_or_404(self, user, nota_id):
        nota = self.repository.get_by_id(nota_id)
        if nota is None or nota.user_id != user.id:
            abort(404)
        return nota

    def crear(self, user, titulo, texto, es_lista=False):
        """Devuelve (nota, None) o (None, error) si no hay ni título ni texto (una lista sí puede nacer
        vacía: lo suyo son los elementos). El texto se guarda con su formato, limpio (formato.limpiar)."""
        titulo, texto = (titulo or "").strip()[:120], formato.limpiar(texto)
        if not titulo and not texto and not es_lista:
            return None, "Escribe un título o algo de texto."
        return self.create(user_id=user.id, titulo=titulo, texto=texto, es_lista=es_lista), None

    def guardar(self, nota, titulo, texto):
        nota.titulo, nota.texto = (titulo or "").strip()[:120], formato.limpiar(texto)
        db.session.commit()

    def fijar(self, nota):
        """Fijar no es editar: la fecha de la última edición no cambia."""
        Nota.query.filter_by(id=nota.id).update({"fijada": not nota.fijada, "actualizada": nota.actualizada})
        db.session.commit()

    def borrar(self, nota):
        db.session.delete(nota)
        db.session.commit()

    def limpiar(self, nota):
        """Borra los elementos ya marcados de la lista."""
        for e in [e for e in nota.elementos if e.hecho]:
            db.session.delete(e)
        nota.actualizada = ahora()
        db.session.commit()


class ElementoNotaService(BaseService):
    def __init__(self):
        super().__init__(ElementoNotaRepository())

    def propio_or_404(self, user, elemento_id):
        elemento = self.repository.get_by_id(elemento_id)
        if elemento is None or elemento.nota.user_id != user.id:
            abort(404)
        return elemento

    def crear(self, nota, texto):
        """Añade un elemento al final de la lista. Devuelve un mensaje de error o None."""
        texto = (texto or "").strip()[:200]
        if not texto:
            return "Escribe el elemento."
        orden = max((e.orden for e in nota.elementos), default=0) + 1
        db.session.add(ElementoNota(nota_id=nota.id, texto=texto, orden=orden))
        nota.actualizada = ahora()
        db.session.commit()
        return None

    def actualizar(self, elemento, texto):
        texto = (texto or "").strip()[:200]
        if not texto:
            return "Escribe el elemento."
        elemento.texto = texto
        elemento.nota.actualizada = ahora()
        db.session.commit()
        return None

    def alternar(self, elemento):
        elemento.hecho = not elemento.hecho
        db.session.commit()

    def borrar(self, elemento):
        db.session.delete(elemento)
        db.session.commit()

    def ordenar(self, nota, ids):
        """Guarda el nuevo orden tras arrastrar (los que no vengan van detrás)."""
        por_id = {str(e.id): e for e in nota.elementos}
        ordenados = [por_id.pop(str(i)) for i in ids if str(i) in por_id] + list(por_id.values())
        for n, e in enumerate(ordenados, 1):
            e.orden = n
        db.session.commit()
