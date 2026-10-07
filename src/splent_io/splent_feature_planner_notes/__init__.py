from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.services.service_locator import register_service

from splent_io.splent_feature_planner_notes.services import ElementoNotaService, NotaService

planner_notes_bp = create_blueprint(__name__)


def init_feature(app):
    register_service(app, "NotaService", NotaService)
    register_service(app, "ElementoNotaService", ElementoNotaService)


def inject_context_vars(app):
    return {}
