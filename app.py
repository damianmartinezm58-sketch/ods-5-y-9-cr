"""
Streamlit version of the website "Industry, Innovation & Equality" (SDG 5 + SDG 9).

Streamlit only runs Python, so this file builds the same web page in Python:
  1. It reads base_de_datos.xlsx directly (no need to run actualizar_datos.py).
  2. It puts the page's CSS, JavaScript, the Three.js 3D library, the font and the
     logo inside one HTML document.
  3. It shows that document full screen with st.components.v1.html.
The team video is served by Streamlit from the "static" folder
(see .streamlit/config.toml -> enableStaticServing).

Run it on your computer:
    pip3 install -r requirements.txt
    streamlit run app.py
"""
import base64
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from actualizar_datos import leer_excel

CARPETA = Path(__file__).resolve().parent
EXCEL = CARPETA / "base_de_datos.xlsx"
ARCHIVOS = ["index.html", "css/estilos.css", "js/app.js", "js/sala3d.js", "js/ciudad3d.js",
            "vendor/three.min.js", "fonts/archivo-variable.woff2", "img/emblema.png", "base_de_datos.xlsx"]

st.set_page_config(
    page_title="Industry, Innovation & Equality · SDG 5 + SDG 9",
    page_icon=str(CARPETA / "img" / "emblema.png"),
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Hide Streamlit's own header and margins so the page fills the whole window
st.markdown(
    """
    <style>
      header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
      [data-testid="stStatusWidget"], footer { display: none !important; }
      html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { overflow: hidden !important; }
      .block-container, [data-testid="stMainBlockContainer"] { padding: 0 !important; max-width: 100% !important; }
      [data-testid="stVerticalBlock"] { gap: 0 !important; }
      [data-testid="stElementContainer"]:has(> iframe), .element-container:has(> iframe) { line-height: 0; }
      iframe { display: block; width: 100% !important; height: 100vh !important; border: 0 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


def leer(ruta):
    return (CARPETA / ruta).read_text(encoding="utf-8")


def en_base64(ruta):
    return base64.b64encode((CARPETA / ruta).read_bytes()).decode("ascii")


def script_seguro(codigo):
    # A literal "</script" inside inlined code would close the tag early
    return codigo.replace("</script", "<\\/script")


def ruta_estatica(valor):
    # "static/meet-us.mp4" (works with Live Server / GitHub Pages) -> "app/static/meet-us.mp4" (Streamlit)
    return "app/" + valor if isinstance(valor, str) and valor.startswith("static/") else valor


@st.cache_data(show_spinner=False)
def construir_pagina(_fechas):
    datos = leer_excel(EXCEL)
    for clave in ("conocenos_video", "conocenos_poster"):
        if clave in datos["textos"]:
            datos["textos"][clave] = ruta_estatica(datos["textos"][clave])

    fuente = "data:font/woff2;base64," + en_base64("fonts/archivo-variable.woff2")
    logo = "data:image/png;base64," + en_base64("img/emblema.png")
    css = leer("css/estilos.css").replace("../fonts/archivo-variable.woff2", fuente)

    html = leer("index.html")
    reemplazos = {
        '<link rel="icon" href="img/emblema.png" type="image/png">': "",
        '<link rel="preload" href="fonts/archivo-variable.woff2" as="font" type="font/woff2" crossorigin>': "",
        '<link rel="stylesheet" href="css/estilos.css">': "<style>\n" + css + "\n</style>",
        '<script src="datos.js"></script>': "<script>window.DATOS = " + script_seguro(json.dumps(datos, ensure_ascii=False)) + ";</script>",
        '<script src="vendor/three.min.js"></script>': "<script>" + script_seguro(leer("vendor/three.min.js")) + "</script>",
        '<script src="js/sala3d.js"></script>': "<script>" + script_seguro(leer("js/sala3d.js")) + "</script>",
        '<script src="js/ciudad3d.js"></script>': "<script>" + script_seguro(leer("js/ciudad3d.js")) + "</script>",
        '<script src="js/app.js"></script>': "<script>" + script_seguro(leer("js/app.js")) + "</script>",
    }
    for buscado, nuevo in reemplazos.items():
        if buscado not in html:
            raise RuntimeError(f"index.html changed and this line was not found: {buscado}")
        html = html.replace(buscado, nuevo)
    return html.replace('src="img/emblema.png"', f'src="{logo}"')


# The page is rebuilt automatically whenever the Excel or any page file changes
fechas = tuple((CARPETA / a).stat().st_mtime for a in ARCHIVOS)
try:
    pagina = construir_pagina(fechas)
except SystemExit as error:  # raised by leer_excel when a sheet or column is missing
    st.error(f"Problem in base_de_datos.xlsx: {error}")
    st.stop()

components.html(pagina, height=900, scrolling=True)
