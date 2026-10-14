from datetime import datetime
from zoneinfo import ZoneInfo

from markupsafe import Markup
from splent_framework.db import db

from splent_io.splent_feature_quick_notes import formato


def ahora():
    """Fecha y hora actuales en Madrid, sin zona."""
    return datetime.now(ZoneInfo("Europe/Madrid")).replace(tzinfo=None)


class Nota(db.Model):
    """Nota privada de un usuario: texto con formato (HTML limpio, ver formato.py) y,
    opcionalmente, una lista de elementos para marcar."""

    __tablename__ = "nota"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    titulo = db.Column(db.String(120), nullable=False, default="")
    texto = db.Column(db.Text, nullable=False, default="")
    fijada = db.Column(db.Boolean, nullable=False, default=False)
    creada = db.Column(db.DateTime, nullable=False, default=ahora)
    actualizada = db.Column(db.DateTime, nullable=False, default=ahora, onupdate=ahora)

    usuario = db.relationship("User", backref=db.backref("notas", lazy="dynamic", cascade="all, delete-orphan"))
    elementos = db.relationship("ElementoNota", back_populates="nota", cascade="all, delete-orphan",
                                passive_deletes=True, order_by="(ElementoNota.orden, ElementoNota.id)")

    def __str__(self):
        return self.titulo or self.texto_plano[:40] or "Nota sin título"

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
