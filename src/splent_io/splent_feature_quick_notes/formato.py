"""Texto con formato de las notas (negrita, alineación, listas, color de letra).

El editor de la nota envía HTML; antes de guardarlo se limpia con nh3 dejando solo las etiquetas
y los estilos que da la barra de formato, así que una nota nunca lleva scripts, enlaces ni estilos
que rompan la página. Las notas de antes eran texto plano: se siguen viendo igual (con sus saltos
de línea) y pasan a HTML la próxima vez que se guardan."""

import html
import re

import nh3

ETIQUETAS = {"p", "div", "br", "b", "strong", "i", "em", "u", "s", "strike", "ul", "ol", "li", "span", "font"}
# Solo «style» (y el «color» de <font>, que algunos navegadores usan para el color de la letra)
ATRIBUTOS = {etiqueta: {"style"} for etiqueta in ETIQUETAS} | {"font": {"style", "color"}}
# list-style-type: las listas con letras (a., b., c.)
ESTILOS = {"text-align", "color", "font-weight", "font-style", "text-decoration", "text-decoration-line", "list-style-type"}

# ¿Es HTML del editor, o texto plano de una nota antigua?
_ES_HTML = re.compile(r"<(?:%s)\b[^>]*>" % "|".join(sorted(ETIQUETAS)), re.IGNORECASE)


def es_html(texto):
    return bool(_ES_HTML.search(texto or ""))


def limpiar(texto):
    """HTML seguro para guardar: el del editor, limpio, o el texto plano convertido (con sus
    saltos de línea). Si no queda nada escrito, cadena vacía."""
    texto = texto or ""
    if es_html(texto):
        limpio = nh3.clean(texto, tags=ETIQUETAS, attributes=ATRIBUTOS, filter_style_properties=ESTILOS)
    else:
        limpio = html.escape(texto).replace("\n", "<br>")
    return limpio if plano(limpio) else ""


def plano(texto):
    """Solo las letras, sin formato (para el nombre de la nota o saber si está vacía)."""
    sin_etiquetas = nh3.clean(re.sub(r"<(br|/p|/div|/li)\b[^>]*>", " ", texto or "", flags=re.IGNORECASE), tags=set())
    return " ".join(html.unescape(sin_etiquetas).split())
