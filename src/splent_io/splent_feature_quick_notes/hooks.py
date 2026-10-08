"""Enlace «Notas» en la barra superior."""

from flask import render_template
from splent_framework.hooks.template_hooks import register_template_hook


def nav_notas():
    return render_template("hooks/nav_notas.html")


register_template_hook("calendars.nav", nav_notas, order=30)  # Tareas · Calendario · Notas · Mis calendarios
