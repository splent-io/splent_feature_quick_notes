from markupsafe import Markup
from splent_framework.db import db
from splent_framework.site import local_now

from splent_io.splent_feature_quick_notes import formato


MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def ahora():
    """Fecha y hora actuales en la hora del sitio (TIMEZONE), sin zona."""
    return local_now(naive=True)


class Nota(db.Model):
    """Nota o lista privada de un usuario. Una nota es texto con formato (HTML limpio, ver
    formato.py); una lista, además de ese texto como descripción, tiene elementos para marcar."""

    __tablename__ = "nota"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    titulo = db.Column(db.String(120), nullable=False, default="")
    texto = db.Column(db.Text, nullable=False, default="")
    fijada = db.Column(db.Boolean, nullable=False, default=False)
    es_lista = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
    creada = db.Column(db.DateTime, nullable=False, default=ahora)
    actualizada = db.Column(db.DateTime, nullable=False, default=ahora, onupdate=ahora)

    usuario = db.relationship("User", backref=db.backref("notas", lazy="dynamic", cascade="all, delete-orphan"))
    elementos = db.relationship("ElementoNota", back_populates="nota", cascade="all, delete-orphan",
                                passive_deletes=True, order_by="(ElementoNota.orden, ElementoNota.id)")

    def __str__(self):
        return self.titulo or self.texto_plano[:40] or f"{self.nombre_tipo.capitalize()} sin título"

    @property
    def nombre_tipo(self):
        return "lista" if self.es_lista else "nota"

    @property
    def cuando(self):
        """Última edición como en las notas del móvil: la hora si es de hoy, «Ayer» o el día."""
        hoy, dia = ahora().date(), self.actualizada.date()
        if dia == hoy:
            return f"{self.actualizada:%H:%M}"
        if (hoy - dia).days == 1:
            return "Ayer"
        return f"{dia.day} {MESES[dia.month - 1]}" + ("" if dia.year == hoy.year else f" {dia.year}")

    @property
    def vista_previa(self):
        """Lo que se ve de ella en su fila: lo que falta por marcar o el texto que no va de título."""
        if self.elementos:
            pendientes = [e.texto for e in self.elementos if not e.hecho]
            hechos = len(self.elementos) - len(pendientes)
            return f"{hechos}/{len(self.elementos)} · " + (", ".join(pendientes) or "Todo marcado")
        texto = self.texto_plano if self.titulo else self.texto_plano[40:].strip()
        return texto or ("Sin elementos" if self.es_lista else "")

    @property
    def texto_html(self):
        """El texto con su formato, listo para pintar (limpio otra vez, por si acaso)."""
        return Markup(formato.limpiar(self.texto))

    @property
    def texto_plano(self):
        return formato.plano(formato.limpiar(self.texto))

    def __repr__(self):
        return f"Nota<{self.id} {self}>"


class ElementoNota(db.Model):
    __tablename__ = "elemento_nota"

    id = db.Column(db.Integer, primary_key=True)
    nota_id = db.Column(db.Integer, db.ForeignKey("nota.id", ondelete="CASCADE"), nullable=False)
    texto = db.Column(db.String(200), nullable=False)
    hecho = db.Column(db.Boolean, nullable=False, default=False)
    orden = db.Column(db.Integer, nullable=False, default=0)

    nota = db.relationship("Nota", back_populates="elementos")

    def __str__(self):
        return self.texto
