from splent_framework.seeders.BaseSeeder import BaseSeeder
from splent_io.splent_feature_auth.models import User

from splent_io.splent_feature_quick_notes.models import ElementoNota, Nota


class NotasSeeder(BaseSeeder):
    """Una nota de ejemplo con lista para cada usuario sembrado sin notas."""

    def run(self):
        for user in User.query.all():
            if Nota.query.filter_by(user_id=user.id).first():
                continue
            compra = Nota(user_id=user.id, titulo="Compra", es_lista=True)
            self.seed([compra])
            self.seed([ElementoNota(nota_id=compra.id, texto=t, orden=i) for i, t in enumerate(["Pan", "Leche", "Café"], 1)])
