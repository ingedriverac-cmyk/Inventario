import sys
import asyncio

# Solución para compatibilidad de red en Windows con Python moderno
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, date, timedelta
import os
import requests
import json
import io
import html as _html
import base64
import re
import hmac
import time
from PIL import Image

# Configuración de la página y diseño estético
try:  # Color de tema naranja (barras de progreso, casillas, selección) sin necesidad del archivo config.toml
    st._config.set_option("theme.base", "light")
    st._config.set_option("theme.primaryColor", "#FF7F00")
except Exception:
    pass

st.set_page_config(
    page_title="Control de Inventario - Bepensa / Coca-Cola",
    page_icon=":material/ac_unit:",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS (tema ejecutivo: azul marino Bepensa, rojo solo como acento, fondo neutro)
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;500;600;700&display=swap');

    :root {
        --tinta: #1F2937;
        --tinta-osc: #111827;
        --naranja: #FF7F00;
        --naranja-osc: #D95F00;
        --naranja-int: #F25C00;
        --filtro: #D3D7DE;
        --filtro-borde: #9AA3AF;
        --rojo: #E60012;
        --fondo: #F5F7FA;
        --borde: #E5E7EB;
        --texto: #111827;
        --texto-sec: #6B7280;
    }

    /* Fondo neutro y tipografía (sin tocar <span>, que usa la fuente de iconos de Streamlit) */
    .stApp { background-color: var(--fondo); }
    html, body, .stApp, .stMarkdown, h1, h2, h3, h4, label, p, button, input, textarea {
        font-family: 'Source Sans 3', 'Segoe UI', Roboto, Arial, sans-serif;
    }

    /* Modo presentación: sin menú ni pie de Streamlit */
    #MainMenu, footer { visibility: hidden; }
    header[data-testid="stHeader"] { background: transparent; }

    /* Contenedor principal como columna flexible (evita saltos al cargar componentes) */
    [data-testid="stAppViewContainer"] > .main {
        display: flex;
        flex-direction: column;
        min-height: 100vh;
    }
    [data-testid="stAppViewContainer"] > .main > .block-container {
        flex: 1;
        padding-top: 1rem;
    }

    /* Títulos */
    h1, h2, h3, h4 { color: var(--tinta); letter-spacing: -0.01em; }
    h3 { font-weight: 700; }
    hr { border-color: var(--borde) !important; margin: 1.2rem 0 !important; }

    /* Barra superior naranja con texto centrado y fecha en blanco */
    .top-bar-naranja {
        background-color: #FF7F00;
        padding: 14px 20px;
        border-radius: 8px;
        margin-bottom: 18px;
        text-align: center;
    }
    .top-bar-naranja .app-header {
        position: relative;
        padding: 0;
        margin: 0;
        border-bottom: none;
    }
    .top-bar-naranja .app-header::after { display: none; }
    .top-bar-naranja .app-header h1 {
        margin: 0 !important;
        padding: 0 !important;
        font-size: 1.9rem;
        font-weight: 700;
        color: var(--tinta);
    }
    .top-bar-naranja .app-header p {
        margin: 4px 0 0 0;
        font-size: .95rem;
        color: #FFFFFF !important;
    }

    /* Barra lateral */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #151515 0%, #000000 100%);
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    [data-testid="stSidebar"] > div:first-child {
        display: flex;
        flex-direction: column;
        flex-grow: 1;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] p {
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] {
        background-color: #ffffff;
        color: #111827;
        border-radius: 8px;
    }
    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] * { color: #111827 !important; }
    [data-testid="stSidebar"] input { background: #FFFFFF !important; color: #111827 !important; }
    [data-testid="stSidebar"] [data-baseweb="input"],
    [data-testid="stSidebar"] [data-baseweb="base-input"] { background: #FFFFFF !important; border-radius: 8px; }
    [data-testid="stSidebar"] [data-testid="stAlert"] {
        background: rgba(255,255,255,.10);
        border: 1px solid rgba(255,255,255,.28);
        border-radius: 8px;
    }

    .side-brand { text-align: center; padding: 6px 0 2px 0; }
    .side-brand .t { font-size: 1.55rem; font-weight: 700; color: #FFFFFF; }
    .side-brand .s { font-size: .85rem; color: rgba(255,255,255,.72); }
    .session-chip {
        background: rgba(255,255,255,.10);
        border: 1px solid rgba(255,255,255,.22);
        border-radius: 8px;
        padding: 8px 12px;
        margin-bottom: 12px;
        font-size: .85rem;
        color: #FFFFFF;
    }
    .session-chip .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #22C55E; margin-right: 8px; }

    /* Menú de navegación: lista con indicador de sección activa */
    [class*="st-key-nav_"] [role="radiogroup"] { gap: 2px; }
    [class*="st-key-nav_"] label[data-baseweb="radio"] {
        width: 100%;
        margin: 0;
        padding: 9px 12px;
        border-radius: 8px;
        border-left: 3px solid transparent;
        cursor: pointer;
    }
    [class*="st-key-nav_"] label[data-baseweb="radio"]:hover { background: rgba(255,255,255,.08); }
    [class*="st-key-nav_"] label[data-baseweb="radio"] > div:not(:has([data-testid="stMarkdownContainer"])) { display: none; }
    [class*="st-key-nav_"] label[data-baseweb="radio"]:has(input:checked) {
        background: rgba(255,255,255,.14);
        border-left-color: var(--naranja);
    }
    [class*="st-key-nav_"] label[data-baseweb="radio"]:has(input:checked) p { font-weight: 700; }

    /* Botones: naranja */
    div.stButton > button, div.stFormSubmitButton > button, div.stDownloadButton > button {
        background-color: var(--naranja) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px;
        padding: 8px 18px;
        font-weight: 600;
        box-shadow: 0 2px 6px rgba(217,95,0,.25);
        transition: background-color .15s ease, transform .1s ease;
    }
    div.stFormSubmitButton > button { width: 100%; }
    div.stButton > button:hover, div.stFormSubmitButton > button:hover, div.stDownloadButton > button:hover {
        background-color: var(--naranja-osc) !important;
        color: #FFFFFF !important;
        transform: translateY(-1px);
    }
    div.stButton > button:disabled, div.stFormSubmitButton > button:disabled {
        background-color: #D1D5DB !important; color: #6B7280 !important; box-shadow: none; transform: none;
    }
    /* Inicio y cierre de sesión: naranja intenso */
    [data-testid="stSidebar"] div.stButton > button, [data-testid="stSidebar"] div.stFormSubmitButton > button {
        background-color: var(--naranja-int) !important;
        box-shadow: 0 2px 8px rgba(242,92,0,.45);
    }
    [data-testid="stSidebar"] div.stButton > button:hover, [data-testid="stSidebar"] div.stFormSubmitButton > button:hover {
        background-color: #D94F00 !important;
    }
    div.stButton > button p, div.stFormSubmitButton > button p, div.stDownloadButton > button p { color: inherit !important; }

    /* Etiqueta de rol en barra lateral */
    .role-badge {
        display: inline-block;
        background: rgba(255, 127, 0, 0.22);
        border: 1px solid #FF7F00;
        color: #FFA03A;
        font-size: .72rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        text-transform: uppercase;
        margin-left: 6px;
    }

    /* Tarjetas KPI (una sola clase; el color solo marca el tipo de indicador) */
    .kpi {
        background: #FFFFFF;
        border: 1px solid var(--borde);
        border-top: 3px solid var(--c, #1F2937);
        border-radius: 8px;
        padding: 14px 18px 12px 18px;
        margin-bottom: 12px;
    }
    .kpi .lbl { font-size: .9rem; font-weight: 600; color: var(--texto-sec); margin-bottom: 2px; }
    .kpi .val { font-size: 2rem; font-weight: 700; color: var(--texto); line-height: 1.15; font-variant-numeric: tabular-nums; }
    .kpi .sub { font-size: .8rem; color: var(--texto-sec); margin-top: 2px; }
    .kpi .trend {
        display: inline-block;
        font-size: .78rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        margin-top: 4px;
    }
    .kpi .trend.pos { background: #DCFCE7; color: #166534; }
    .kpi .trend.neg { background: #FEE2E2; color: #991B1B; }
    .kpi .trend.neu { background: #F3F4F6; color: #374151; }

    /* ===== Catálogo de especificaciones ===== */
    /* Banner de encabezado de cada apartado (naranja Bepensa) */
    .page-hero { background: linear-gradient(135deg, #D95F00 0%, #FF7F00 58%, #FFA03A 100%); border-radius: 14px;
        padding: 24px 32px; margin-bottom: 18px; position: relative; overflow: hidden;
        display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
        box-shadow: 0 6px 18px rgba(217,95,0,.25); }
    .page-hero:after { content: ""; position: absolute; right: -50px; top: -70px; width: 230px; height: 230px;
        border-radius: 50%; background: rgba(255,255,255,.16); }
    .page-hero:before { content: ""; position: absolute; right: 120px; bottom: -90px; width: 170px; height: 170px;
        border-radius: 50%; background: rgba(255,255,255,.10); }
    .page-hero .ph-txt { position: relative; z-index: 1; }
    .page-hero h2 { color: #FFFFFF !important; margin: 0 0 4px 0; font-size: 1.75rem; font-weight: 700;
        text-shadow: 0 1px 2px rgba(0,0,0,.18); }
    .page-hero p { color: #FFF4E5 !important; margin: 0; font-size: 1rem; text-shadow: 0 1px 2px rgba(0,0,0,.12); }
    .page-hero .ph-date { position: relative; z-index: 1; background: rgba(255,255,255,.22); color: #FFFFFF;
        font-size: .85rem; font-weight: 600; padding: 6px 14px; border-radius: 999px; white-space: nowrap; }
    .page-hero .ph-left { position: relative; z-index: 1; display: flex; align-items: center; gap: 16px; }
    .page-hero .ph-ic { width: 46px; height: 46px; border-radius: 12px; background: rgba(255,255,255,.22);
        display: flex; align-items: center; justify-content: center; color: #FFFFFF; flex: none; }
    .page-hero .ph-date { display: inline-flex; align-items: center; gap: 7px; }
    .sp-tile .k { display: flex; align-items: center; gap: 6px; }
    .sp-tile .k svg { width: 15px; height: 15px; flex: none; color: #6B7280; }
    .sp-noimg svg { width: 36px; height: 36px; display: block; margin: 0 auto 8px auto; color: #9CA3AF; }
    [data-testid="stDialog"] [data-testid="stImage"], [role="dialog"] [data-testid="stImage"] { display: flex; justify-content: center; }
    [data-testid="stDialog"] [data-testid="stFullScreenFrame"], [role="dialog"] [data-testid="stFullScreenFrame"] { width: 100%; display: flex; justify-content: center; }
    [data-testid="stDialog"] [data-testid="stImage"], [role="dialog"] [data-testid="stImage"] { width: 100%; }
    [data-testid="stDialog"] [data-testid="stImageContainer"], [role="dialog"] [data-testid="stImageContainer"] { width: auto !important; max-width: 100%; }
    [data-testid="stDialog"] [data-testid="stImage"] img, [role="dialog"] [data-testid="stImage"] img { max-height: 52vh; width: auto !important;
        max-width: 100%; object-fit: contain; border-radius: 10px; }
    .sp-count { color: var(--texto-sec); font-size: .9rem; margin: 4px 0 14px 0; }
    .sp-count b { color: var(--tinta); }
    .sp-card { background: #FFFFFF; border: 1px solid var(--borde); border-radius: 14px; overflow: hidden;
        box-shadow: 0 1px 3px rgba(16,24,40,.06); transition: transform .15s ease, box-shadow .15s ease;
        margin-bottom: 8px; }
    .sp-card:hover { transform: translateY(-3px); box-shadow: 0 10px 24px rgba(0,59,92,.15); }
    .sp-img { height: 210px; display: flex; align-items: center; justify-content: center;
        background: radial-gradient(circle at 50% 40%, #FFFFFF 0%, #EEF2F7 100%); border-bottom: 1px solid var(--borde); padding: 10px; }
    .sp-img img { max-height: 190px; max-width: 100%; object-fit: contain; mix-blend-mode: multiply; }
    .sp-noimg { text-align: center; color: #9CA3AF; font-size: .85rem; }
    .sp-noimg .ic { font-size: 2.4rem; display: block; margin-bottom: 4px; opacity: .8; }
    .sp-body { padding: 16px 18px 18px 18px; }
    .sp-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 14px; }
    .sp-model { font-size: 1.35rem; font-weight: 700; color: var(--tinta); line-height: 1.1; }
    .sp-badge { background: #FDECEE; color: var(--rojo); font-size: .68rem; font-weight: 700; letter-spacing: .04em;
        text-transform: uppercase; padding: 4px 10px; border-radius: 999px; white-space: nowrap; }
    .sp-tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .sp-tile { background: #F5F7FA; border-radius: 10px; padding: 9px 12px; }
    .sp-tile.full { grid-column: 1 / -1; }
    .sp-tile .k { font-size: .68rem; font-weight: 600; color: var(--texto-sec); text-transform: uppercase; letter-spacing: .04em; }
    .sp-tile .v { font-size: .98rem; font-weight: 700; color: var(--texto); margin-top: 1px; }

    /* ===== Datos en MAYÚSCULAS (solo visual; títulos y descripciones se quedan igual) ===== */
    .stTextInput input:not([type="password"]), .stTextArea textarea { text-transform: uppercase; }
    .stTextInput input::placeholder, .stTextArea textarea::placeholder { text-transform: none; }
    /* Las listas desplegables ya no van en mayúsculas (más legibles con listas largas). Para volver: agregar
       [data-baseweb="select"] div, [data-baseweb="select"] span, [data-baseweb="tag"] span, ul[role="listbox"] li { text-transform: uppercase; } */
    [data-testid="stMetricValue"] { text-transform: uppercase; }
    [data-testid="stSidebar"] .stTextInput input { text-transform: none !important; }

    /* Gráficas: en el celular, deslizar el dedo sobre ellas desplaza la página */
    .js-plotly-plot, .js-plotly-plot .plotly, .js-plotly-plot .plotly .main-svg, .js-plotly-plot .plotly .nsewdrag,
    .js-plotly-plot .plotly .draglayer { touch-action: pan-y !important; }

    /* Filtros: gris más oscuro para que se distingan */
    [data-testid="stMain"] [data-baseweb="select"] > div,
    section.main [data-baseweb="select"] > div {
        background-color: var(--filtro) !important;
        border: 1px solid var(--filtro-borde) !important;
    }
    [data-testid="stMain"] [data-testid="stSelectbox"] [role="group"], [data-testid="stMain"] [data-testid="stMultiSelect"] [role="group"],
    section.main [data-testid="stSelectbox"] [role="group"], section.main [data-testid="stMultiSelect"] [role="group"] {
        background-color: var(--filtro) !important;
        border: 1px solid var(--filtro-borde) !important;
    }
    [data-testid="stMain"] [data-baseweb="input"], [data-testid="stMain"] [data-baseweb="base-input"],
    [data-testid="stMain"] [data-baseweb="textarea"], section.main [data-baseweb="input"],
    section.main [data-baseweb="base-input"], section.main [data-baseweb="textarea"] {
        background-color: var(--filtro) !important;
        border-color: var(--filtro-borde) !important;
    }
    [data-testid="stMain"] input, [data-testid="stMain"] textarea, section.main input, section.main textarea {
        background-color: var(--filtro) !important;
        color: #111827 !important;
    }
    [data-testid="stMain"] [data-testid="stDateInputField"], section.main [data-testid="stDateInputField"] {
        background-color: var(--filtro) !important;
    }
    /* Selector de la solicitud a editar: azul oscuro traslúcido */
    [data-testid="stMain"] [class*="st-key-sel_solicitud_edit"] [data-baseweb="select"] > div,
    [data-testid="stMain"] [class*="st-key-sel_solicitud_edit"] [role="group"],
    section.main [class*="st-key-sel_solicitud_edit"] [data-baseweb="select"] > div,
    section.main [class*="st-key-sel_solicitud_edit"] [role="group"] {
        background-color: rgba(15, 38, 64, 0.16) !important;
        border: 1px solid rgba(15, 38, 64, 0.45) !important;
    }
    [data-testid="stMain"] [class*="st-key-sel_solicitud_edit"] input, section.main [class*="st-key-sel_solicitud_edit"] input {
        background-color: transparent !important;
        color: #0F2640 !important;
        font-weight: 600;
    }

    /* Desplegable de Filtros Globales en la barra lateral */
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background-color: #1F2937 !important;
        border: 1px solid #374151 !important;
        border-radius: 8px !important;
        margin-bottom: 12px !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary {
        background-color: var(--naranja-int) !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        border-radius: 7px !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
        background-color: #D94F00 !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p,
    [data-testid="stSidebar"] [data-testid="stExpander"] summary svg {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stExpanderDetails"] {
        background-color: #1F2937 !important;
        padding-top: 10px !important;
    }

    /* Desplegables: naranja claro (pastel) y gris para los que contienen tablas */
    [data-testid="stExpander"] { border: 1px solid #F3D3B0; overflow: hidden; }
    [data-testid="stExpander"] summary { background-color: #FFE6CC !important; color: #7C2D12 !important; font-weight: 600; }
    [data-testid="stExpander"] summary:hover { background-color: #FFDDB8 !important; }
    [data-testid="stExpander"]:has([data-testid="stDataFrame"]) { border-color: #C3C9D1; }
    [data-testid="stExpander"]:has([data-testid="stDataFrame"]) summary { background-color: #CBD0D8 !important; color: #1F2937 !important; }
    [data-testid="stExpander"]:has([data-testid="stDataFrame"]) summary:hover { background-color: #BFC5CE !important; }

    /* Encabezados de sección y tarjetas */
    .stMarkdown h3 { border-left: 5px solid var(--naranja); padding-left: 10px; }
    .kpi { box-shadow: 0 1px 4px rgba(17,24,39,.08); }

    /* Pasos de los formularios (colores para que se entienda de un vistazo) */
    .paso { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 1rem; color: var(--pc, #1F2937);
        margin: 8px 0 6px 0; padding: 6px 12px; border-radius: 10px; border-left: 5px solid var(--pc, #1F2937);
        background: rgba(17, 24, 39, 0.05); }
    @supports (background: color-mix(in srgb, red 10%, white)) {
        .paso { background: color-mix(in srgb, var(--pc, #1F2937) 11%, white); }
    }
    .paso .num { background: var(--pc, #1F2937); color: #FFFFFF; border-radius: 50%; width: 24px; height: 24px; flex: none;
        display: inline-flex; align-items: center; justify-content: center; font-size: .85rem; }

    /* Pie de la barra lateral siempre al fondo */
    [data-testid="stSidebarUserContent"] { padding-bottom: 1rem !important; }
    [data-testid="stSidebarContent"] { display: flex; flex-direction: column; min-height: 100vh; }
    [data-testid="stSidebarUserContent"] { flex: 1 1 auto; display: flex; flex-direction: column; }
    [data-testid="stSidebarUserContent"] > div { flex: 1 1 auto; display: flex; flex-direction: column; }
    [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { flex: 1 1 auto; }
    [data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.side-foot) { margin-top: auto; }

    /* Contenedores */
    [data-testid="stExpander"] { background: #FFFFFF; border: 1px solid var(--borde); border-radius: 8px; }
    [data-testid="stDataFrame"] { border: 1px solid var(--borde); border-radius: 8px; overflow: hidden; }

    /* ===== Mejoras de diseño: contraste, filtros claros, móvil, tarjetas ===== */
    :root { --naranja-btn: #D95F00; --naranja-btn-osc: #B84F00; --filtro: #FFFFFF; }
    div.stButton > button, div.stFormSubmitButton > button, div.stDownloadButton > button { background-color: var(--naranja-btn) !important; }
    div.stButton > button:hover, div.stFormSubmitButton > button:hover, div.stDownloadButton > button:hover { background-color: var(--naranja-btn-osc) !important; }
    [data-testid="stSidebar"] div.stButton > button, [data-testid="stSidebar"] div.stFormSubmitButton > button { background-color: var(--naranja-btn) !important; }
    [data-testid="stSidebar"] div.stButton > button:hover, [data-testid="stSidebar"] div.stFormSubmitButton > button:hover { background-color: var(--naranja-btn-osc) !important; }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary { background-color: var(--naranja-btn) !important; }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover { background-color: var(--naranja-btn-osc) !important; }
    .page-hero { background: linear-gradient(135deg, #B84F00 0%, #D95F00 55%, #E8700A 100%); }
    .page-hero p { color: #FFFFFF !important; }
    .page-hero .ph-crumb { font-size: .74rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: #FFE9D1; margin-bottom: 4px; }

    /* Filtros: campos blancos con borde gris y aro naranja al seleccionarlos */
    [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="textarea"] { border: 1px solid #9AA3AF !important; }
    [data-baseweb="select"] > div:focus-within, [data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within {
        border-color: var(--naranja-btn) !important; box-shadow: 0 0 0 3px rgba(217, 95, 0, 0.25) !important; }

    /* Estados vacíos */
    .estado-vacio { display: flex; align-items: center; gap: 14px; background: #FFFFFF; border: 1px dashed #C3C9D1;
        border-radius: 12px; padding: 18px 20px; margin: 8px 0 14px 0; color: #4B5563; }
    .estado-vacio .ev-ic { width: 44px; height: 44px; border-radius: 50%; background: #FFE6CC; color: #D95F00;
        display: flex; align-items: center; justify-content: center; flex: none; }
    .estado-vacio .ev-tx { font-size: .98rem; line-height: 1.4; }

    /* Bienvenida (usuarios generales) y acceso en la barra lateral */
    .bienvenida { display: flex; gap: 16px; align-items: center; background: #FFFFFF; border: 1px solid var(--borde);
        border-left: 5px solid var(--naranja-btn); border-radius: 12px; padding: 14px 18px; margin-bottom: 14px;
        box-shadow: 0 1px 4px rgba(17, 24, 39, 0.08); }
    .bienvenida .ic { width: 46px; height: 46px; border-radius: 50%; background: #FFE6CC; color: #D95F00;
        display: flex; align-items: center; justify-content: center; flex: none; }
    .bienvenida .t { font-weight: 700; font-size: 1.05rem; color: var(--tinta); }
    .bienvenida .s { color: var(--texto-sec); font-size: .9rem; line-height: 1.4; }
    .acceso-card { display: flex; align-items: center; justify-content: center; gap: 8px; font-weight: 700; color: #FFFFFF;
        background: rgba(255, 255, 255, 0.10); border: 1px solid rgba(255, 138, 0, 0.6); border-radius: 8px;
        padding: 8px 12px; margin-bottom: 8px; }

    /* Vista de chofer: saludo, tarjetas grandes y sin menú de una sola opción */
    [class*="st-key-nav_chofer"] { display: none; }
    .chofer-hola { display: flex; gap: 14px; align-items: center; background: linear-gradient(135deg, #111827, #1F2937);
        color: #FFFFFF; border-radius: 14px; padding: 16px 20px; margin-bottom: 12px; border-bottom: 3px solid #FF7F00; }
    .chofer-hola .ic { width: 48px; height: 48px; border-radius: 50%; background: #D95F00; color: #FFFFFF;
        display: flex; align-items: center; justify-content: center; flex: none; }
    .chofer-hola .hi { font-size: 1.25rem; font-weight: 700; }
    .chofer-hola .sb { font-size: .9rem; color: #D1D5DB; line-height: 1.35; }
    .sol-card { background: #FFFFFF; border: 1px solid var(--borde); border-left: 6px solid var(--sc, #9CA3AF);
        border-radius: 12px; padding: 14px 16px; margin-bottom: 10px; box-shadow: 0 1px 4px rgba(17, 24, 39, 0.08); }
    .sol-card .hd { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
    .sol-card .cl { font-weight: 700; font-size: 1.05rem; color: var(--tinta); text-transform: uppercase; }
    .sol-card .st { font-size: .72rem; font-weight: 700; padding: 3px 10px; border-radius: 999px; background: var(--sb);
        color: var(--sc); text-transform: uppercase; white-space: nowrap; }
    .sol-card .gr { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 14px; margin-top: 10px; }
    .sol-card .k { font-size: .66rem; font-weight: 600; color: var(--texto-sec); text-transform: uppercase; letter-spacing: .04em; }
    .sol-card .v { font-size: .95rem; font-weight: 600; color: var(--texto); text-transform: uppercase; word-break: break-word; }
    .sol-card .mo { margin-top: 10px; font-size: .88rem; color: #374151; background: #F5F7FA; border-radius: 8px; padding: 8px 10px; }


    /* Filtros de Canal: mismo color pastel que el desplegable "Filtros Avanzados y Búsqueda Rápida" (no aplica al filtro del Dashboard) */
    [data-testid="stMain"] [class*="st-key-filtro_canal"] [data-baseweb="select"] > div,
    [data-testid="stMain"] [class*="st-key-filtro_canal"] [role="group"],
    [data-testid="stMain"] [class*="st-key-nt_canal"] [data-baseweb="select"] > div,
    [data-testid="stMain"] [class*="st-key-nt_canal"] [role="group"] {
        background-color: #FFE6CC !important; border: 1px solid #F3D3B0 !important; }
    [data-testid="stMain"] [class*="st-key-filtro_canal"] [data-baseweb="select"] > div:hover,
    [data-testid="stMain"] [class*="st-key-nt_canal"] [data-baseweb="select"] > div:hover { background-color: #FFDDB8 !important; }
    [data-testid="stMain"] [class*="st-key-filtro_canal"] input, [data-testid="stMain"] [class*="st-key-nt_canal"] input {
        background-color: transparent !important; color: #7C2D12 !important; font-weight: 600; }
    [data-testid="stMain"] [class*="st-key-filtro_canal"] [data-baseweb="select"] div,
    [data-testid="stMain"] [class*="st-key-nt_canal"] [data-baseweb="select"] div { color: #7C2D12; }
    [data-testid="stMain"] [class*="st-key-filtro_canal"] [data-baseweb="select"] svg,
    [data-testid="stMain"] [class*="st-key-nt_canal"] [data-baseweb="select"] svg { fill: #7C2D12; color: #7C2D12; }


    /* Ranking de la catorcena (Rendimiento de Choferes) */
    .rk-wrap { overflow-x: auto; border: 1px solid var(--borde); border-radius: 8px; background: #FFFFFF; margin-bottom: 8px; }
    .rk-tbl { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
    .rk-tbl th { background: #F3F4F6; color: #374151; text-align: left; padding: 8px 10px; white-space: nowrap;
        border-bottom: 1px solid var(--borde); font-size: 0.76rem; font-weight: 700; }
    .rk-tbl td { padding: 7px 10px; border-bottom: 1px solid #F0F1F3; white-space: nowrap; text-transform: uppercase; vertical-align: middle; }
    .rk-bar { position: relative; min-width: 112px; height: 22px; background: #E5E7EB; border-radius: 6px; overflow: hidden; }
    .rk-fill { position: absolute; left: 0; top: 0; bottom: 0; }
    .rk-bar span { position: relative; z-index: 1; display: block; text-align: center; font-weight: 700; font-size: 0.8rem; line-height: 22px; color: #1F2937; }
    .rk-bar.rk-bad span { color: #FFFFFF; }
    .rk-over { color: #B91C1C; font-size: 0.68rem; font-weight: 700; margin-top: 2px; text-transform: none; }


    /* Entorno de prueba (secret: entorno = "prueba") */
    .entorno-prueba { background: #6D28D9; color: #FFFFFF; border-radius: 8px; padding: 8px 10px; text-align: center;
        font-weight: 800; letter-spacing: 0.06em; margin-bottom: 8px; }
    .entorno-prueba span { display: block; font-weight: 500; font-size: 0.72rem; letter-spacing: 0; }
    .franja-prueba { background: #6D28D9; color: #FFFFFF; text-align: center; padding: 6px 10px; border-radius: 8px;
        font-weight: 700; font-size: 0.85rem; margin-bottom: 10px; }


    /* Celular: tarjetas en dos columnas, tablas compactas y primera columna fija al desplazar */
    @media (max-width: 640px) {
        [data-testid="stHorizontalBlock"]:has(.kpi, .neon-kpi) { flex-wrap: wrap; gap: 0.5rem; }
        [data-testid="stHorizontalBlock"]:has(.kpi, .neon-kpi) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has(.kpi, .neon-kpi) > [data-testid="column"] {
            flex: 1 1 calc(50% - 0.5rem) !important; min-width: calc(50% - 0.5rem) !important; width: auto !important; }
        [data-testid="stHorizontalBlock"]:has(.kpi, .neon-kpi) > [data-testid="stColumn"]:last-child:nth-child(odd),
        [data-testid="stHorizontalBlock"]:has(.kpi, .neon-kpi) > [data-testid="column"]:last-child:nth-child(odd) { flex-basis: 100% !important; }
        .kpi, .neon-kpi { padding: 12px 12px !important; }
        .kpi .val, .neon-kpi .val { font-size: 1.45rem !important; }
        .neon-tbl td, .neon-tbl th, .rk-tbl td, .rk-tbl th { padding: 6px 7px; font-size: 0.78rem; }
        .rk-tbl th:nth-child(2), .rk-tbl td:nth-child(2) { position: sticky; left: 0; background: #FFFFFF; z-index: 2; box-shadow: 2px 0 0 #E5E7EB; }
        .neon-tbl th:first-child, .neon-tbl td:first-child { position: sticky; left: 0; z-index: 2; background: #0B0F19; box-shadow: 2px 0 0 #1F2937; }
        .neon-tbl thead th:first-child { background: #1B1030; }
        .neon-tbl tbody tr:nth-child(even) td:first-child { background: #0F1424; }
        .page-hero .ph-date.old { background: rgba(127, 29, 29, 0.55); }
    }
    .page-hero .ph-date.old { background: rgba(127, 29, 29, 0.55); border: 1px solid #FCA5A5; }


    /* Barra lateral: mensajes legibles y botón del "ojito" de la contraseña bien visible */
    .alerta-lateral { padding: 9px 12px; border-radius: 8px; font-size: 0.88rem; font-weight: 600; line-height: 1.35; margin: 6px 0; }
    [data-testid="stSidebar"] [data-testid="stAlert"] { background: #FFF7ED !important; border: 1px solid #FDBA74 !important; }
    [data-testid="stSidebar"] [data-testid="stAlert"] *, [data-testid="stSidebar"] [data-testid="stAlert"] p,
    [data-testid="stSidebar"] [data-testid="stAlert"] span { color: #1F2937 !important; background: transparent !important; }
    [data-testid="stSidebar"] [data-baseweb="input"] button,
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] button,
    [data-testid="stSidebar"] button[aria-label*="assword"],
    [data-testid="stSidebar"] button[title*="assword"] {
        background: #FFE6CC !important; border: 1px solid #F3D3B0 !important; border-radius: 6px !important;
        min-width: 36px !important; min-height: 36px !important; margin: 2px !important; opacity: 1 !important; }
    [data-testid="stSidebar"] [data-baseweb="input"] button *,
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] button *,
    [data-testid="stSidebar"] button[aria-label*="assword"] *,
    [data-testid="stSidebar"] button[title*="assword"] * { color: #7C2D12 !important; opacity: 1 !important; }
    [data-testid="stSidebar"] [data-baseweb="input"] button svg,
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] button svg { width: 20px !important; height: 20px !important; }

    /* Celular: banners compactos y botones fáciles de tocar */
    @media (max-width: 640px) {
        .page-hero { padding: 16px 18px; border-radius: 12px; flex-direction: column; align-items: flex-start; gap: 10px; }
        .page-hero:before, .page-hero:after { display: none; }
        .page-hero h2 { font-size: 1.25rem; }
        .page-hero p { font-size: .88rem; }
        .page-hero .ph-ic { width: 38px; height: 38px; }
        .page-hero .ph-date { font-size: .78rem; }
        div.stButton > button, div.stFormSubmitButton > button, div.stDownloadButton > button { min-height: 48px; font-size: 1rem; }
        [data-baseweb="select"] > div { min-height: 46px; }
        .bienvenida, .chofer-hola { padding: 12px 14px; }
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Paleta y utilidades de diseño (colores consistentes en tablas y gráficas)
# ---------------------------------------------------------------------------
UMBRAL_ALERTA_DIAS = 40
UBICACIONES_SIN_ESTADIA = ['Uso Interno', 'En proceso de Baja', 'Asignado a Cliente']
LIMITE_HORAS_EXTRAS = 12   # límite permitido de horas extras por catorcena
FUENTE_GRAFICAS = "Source Sans 3, Segoe UI, Roboto, Arial, sans-serif"

COLOR_UBICACION = {
    "En almacén de Comodatos": "#2E7D5B",
    "En almacén de Publicidad": "#5FA98A",
    "En patios": "#D69E2E",
    "En taller": "#EA7A1A",
    "En proceso de Baja": "#C53030",
    "Uso Interno": "#3B6FA8",
    "Asignado a Cliente": "#7FA3CF",
}
# Paleta del mapa de saturación (treemap): tonos sobrios que combinan con el naranja y el azul de la app
COLORES_TREEMAP = {
    "En almacén de Comodatos": "#1F2937",
    "En almacén de Publicidad": "#6B7280",
    "En patios": "#D97706",
    "En taller": "#EA580C",
    "En proceso de Baja": "#9F1239",
    "Uso Interno": "#7C2D12",
    "Asignado a Cliente": "#4D7C0F",
    "Sin dato": "#A8A29E",
}

def _aclarar_hex(color, factor):
    """Mezcla un color hexadecimal con blanco (factor 0 = igual, 1 = blanco)."""
    c = color.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02X%02X%02X" % tuple(int(v + (255 - v) * factor) for v in (r, g, b))

COLOR_ESTATUS = {
    "Nuevo": "#16A34A",
    "Reparado": "#0F766E",
    "Para Reparar": "#DC2626",
    "Para Baja": "#7F1D1D",
    "En Uso": "#3B6FA8",
}


def render_kpi(etiqueta, valor, apoyo="", color="#1F2937", tendencia="", tipo_tendencia="neu"):
    """Tarjeta KPI ejecutiva: etiqueta, valor, apoyo y badge opcional de tendencia."""
    if isinstance(valor, (int, float)):
        valor = f"{int(valor):,}"
    sub = f'<div class="sub">{apoyo}</div>' if apoyo else ""
    tr = f'<div class="trend {tipo_tendencia}">{tendencia}</div>' if tendencia else ""
    st.markdown(
        f'<div class="kpi" style="--c:{color};"><div class="lbl">{etiqueta}</div>'
        f'<div class="val">{valor}</div>{sub}{tr}</div>',
        unsafe_allow_html=True
    )


_ICONOS_SVG = {
    "equipos": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "estadia": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "ajustes": '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/>',
    "calendario": '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
    "especificaciones": '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/>',
    "inventario": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
    "solicitudes": '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    "levantamientos": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    "entrada": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
    "salida": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
    "editar": '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>',
    "historial": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
    "exportar": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M8 13h2"/><path d="M14 13h2"/><path d="M8 17h2"/><path d="M14 17h2"/>',
    "puerta": '<path d="M5 21V4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17"/><path d="M3 21h18"/><circle cx="15" cy="12" r=".6" fill="currentColor"/>',
    "paquete": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "regla": '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2"/><path d="m11.5 9.5 2-2"/><path d="m8.5 6.5 2-2"/><path d="m17.5 15.5 2-2"/>',
    "etiqueta": '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/>',
    "rayo": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "choferes": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "taller": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "imagen": '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
    "usuario": '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
    "bandeja": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "alerta": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
}

def svg_icono(nombre, px=16, trazo=1.75):
    """Ícono de línea fina (SVG integrado) que toma el color del texto que lo rodea."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="{trazo}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'{_ICONOS_SVG[nombre]}</svg>')

def titulo_paso(num, texto, color="#1F2937"):
    """Encabezado numerado y con color para separar las partes de un formulario."""
    st.markdown(f'<div class="paso" style="--pc:{color};"><span class="num">{num}</span>{texto}</div>', unsafe_allow_html=True)

def config_barras(df, columnas, formato="%d", maximo=None):
    """Columnas numéricas con barra de progreso (mismo estilo que Promedio de días en Estadía)."""
    cfg = {}
    if df is None or len(df) == 0:
        return cfg
    cols_ok = [c for c in columnas if c in df.columns]
    if not cols_ok:
        return cfg
    tope = float(maximo) if maximo else float(max(1, pd.to_numeric(df[cols_ok].stack(), errors="coerce").max()))
    for c in cols_ok:
        cfg[c] = st.column_config.ProgressColumn(c, format=formato, min_value=0, max_value=tope)
    return cfg

def tabla_ranking_html(resumen, columnas, limite):
    """Ranking de la catorcena. Horas extras: barra con tope en el límite; si se pasa, barra roja y cuántas horas de más."""
    cabeza = "".join(f"<th>{_html.escape(str(c))}</th>" for c in columnas)
    max_c, min_c = resumen['Completadas'].max(), resumen['Completadas'].min()
    filas = []
    for _, r in resumen.iterrows():
        tds = []
        for c in columnas:
            v = r[c]
            if c == 'Completadas':
                est = ""
                if max_c != min_c:
                    if v == max_c:
                        est = ' style="background:#dcfce7;color:#166534;font-weight:700;"'
                    elif v == min_c:
                        est = ' style="background:#fee2e2;color:#991b1b;font-weight:700;"'
                tds.append(f"<td{est}>{int(v)}</td>")
            elif c == '% Cumplimiento':
                pct = max(0.0, min(float(v), 100.0))
                tds.append(f'<td><div class="rk-bar"><div class="rk-fill" style="width:{pct:.1f}%;background:#FFB066"></div>'
                           f'<span>{float(v):.1f}%</span></div></td>')
            elif c == 'Horas extras':
                h = float(v)
                sobre = h > limite
                pct = 100.0 if sobre else max(0.0, min(h / limite * 100, 100.0))
                color = "#E5383B" if sobre else "#FFB066"
                extra = f'<div class="rk-over">+{h - limite:g} sobre el límite</div>' if sobre else ""
                tds.append(f'<td><div class="rk-bar{" rk-bad" if sobre else ""}"><div class="rk-fill" style="width:{pct:.1f}%;background:{color}"></div>'
                           f'<span>{h:g} h</span></div>{extra}</td>')
            elif c == 'Promedio por día':
                tds.append(f"<td>{float(v):.1f}</td>")
            elif c == 'Variación':
                n = int(v)
                if n:
                    tds.append(f'<td style="color:{"#166534" if n > 0 else "#991b1b"};font-weight:700;">{n:+d}</td>')
                else:
                    tds.append("<td>0</td>")
            elif c == 'Chofer':
                tds.append(f"<td>{_html.escape(str(v))}</td>")
            else:
                tds.append(f"<td>{int(v)}</td>")
        filas.append("<tr>" + "".join(tds) + "</tr>")
    st.markdown(f'<div class="rk-wrap"><table class="rk-tbl"><thead><tr>{cabeza}</tr></thead><tbody>{"".join(filas)}</tbody></table></div>',
                unsafe_allow_html=True)


# ---- Nombres de jefes de venta: una sola grafía por persona ----
def _limpiar_nombre(v):
    t = re.sub(r"\s+", " ", str(v)).strip()
    return "" if t.lower() in ("nan", "none", "nat") else t

def _norm_nombre(v):
    """Clave para comparar nombres sin importar mayúsculas, acentos, puntos ni espacios de más."""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(v))
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).casefold()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()

def _canon_jefes(*series):
    """{clave: nombre} con la mejor grafía de cada persona: con mayúsculas/minúsculas normales, la más frecuente y con acentos."""
    from collections import Counter
    cont = {}
    for ser in series:
        for v, veces in ser.fillna("").astype(str).value_counts().items():
            n = _limpiar_nombre(v)
            if n:
                cont.setdefault(_norm_nombre(n), Counter())[n] += int(veces)

    def _orden(kv):
        nom, veces = kv
        mixto = nom != nom.upper() and nom != nom.lower()          # prefiere «Juan Pérez» sobre «JUAN PEREZ» o «juan perez»
        return (-mixto, -veces, -int(any(ord(ch) > 127 for ch in nom)), -len(nom), nom)
    return {k: sorted(c.items(), key=_orden)[0][0] for k, c in cont.items()}

def _aplicar_mapa_nombres(ser, mapa):
    """Cambia cada valor distinto una sola vez y lo reparte a todas las filas."""
    vals = ser.fillna("").astype(str)
    distintos = {v: (mapa.get(_norm_nombre(v), _limpiar_nombre(v)) if _limpiar_nombre(v) else "") for v in vals.unique()}
    return vals.map(distintos)

def unificar_jefes_serie(ser):
    """Junta las variantes que solo cambian en mayúsculas, acentos o espacios (p. ej. «juan  perez» y «Juan Pérez»)."""
    return _aplicar_mapa_nombres(ser, _canon_jefes(ser))

def unificar_rutas_serie(ser):
    """Igual que con los jefes, pero si el nombre coincide con un chofer autorizado se usa su nombre exacto."""
    mapa = _canon_jefes(ser)
    for chofer in CHOFERES_AUTORIZADOS:
        mapa[_norm_nombre(chofer)] = chofer
    return _aplicar_mapa_nombres(ser, mapa)

def catalogo_jefes(campo="Jefe_de_Venta"):
    series = []
    for cargar in (cargar_solicitudes, cargar_levantamientos):
        try:
            df_c = cargar()
            if campo in df_c.columns:
                series.append(df_c[campo])
        except Exception:
            pass
    return sorted(_canon_jefes(*series).values(), key=_norm_nombre)

def jefes_parecidos(nombre, catalogo):
    """Nombres del catálogo que podrían ser la misma persona (apellido de más o de menos, orden distinto, errores de ortografía)."""
    import difflib
    n = _norm_nombre(nombre)
    tn = set(n.split())
    res = []
    for e in catalogo:
        ne = _norm_nombre(e)
        if ne == n or not ne or not n:
            continue
        te = set(ne.split())
        if tn <= te or te <= tn:
            res.append(e)
            continue
        sm = difflib.SequenceMatcher(None, n, ne)
        if sm.real_quick_ratio() >= 0.84 and sm.quick_ratio() >= 0.84 and sm.ratio() >= 0.84:
            res.append(e)
    return res

def selector_ruta(etiqueta, key, valor_actual=""):
    """Solo choferes autorizados (nombre exacto), para que el ranking no se divida por errores de escritura."""
    choferes = sorted(CHOFERES_AUTORIZADOS.keys(), key=_norm_nombre)
    actual = _limpiar_nombre(valor_actual)
    opciones, idx = list(choferes), None
    if actual:
        existente = next((c for c in choferes if _norm_nombre(c) == _norm_nombre(actual)), None)
        if existente:
            idx = opciones.index(existente)
        else:   # valor anterior que no está en la lista: se conserva hasta que lo cambien
            opciones, idx = [actual] + opciones, 0
    if not opciones:
        return _limpiar_nombre(st.text_input(etiqueta, value=actual, key=key))
    return _limpiar_nombre(st.selectbox(etiqueta, opciones, index=idx, key=key, placeholder="Elige un chofer") or "")

def selector_jefe(etiqueta, key, valor_actual="", campo="Jefe_de_Venta"):
    """Lista de nombres ya registrados (con búsqueda al escribir). Si es nuevo, se escribe y queda agregado."""
    cat = catalogo_jefes(campo)
    actual = _limpiar_nombre(valor_actual)
    opciones, idx = list(cat), None
    if actual:
        existente = next((e for e in cat if _norm_nombre(e) == _norm_nombre(actual)), None)
        if existente:
            idx = opciones.index(existente)
        else:
            opciones, idx = [actual] + opciones, 0
    try:
        return _limpiar_nombre(st.selectbox(etiqueta, opciones, index=idx, key=key, accept_new_options=True,
                                            placeholder="Elige de la lista o escribe un nombre nuevo") or "")
    except TypeError:   # versión de Streamlit sin accept_new_options
        return _limpiar_nombre(st.text_input(etiqueta, value=actual, key=key))

def resolver_jefe(valor, form_key, bloquear=True, campo="Jefe_de_Venta"):
    """(nombre_final, aviso). Si ya existe con otra escritura se usa la grafía registrada; si se parece a otro,
    pide confirmar guardando de nuevo."""
    nombre = _limpiar_nombre(valor)
    if not nombre:
        return "", None
    cat = catalogo_jefes(campo)
    for e in cat:
        if _norm_nombre(e) == _norm_nombre(nombre):
            return e, None
    parecidos = jefes_parecidos(nombre, cat)
    clave = f"_jefe_conf_{form_key}"
    if bloquear and parecidos and st.session_state.get(clave) != _norm_nombre(nombre):
        st.session_state[clave] = _norm_nombre(nombre)
        return None, (f"«{nombre}» se parece a: {', '.join(parecidos[:4])}. Si es la misma persona, elígela en la lista del campo. "
                      f"Si es otra persona, presiona Guardar de nuevo para confirmarlo.")
    return nombre, None

def pendientes_sin_asignar(df_sol):
    """Entregas pendientes que todavía no tienen serie asignada (base de Necesidades de Taller)."""
    if df_sol is None or df_sol.empty:
        return pd.DataFrame(columns=COLUMNAS_SOLICITUDES)
    p = df_sol[df_sol['Status'].astype(str).str.strip().str.lower() == 'pendiente'].copy()
    p = p[p['Movimiento'].astype(str).str.strip() == "Entrega"]
    sin_serie = ~p['Serie'].fillna("").astype(str).str.strip().replace("nan", "").ne("")
    p = p[sin_serie].copy()
    p['Equipo'] = p['Equipo'].fillna("").astype(str).str.strip().replace("", "Sin equipo")
    p['Modelo'] = p['Modelo'].fillna("").astype(str).str.strip().replace("", "Sin modelo")
    p['Año_Solicitado'] = p['Año_Solicitado'].fillna("").astype(str).str.strip().replace("", "Sin especificar")
    return p

def calcular_necesidad_taller(pend, inv, canal="Todos"):
    """Pendientes por modelo y año solicitado contra lo disponible y lo que está Para Reparar. Devuelve (tabla, inventario considerado, máscaras de disponibles y por reparar)."""
    inv_nt = inv[inv['Canal'] != "Cedis"].copy() if not inv.empty else pd.DataFrame(columns=ESQUEMA_COLUMNAS)
    if canal != "Todos" and not inv_nt.empty:
        inv_nt = inv_nt[inv_nt['Canal'] == canal]
    disp_mr, disp_m, rep_mr, rep_m = {}, {}, {}, {}
    es_disp = es_rep = None
    if not inv_nt.empty:
        inv_nt['_m'] = inv_nt['Modelo'].astype(str).str.strip().str.upper()
        inv_nt['_r'] = inv_nt['Año'].map(rango_anio_solicitado)
        est_nt = inv_nt['Estatus'].astype(str).str.strip().str.lower()
        es_disp = inv_nt['Ubicación'].isin(["En almacén de Comodatos", "En almacén de Publicidad", "En patios"]) & est_nt.isin(["nuevo", "reparado"])
        es_rep = est_nt == "para reparar"
        disp_mr = inv_nt[es_disp].groupby(['_m', '_r']).size().to_dict()
        disp_m = inv_nt[es_disp].groupby('_m').size().to_dict()
        rep_mr = inv_nt[es_rep].groupby(['_m', '_r']).size().to_dict()
        rep_m = inv_nt[es_rep].groupby('_m').size().to_dict()

    necesidad = pend.groupby(['Equipo', 'Modelo', 'Año_Solicitado']).size().reset_index(name='Pendientes')
    def _existencia(fila, por_mr, por_m):
        m_ = str(fila['Modelo']).strip().upper()
        if fila['Año_Solicitado'] in RANGOS_ANIO_SOLICITADO and str(fila['Equipo']).lower().startswith("enfriador"):
            return por_mr.get((m_, fila['Año_Solicitado']), 0)
        return por_m.get(m_, 0)
    necesidad['Disponibles'] = necesidad.apply(lambda r: _existencia(r, disp_mr, disp_m), axis=1)
    necesidad['Faltante'] = (necesidad['Pendientes'] - necesidad['Disponibles']).clip(lower=0)
    necesidad['Para Reparar'] = necesidad.apply(lambda r: _existencia(r, rep_mr, rep_m), axis=1)
    necesidad['A reparar (sugerido)'] = necesidad[['Faltante', 'Para Reparar']].min(axis=1)
    _orden_r = {r: i for i, r in enumerate(RANGOS_ANIO_SOLICITADO)}
    necesidad['_orden'] = necesidad['Año_Solicitado'].map(lambda r: _orden_r.get(r, 99))
    necesidad = necesidad.sort_values(['Modelo', '_orden', 'Equipo']).drop(columns='_orden').reset_index(drop=True)
    necesidad = necesidad.rename(columns={'Año_Solicitado': 'Año solicitado'})
    return necesidad, inv_nt, es_disp, es_rep

def aviso_series_pendientes(df_sol, series):
    """Texto de aviso si alguna serie ya tiene una solicitud pendiente (evita duplicarla), o None."""
    if df_sol is None or df_sol.empty:
        return None
    pend = df_sol[df_sol['Status'].astype(str).str.strip().str.lower() == 'pendiente']
    avisos = []
    for ser in series:
        clave = _limpiar_nombre(ser).casefold()
        if not clave:
            continue
        coincide = pend[pend['Serie'].astype(str).map(lambda v: _limpiar_nombre(v).casefold()) == clave]
        if not coincide.empty:
            r = coincide.iloc[0]
            avisos.append(f"la serie {ser} ya tiene una solicitud pendiente ({r.get('Movimiento', '')} · CUC {r.get('CUC', '')} · {r.get('Cliente', '')})")
    return ("Atención: " + "; ".join(avisos) + ".") if avisos else None

def alerta_lateral(tipo, texto, barra=False):
    """Mensaje de la barra lateral con colores propios (texto oscuro sobre fondo claro) para que siempre se lea."""
    fondo, color, borde = {"error": ("#FEE2E2", "#7F1D1D", "#F87171"), "ok": ("#DCFCE7", "#14532D", "#4ADE80"),
                           "aviso": ("#FEF3C7", "#78350F", "#FBBF24")}.get(tipo, ("#FEF3C7", "#78350F", "#FBBF24"))
    html = (f'<div class="alerta-lateral" style="background:{fondo} !important;color:{color} !important;border:1px solid {borde};">'
            f'{_html.escape(str(texto))}</div>')
    (st.sidebar if barra else st).markdown(html, unsafe_allow_html=True)


def render_banner(icono, titulo, subtitulo=""):
    """Banner naranja de encabezado de cada apartado, con la fecha de la información a la derecha."""
    sub = f"<p>{subtitulo}</p>" if subtitulo else ""
    _txt_act, _viejo_act = texto_actualizacion()
    ruta = ""
    if st.session_state.get('autenticado') or st.session_state.get('es_gerente'):
        _cat, _sec = st.session_state.get('nav_categoria'), st.session_state.get('nav_seccion')
        if _cat and _sec:
            ruta = f'<div class="ph-crumb">{_html.escape(str(_cat))} › {_html.escape(str(_sec))}</div>'
    st.markdown(
        f'<div class="page-hero"><div class="ph-left"><div class="ph-ic">{svg_icono(icono, 24)}</div>'
        f'<div class="ph-txt">{ruta}<h2>{titulo}</h2>{sub}</div></div>'
        f'<div class="ph-date{" old" if _viejo_act else ""}">{svg_icono("calendario", 14)}{_txt_act}</div></div>',
        unsafe_allow_html=True
    )


def estado_vacio(mensaje, icono="bandeja"):
    """Tarjeta de 'sin datos' con icono (reemplaza los avisos azules simples)."""
    st.markdown(
        f'<div class="estado-vacio"><div class="ev-ic">{svg_icono(icono, 22)}</div>'
        f'<div class="ev-tx">{_html.escape(str(mensaje))}</div></div>',
        unsafe_allow_html=True
    )


def _color_status_tarjeta(status):
    v = str(status).strip().lower()
    if v == 'pendiente':
        return "#B45309", "#FEF3C7"
    if v in ('entregado', 'levantado', 'realizado', 'transferido'):
        return "#047857", "#D1FAE5"
    if v == 'cancelado':
        return "#B91C1C", "#FEE2E2"
    return "#4B5563", "#E5E7EB"


def tarjetas_solicitudes(df):
    """Solicitudes del día como tarjetas grandes (vista de chofer en celular)."""
    for _, r in df.iterrows():
        def g(c):
            v = r.get(c, "")
            v = "" if pd.isna(v) else str(v).strip()
            return _html.escape(v) if v and v.lower() != "nan" else "—"
        color, fondo = _color_status_tarjeta(r.get('Status', ''))
        motivo = g('Motivo / Comentarios')
        bloque_motivo = f'<div class="mo">{motivo}</div>' if motivo != "—" else ""
        st.markdown(
            f'<div class="sol-card" style="--sc:{color};--sb:{fondo};">'
            f'<div class="hd"><div class="cl">{g("Cliente")}</div><div class="st">{g("Status")}</div></div>'
            f'<div class="gr">'
            f'<div><div class="k">CUC</div><div class="v">{g("CUC")}</div></div>'
            f'<div><div class="k">Movimiento</div><div class="v">{g("Movimiento")}</div></div>'
            f'<div><div class="k">Modelo</div><div class="v">{g("Modelo")}</div></div>'
            f'<div><div class="k">Serie</div><div class="v">{g("Serie")}</div></div>'
            f'<div><div class="k">Canal</div><div class="v">{g("Canal")}</div></div>'
            f'<div><div class="k">Año</div><div class="v">{g("Año")}</div></div>'
            f'</div>{bloque_motivo}</div>',
            unsafe_allow_html=True
        )


try:
    from pandas.io.formats.style import Styler as _Styler
except Exception:  # sin jinja2 no hay Styler
    _Styler = None

def _mayus_valor(v):
    if isinstance(v, str):
        return v.upper()
    try:
        if pd.isna(v):
            return ""   # los vacíos se ven en blanco, no como "None"
    except (TypeError, ValueError):
        pass
    return v

def mayus(obj):
    """Devuelve la tabla (DataFrame o Styler) con sus textos en MAYÚSCULAS, solo para mostrarla.
    No modifica los datos guardados ni los encabezados de columna."""
    try:
        if _Styler is not None and isinstance(obj, _Styler):
            cols = [c for c in obj.data.columns
                    if obj.data[c].dtype == object or pd.api.types.is_string_dtype(obj.data[c])]
            return obj.format(_mayus_valor, subset=cols) if cols else obj
        if isinstance(obj, pd.DataFrame):
            d = obj.copy()
            for c in d.columns:
                if d[c].dtype == object or pd.api.types.is_string_dtype(d[c]):
                    d[c] = d[c].map(_mayus_valor)
            return d
    except Exception:
        pass
    return obj

LIMITE_FILAS_CON_COLOR = 5000
_contador_tablas = {"n": 0}

def mostrar_grafica(fig, **kwargs):
    """Muestra una gráfica sin zoom ni arrastre: así, al deslizar el dedo sobre ella en el celular, la página sigue
    desplazándose. Se conservan las etiquetas al tocar y el botón para descargar la imagen."""
    try:
        fig.update_layout(dragmode=False)
    except Exception:
        pass
    kwargs.setdefault("config", {
        "scrollZoom": False, "doubleClick": False, "displaylogo": False,
        "modeBarButtonsToRemove": ["zoom2d", "pan2d", "select2d", "lasso2d", "zoomIn2d", "zoomOut2d", "autoScale2d", "resetScale2d"],
    })
    return st.plotly_chart(fig, **kwargs)

def mostrar_tabla(data, *args, **kwargs):
    # Pintar de colores miles de filas hace lento el navegador: las tablas muy grandes se muestran por páginas
    if _Styler is not None and isinstance(data, _Styler) and len(data.data) > LIMITE_FILAS_CON_COLOR:
        _contador_tablas["n"] += 1
        total = len(data.data)
        paginas = -(-total // LIMITE_FILAS_CON_COLOR)
        p1, p2 = st.columns([1, 3])
        with p1:
            pagina = st.number_input(f"Página (de {paginas})", min_value=1, max_value=paginas, value=1, step=1,
                                     key=f"pag_tabla_{_contador_tablas['n']}")
        with p2:
            st.caption(f"Tabla grande: {total:,} filas. Se muestran {LIMITE_FILAS_CON_COLOR:,} por página para que cargue rápido y conserve los colores.")
        ini = (pagina - 1) * LIMITE_FILAS_CON_COLOR
        data = data.data.iloc[ini:ini + LIMITE_FILAS_CON_COLOR].style.use(data.export())
    return st.dataframe(mayus(data), *args, **kwargs)

def _fig_minusculas(fig, atributos=("x", "y", "labels")):
    """Pone en minúsculas las etiquetas de datos de una gráfica (la información de los modelos se deja en mayúsculas)."""
    for tr in fig.data:
        for a in atributos:
            vals = getattr(tr, a, None)
            if vals is not None and len(vals) and all(isinstance(v, str) for v in vals):
                setattr(tr, a, [v.lower() for v in vals])
    return fig

def _fig_mayus(fig, atributos=("x", "y", "labels")):
    """Pone en MAYÚSCULAS las etiquetas de datos de una gráfica (categorías, modelos, ubicaciones)."""
    for tr in fig.data:
        for a in atributos:
            vals = getattr(tr, a, None)
            if vals is not None and len(vals) and all(isinstance(v, str) for v in vals):
                setattr(tr, a, [v.upper() for v in vals])
    return fig


def porcentaje_texto(parte, total, sufijo="del total"):
    return f"{parte / total * 100:.1f}% {sufijo}" if total else ""


ICONOS_MENU = {
    "Dashboard Ejecutivo": ":material/dashboard:",
    "Rendimiento de Choferes": ":material/speed:",
    "Estadía": ":material/schedule:",
    "Equipos Disponibles": ":material/inventory_2:",
    "Solicitudes Diarias": ":material/today:",
    "Necesidades de Taller": ":material/build:",
    "Inventario General": ":material/warehouse:",
    "Solicitudes": ":material/assignment:",
    "Levantamientos": ":material/fact_check:",
    "Registrar Entrada": ":material/move_to_inbox:",
    "Registrar Salida": ":material/outbox:",
    "Editar / Eliminar": ":material/edit:",
    "Catálogo de Equipos": ":material/menu_book:",
    "Historial de Movimientos": ":material/history:",
    "Exportar a Excel": ":material/download:",
    "Configuración": ":material/tune:",
}

def _etiqueta_menu(opcion):
    """Texto de la opción de menú con su icono Material, solo para mostrar (el valor interno no cambia)."""
    base = re.sub(r'^[^\w]+', '', str(opcion)).strip()
    ic = ICONOS_MENU.get(base)
    return f"{ic} {base}" if ic else base


def _estilo_grafica(fig, titulo=None, alto=360):
    fig.update_layout(
        title=dict(text=titulo, x=0, xanchor="left", font=dict(size=15, color="#E66B0C")) if titulo else None,
        height=alto,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FUENTE_GRAFICAS, size=12, color="#111827"),
        margin=dict(t=64 if titulo else 16, l=8, r=28, b=8),
        showlegend=False,
    )
    return fig


COLOR_BARRA = "#1F2937"   # azul oscuro, el mismo tono del recuadro de saludo del chofer

def grafica_estadia(df, eje, titulo, umbral=None):
    umbral = UMBRAL_ALERTA_DIAS if umbral is None else umbral
    """Barras horizontales de promedio de días con semáforo y línea de límite."""
    d = df.sort_values('Promedio de Días', ascending=True).reset_index(drop=True)
    colores = ['#DC2626' if v > umbral else '#F59E0B' if v > umbral * 0.75 else COLOR_BARRA
               for v in d['Promedio de Días']]
    tiene_cant = 'Cantidad' in d.columns
    fig = go.Figure(go.Bar(
        x=d['Promedio de Días'], y=d[eje], orientation='h', marker_color=colores,
        text=[f"{v:.1f} d" for v in d['Promedio de Días']], textposition='outside', cliponaxis=False,
        customdata=d['Cantidad'] if tiene_cant else None,
        hovertemplate="<b>%{y}</b><br>Promedio: %{x:.1f} días"
                      + ("<br>Equipos: %{customdata}" if tiene_cant else "") + "<extra></extra>",
    ))
    fig.add_vline(x=umbral, line_dash="dash", line_color="#DC2626", line_width=1.5,
                  annotation_text=f"Límite: {umbral} días", annotation_position="top",
                  annotation_font_color="#DC2626")
    maximo = max(float(d['Promedio de Días'].max()), float(umbral))
    fig.update_xaxes(range=[0, maximo * 1.2], showgrid=True, gridcolor="#E5E7EB", zeroline=False, title=None)
    fig.update_yaxes(title=None, automargin=True)
    fig = _fig_mayus(fig, ('y',)) if eje == 'Modelo' else _fig_minusculas(fig, ('y',))
    return _estilo_grafica(fig, titulo, max(300, 46 * len(d) + 120))


def mostrar_grafica_estadia(df, eje, titulo):
    mostrar_grafica(grafica_estadia(df, eje, titulo), use_container_width=True)
    st.caption(f"Rojo: más de {UMBRAL_ALERTA_DIAS} días. Ámbar: más de {int(UMBRAL_ALERTA_DIAS * 0.75)} días. Azul: dentro de lo esperado.")


def config_col_estadia(df):
    """Barra de progreso para la columna de promedio de días en las tablas."""
    maximo = float(max(60, df['Promedio de Días'].max())) if not df.empty else 60.0
    return {"Promedio de Días": st.column_config.ProgressColumn(
        "Promedio de días", format="%.1f", min_value=0, max_value=maximo)}


def grafica_barras_conteo(df, columna, titulo, mapa_color=None, top=None):
    c = df[columna].replace('', pd.NA).dropna().value_counts().sort_values(ascending=True)
    if top:
        c = c.tail(top)
    colores = [(mapa_color or {}).get(k, COLOR_BARRA) for k in c.index]
    fig = go.Figure(go.Bar(
        x=c.values, y=c.index, orientation='h', marker_color=colores,
        text=c.values, textposition='outside', cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x} equipos<extra></extra>",
    ))
    fig.update_xaxes(showgrid=True, gridcolor="#E5E7EB", zeroline=False, title=None,
                     range=[0, max(int(c.max()), 1) * 1.18] if len(c) else None)
    fig.update_yaxes(title=None, automargin=True)
    fig = _fig_mayus(fig, ('y',)) if columna == 'Modelo' else _fig_minusculas(fig, ('y',))
    return _estilo_grafica(fig, titulo, max(300, 44 * len(c) + 110))


def grafica_dona(df, columna, titulo, mapa_color=None):
    conteo = df[columna].replace('', pd.NA).dropna().value_counts().reset_index()
    conteo.columns = [columna, 'Cantidad']
    fig = px.pie(conteo, names=columna, values='Cantidad', hole=0.6,
                 color=columna, color_discrete_map=mapa_color or {})
    fig.update_traces(textinfo="percent", sort=False,
                      hovertemplate="<b>%{label}</b><br>%{value} equipos (%{percent})<extra></extra>")
    _fig_minusculas(fig, ('labels',))
    _estilo_grafica(fig, titulo, 340)
    fig.update_layout(showlegend=True, legend=dict(orientation="v", y=0.5, x=1.0))
    fig.add_annotation(text=f"<b>{int(conteo['Cantidad'].sum()):,}</b><br>equipos", showarrow=False,
                       font=dict(size=18, color="#003B5C"))
    return fig


def grafica_antiguedad(df, titulo="Antigüedad sin movimiento"):
    dias = pd.to_numeric(df['Días sin movimiento'], errors='coerce').dropna()
    u = UMBRAL_ALERTA_DIAS
    etiquetas = ["0 a 15 días", "16 a 30 días", f"31 a {u} días", f"más de {u} días"]
    valores = [int(dias.between(0, 15).sum()), int(dias.between(16, 30).sum()),
               int(dias.between(31, u).sum()), int((dias > u).sum())]
    fig = go.Figure(go.Bar(
        x=etiquetas, y=valores, marker_color=[COLOR_BARRA, '#475569', '#F59E0B', '#DC2626'],
        text=valores, textposition='outside', cliponaxis=False,
        hovertemplate="%{x}: %{y} equipos<extra></extra>",
    ))
    fig.update_yaxes(showgrid=True, gridcolor="#E5E7EB", zeroline=False, title=None,
                     range=[0, max(valores + [1]) * 1.2])
    fig.update_xaxes(title=None)
    return _estilo_grafica(fig, titulo, 340)


def grafica_top_modelos(df, n=10):
    d = pd.DataFrame({'Modelo': df['Modelo'],
                      'Dias': pd.to_numeric(df['Días sin movimiento'], errors='coerce')}).dropna()
    g = d.groupby('Modelo')['Dias'].agg(['mean', 'count']).reset_index()
    g.columns = ['Modelo', 'Promedio de Días', 'Cantidad']
    g = g.sort_values('Promedio de Días', ascending=False).head(n)
    return grafica_estadia(g, 'Modelo', f"Top {len(g)} modelos con mayor estadía promedio")


def colorear_status(val):
    v = str(val).strip().lower()
    if v == 'pendiente':
        return 'background-color: #fef3c7; color: #92400e; font-weight: 600;'
    if v in ('entregado', 'levantado', 'realizado', 'transferido'):
        return 'background-color: #d1fae5; color: #065f46; font-weight: 600;'
    if v == 'cancelado':
        return 'background-color: #fee2e2; color: #991b1b; font-weight: 600;'
    return ''

# Archivos CSV locales originales
INVENTARIO_FILE = "inventario_refrigeradores.csv"
HISTORIAL_FILE = "historial_movimientos.csv"
LEVANTAMIENTOS_FILE = "levantamientos.csv"
SOLICITUDES_FILE = "solicitudes.csv"
ESPECIFICACIONES_FILE = "especificaciones_equipos.csv"

# Credenciales y URL: se leen de .streamlit/secrets.toml
def _leer_secreto(clave, defecto=""):
    try:
        return st.secrets[clave]
    except Exception:
        return defecto

def _leer_credenciales(seccion):
    try:
        return {str(k): str(v) for k, v in dict(st.secrets[seccion]).items()}
    except Exception:
        return {}

def _credencial_valida(tabla, usuario, clave):
    """Compara la contraseña en tiempo constante."""
    esperado = tabla.get(usuario)
    if esperado is None:
        return False
    return hmac.compare_digest(esperado.encode("utf-8"), str(clave).encode("utf-8"))

WEB_APP_URL = _leer_secreto("WEB_APP_URL", "")
USUARIOS_AUTORIZADOS = _leer_credenciales("usuarios_admin")
CHOFERES_AUTORIZADOS = _leer_credenciales("usuarios_chofer")
GERENTES_AUTORIZADOS = _leer_credenciales("usuarios_gerente")   # ya no hay contraseña por defecto en el código

ENTORNO = str(_leer_secreto("entorno", "produccion")).strip().lower()   # "prueba" muestra un aviso en toda la app

def _minutos_secreto(clave, defecto):
    try:
        return max(5, int(float(_leer_secreto(clave, defecto))))
    except (TypeError, ValueError):
        return defecto

SESION_MINUTOS = {"admin": _minutos_secreto("sesion_minutos_admin", 60), "chofer": _minutos_secreto("sesion_minutos_chofer", 120)}
MAX_INTENTOS_LOGIN = 5          # por usuario
MAX_INTENTOS_LOGIN_TIPO = 40    # por tipo de acceso (frena adivinar usuarios distintos)
VENTANA_LOGIN_MIN = 15

@st.cache_resource(show_spinner=False)
def _registro_intentos():
    return {}

def _fallos_recientes(clave):
    reg = _registro_intentos()
    ahora = time.time()
    lista = [t for t in reg.get(clave, []) if ahora - t < VENTANA_LOGIN_MIN * 60]
    reg[clave] = lista
    return lista

def login_bloqueado(tipo, usuario):
    """Minutos que faltan para poder intentar de nuevo (0 si no está bloqueado)."""
    ahora = time.time()
    for clave, limite in (((tipo, str(usuario).strip().lower()), MAX_INTENTOS_LOGIN), ((tipo, "*"), MAX_INTENTOS_LOGIN_TIPO)):
        lista = _fallos_recientes(clave)
        if len(lista) >= limite:
            return max(1, int((lista[0] + VENTANA_LOGIN_MIN * 60 - ahora) // 60) + 1)
    return 0

def registrar_fallo(tipo, usuario):
    reg, ahora = _registro_intentos(), time.time()
    for clave in ((tipo, str(usuario).strip().lower()), (tipo, "*")):
        reg.setdefault(clave, []).append(ahora)

def limpiar_fallos(tipo, usuario):
    _registro_intentos().pop((tipo, str(usuario).strip().lower()), None)

def _cerrar_sesion():
    for k, v in (('autenticado', False), ('es_chofer', False), ('es_gerente', False), ('usuario_actual', ""), ('nombre_chofer', "")):
        st.session_state[k] = v
    for k in [k for k in st.session_state if str(k).startswith(("_vista_", "_bloqueo_", "_jefe_conf_"))] + ['_ultima_actividad']:
        st.session_state.pop(k, None)

OPCIONES_PROYECTOS = [
    "Normal", "Cambio", "Documental", "Fisico", "Prospera", 
    "ICE", "ICE Cambio", "CIC", "CIC Cambio", "Fast Start", 
    "Fast Start Cambio", "Milenio", "Premise", "Uso Interno"
]

OPCIONES_STATUS_SOL = [
    "Pendiente", "Entregado", "Levantado", "Cancelado", "Realizado", "Transferido"
]

OPCIONES_MOVIMIENTO_SOL = [
    "Entrega", "Levantamiento", "Reubicación"
]

def obtener_status_validos(movimiento):
    """Devuelve estrictamente los estatus permitidos según el tipo de movimiento."""
    mov = str(movimiento).strip().lower()
    if mov == "levantamiento":
        return ["Pendiente", "Levantado", "Cancelado"]
    elif mov == "reubicación" or mov == "reubicacion":
        return ["Pendiente", "Realizado", "Cancelado"]
    elif mov == "entrega":
        return ["Pendiente", "Entregado", "Cancelado", "Transferido"]
    return ["Pendiente"]

# Inicializar estados de sesión para controlar el movimiento y el estatus por defecto
if 'form_movimiento' not in st.session_state:
    st.session_state['form_movimiento'] = "Entrega"
if 'form_status' not in st.session_state:
    st.session_state['form_status'] = "Pendiente"

def actualizar_estatus_formulario():
    """Callback que se ejecuta únicamente cuando cambia el selectbox de Movimiento."""
    nuevo_mov = st.session_state.get('widget_movimiento', "Entrega")
    validos = obtener_status_validos(nuevo_mov)
    st.session_state['form_movimiento'] = nuevo_mov
    if st.session_state.get('widget_status') not in validos:
        st.session_state['form_status'] = validos[0]

OPCIONES_CANALES_SOL = [
    "Tradicional", "Moderno", "AP20L", "PostMix", "Vending", "HoReCa", "Cedis", "Uso Interno", "Eventos Especiales", "Otro"
]


TIPOS_EQUIPO = [
    "Enfriador",
    "Hidro",
    "PostMix",
    "Vending"
]

# Antigüedad que piden los clientes cuando la solicitud todavía no tiene serie
RANGOS_ANIO_SOLICITADO = ["Nuevos", "Reciente", "Menor a 5 años", "Mayor a 5 años"]
OPCIONES_ANIO_SOLICITADO = ["Sin especificar"] + RANGOS_ANIO_SOLICITADO
# Nombres anteriores de los rangos (se convierten solos a los nuevos)
MAPA_RANGOS_ANTERIORES = {"Nuevos (año presente)": "Nuevos", "Menos de 3 años": "Reciente",
                          "Entre 3 y 5 años": "Menor a 5 años", "Más de 5 años": "Mayor a 5 años"}

def normalizar_rango_solicitado(valor):
    v = str(valor).strip()
    if not v or v.lower() in ("nan", "none"):
        return ""
    for nuevo in RANGOS_ANIO_SOLICITADO:
        if v.lower() == nuevo.lower():
            return nuevo
    for viejo, nuevo in MAPA_RANGOS_ANTERIORES.items():
        if v.lower() == viejo.lower():
            return nuevo
    return v

OPCIONES_IMAGEN = [
    "Coca-Cola",
    "Hidratación",
    "Monster",
    "Bacardí",
    "Santa Clara",
    "Coca-Cola Black",
    "Topo Chico Mineral",
    "Topo Chico Hard Seltzer",
    "Cristal",
    "Sin Imagen"
]

UBICACIONES = [
    "En almacén de Comodatos",
    "En almacén de Publicidad",
    "En patios",
    "En taller",
    "Uso Interno",
    "En proceso de Baja",
    "Asignado a Cliente"
]

ESTATUS = [
    "Nuevo",
    "Reparado",
    "Para Reparar",
    "Para Baja",
    "En Uso"
]

UBICACIONES_VALIDAS_ESTADIA = [
    "En patios",
    "En almacén de Comodatos",
    "En almacén de Publicidad"
]

ESQUEMA_COLUMNAS = ["Serie", "Modelo", "Año", "Tipo", "Imagen", "Canal", "Ubicación", "Estatus", "Ultimo_Movimiento"]
COLUMNAS_SOLICITUDES = ["Fecha_Entregado", "Status", "Fecha_Recibido", "Proyecto", "CUC", "Cliente", "Jefe_de_Venta", "Supervisor", "Movimiento", "Equipo", "Modelo", "Serie", "Año", "Año_Solicitado", "Canal", "Ruta", "Motivo", "Observaciones"]
COLUMNAS_LEVANTAMIENTOS = ["Fecha", "CUC", "Cliente", "Modelo", "Serie", "Tipo", "Imagen", "Canal", "Status", "Motivo", "Ubicación", "Ruta", "Jefe_de_Venta", "Solicitado"]

def limpiar_y_mapear_columnas(df, esquema_objetivo):
    """Mapeo flexible y automático de columnas para asegurar compatibilidad con cualquier Excel.
    Primero se buscan coincidencias exactas (sin importar mayúsculas, espacios o guiones bajos) y, para lo que
    quede sin mapear, coincidencias parciales."""
    df_L = df.copy()
    df_L.columns = [str(c).strip() for c in df_L.columns]
    mapa_encontrado, usados = {}, set()
    def _norm(t):
        return str(t).lower().replace(" ", "_")
    for col_orig in df_L.columns:
        for col_obj in esquema_objetivo:
            if col_obj not in usados and _norm(col_orig) == _norm(col_obj):
                mapa_encontrado[col_orig] = col_obj
                usados.add(col_obj)
                break
    for col_orig in df_L.columns:
        if col_orig in mapa_encontrado:
            continue
        c_low = col_orig.lower()
        for col_obj in esquema_objetivo:
            o_low = col_obj.lower()
            if col_obj not in usados and (o_low in c_low or c_low in o_low):
                mapa_encontrado[col_orig] = col_obj
                usados.add(col_obj)
                break
    df_L = df_L.rename(columns=mapa_encontrado)
    for col in esquema_objetivo:
        if col not in df_L.columns:
            df_L[col] = ""
    return df_L[esquema_objetivo]

def anio_de_serie(serie, tipo="Enfriador"):
    """Año de fabricación según la serie: si empieza con número, son el 2.º y 3.er dígito (02060403T -> 2020);
    si empieza con letra, el 4.º y 5.º carácter (N30240700217 -> 2024). Solo se calcula para Enfriadores
    (Hidro, PostMix y Vending no llevan año). Devuelve '' si no se puede determinar."""
    if not str(tipo).strip().lower().startswith("enfriador"):
        return ""
    s_ = str(serie).strip().upper()
    if not s_ or s_ in ("NAN", "NONE"):
        return ""
    parte = s_[3:5] if s_[0].isalpha() else s_[1:3]
    if len(parte) == 2 and parte.isascii() and parte.isdigit():
        anio = 2000 + int(parte)
        if 1990 <= anio <= date.today().year + 1:
            return str(anio)
    return ""

def anios_de_df(df, col_tipo):
    """Lista de años para cada fila de un DataFrame (con 'Serie' y la columna del tipo de equipo)."""
    tipos = df[col_tipo] if col_tipo in df.columns else [""] * len(df)
    return [anio_de_serie(sr, tp) for sr, tp in zip(df["Serie"], tipos)]

# =====================================================================
# BASE DE DATOS (PostgreSQL en Neon)
# Si en Secrets existe DATABASE_URL, todos los datos viven en la base de datos.
# Si no existe, la app sigue funcionando con los archivos de siempre.
# =====================================================================
DATABASE_URL = _leer_secreto("DATABASE_URL", "")
COLUMNAS_HISTORIAL = ["Fecha_Hora", "Usuario", "Serie", "Modelo", "Tipo_Movimiento", "Detalles"]
HORAS_EXTRAS_FILE = "horas_extras.csv"
CONFIG_FILE = "configuracion.csv"
COLUMNAS_HORAS_EXTRAS = ["Catorcena_Inicio", "Chofer", "Horas_Extras", "Observaciones"]
COLUMNAS_CONFIG = ["Clave", "Valor"]

def db_activa():
    return bool(str(DATABASE_URL).strip())

def _tablas_db():
    return {"inventario": ESQUEMA_COLUMNAS, "solicitudes": COLUMNAS_SOLICITUDES,
            "levantamientos": COLUMNAS_LEVANTAMIENTOS, "historial": COLUMNAS_HISTORIAL,
            "especificaciones": COLUMNAS_ESPECIFICACIONES,
            "horas_extras": COLUMNAS_HORAS_EXTRAS, "configuracion": COLUMNAS_CONFIG}

@st.cache_resource(show_spinner=False)
def _motor_db(url):
    from sqlalchemy import create_engine
    u = str(url).strip()
    for pref in ("postgresql://", "postgres://"):
        if u.startswith(pref):
            u = "postgresql+psycopg2://" + u[len(pref):]
            break
    return create_engine(u, pool_pre_ping=True, pool_size=4, max_overflow=4, pool_recycle=240,
                         connect_args={"connect_timeout": 20})

def _firma_esquema():
    """Huella de las tablas/columnas de la app: si cambia (p. ej. una columna nueva), se vuelve a preparar la base."""
    return repr(sorted((n, tuple(c)) for n, c in _tablas_db().items()))

@st.cache_resource(show_spinner=False)
def _preparar_db(url, firma):
    """Crea las tablas e índices la primera vez (no toca datos existentes)."""
    from sqlalchemy import text
    eng = _motor_db(url)
    with eng.begin() as con:
        con.execute(text("SELECT pg_advisory_xact_lock(7001)"))
        for nombre, cols in _tablas_db().items():
            defs = ", ".join(f'"{c}" TEXT' for c in cols)
            con.execute(text(f"CREATE TABLE IF NOT EXISTS {nombre} (id BIGSERIAL PRIMARY KEY, {defs})"))
        con.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS ux_inventario_serie ON inventario ("Serie")'))
        con.execute(text('CREATE INDEX IF NOT EXISTS ix_solicitudes_serie ON solicitudes ("Serie")'))
        con.execute(text('CREATE INDEX IF NOT EXISTS ix_levantamientos_serie ON levantamientos ("Serie")'))
        con.execute(text('CREATE INDEX IF NOT EXISTS ix_historial_serie ON historial ("Serie")'))
        con.execute(text("CREATE TABLE IF NOT EXISTS imagenes_modelos (clave TEXT PRIMARY KEY, nombre TEXT, "
                         "contenido BYTEA, actualizado TIMESTAMP DEFAULT now())"))
        # Columnas nuevas en tablas que ya existían (p. ej. "Año" en inventario)
        existentes = {(r[0], r[1]) for r in con.execute(text(
            "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = current_schema()"))}
        for nombre, cols in _tablas_db().items():
            for c in cols:
                if (nombre, c) not in existentes:
                    con.execute(text(f'ALTER TABLE {nombre} ADD COLUMN IF NOT EXISTS "{c}" TEXT'))
        # Rellena el Año de los equipos que todavía no lo tienen guardado
        from psycopg2.extras import execute_values
        cur = con.connection.cursor()
        for tabla, col_tipo in (("inventario", "Tipo"), ("solicitudes", "Equipo")):
            cur.execute(f'SELECT id, "Serie", "{col_tipo}", "Año" FROM {tabla}')
            cambios = []
            for i, sr, tp, an in cur.fetchall():
                esperado = anio_de_serie(sr, tp)
                if (an or "") != esperado:
                    cambios.append((i, esperado or None))
            if cambios:
                execute_values(cur, f'UPDATE {tabla} AS t SET "Año" = v.a FROM (VALUES %s) AS v(id, a) WHERE t.id = v.id',
                               cambios, page_size=1000)
        cur.close()
        for viejo, nuevo in MAPA_RANGOS_ANTERIORES.items():
            con.execute(text('UPDATE solicitudes SET "Año_Solicitado" = :n WHERE "Año_Solicitado" = :v'), {"n": nuevo, "v": viejo})
    return eng

def _motor():
    return _preparar_db(DATABASE_URL, _firma_esquema())

def _error_db(e):
    st.error("No se pudo conectar con la base de datos. Revisa DATABASE_URL en Secrets o intenta de nuevo en unos segundos.")
    st.caption(f"Detalle técnico: {type(e).__name__}: {str(e).splitlines()[0][:180] if str(e) else ''}")
    st.stop()

@st.cache_resource(show_spinner=False)
def _versiones_tablas():
    return {}

def _invalidar_tabla(nombre):
    v = _versiones_tablas()
    v[nombre] = v.get(nombre, 0) + 1

def _valor_db(v):
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    t = str(v)
    return t if t != "" else None

def _filas_norm(df, columnas):
    if df is None or len(df) == 0:
        return []
    d = df.reindex(columns=columnas)
    return [tuple(_valor_db(v) for v in fila) for fila in d.itertuples(index=False, name=None)]

def _filas_a_df(filas, columnas):
    if not filas:
        return pd.DataFrame(columns=columnas)
    df = pd.DataFrame([list(f) for f in filas], columns=columnas, dtype=object)
    faltantes = df.isna()
    return df.astype(str).mask(faltantes, float("nan"))

@st.cache_data(ttl=120, max_entries=40, show_spinner=False)
def _tabla_cacheada(nombre, version, columnas):
    from sqlalchemy import text
    cols = ", ".join(f'"{c}"' for c in columnas)
    with _motor().connect() as con:
        filas = con.execute(text(f"SELECT {cols} FROM {nombre} ORDER BY id")).fetchall()
    return _filas_a_df(filas, list(columnas))

def db_tabla(nombre):
    """Lee una tabla (con caché; se renueva sola al guardar cualquier cambio).
    Si falta una columna nueva en la base, la agrega automáticamente y reintenta."""
    for intento in (1, 2):
        try:
            return _tabla_cacheada(nombre, _versiones_tablas().get(nombre, 0), tuple(_tablas_db()[nombre]))
        except Exception as e:
            falta_columna = getattr(getattr(e, "orig", None), "pgcode", None) == "42703"
            if intento == 1 and falta_columna:
                _preparar_db.clear()
                _tabla_cacheada.clear()
                continue
            _error_db(e)

def db_resumen():
    from sqlalchemy import text
    with _motor().connect() as con:
        res = {t: con.execute(text(f"SELECT count(*) FROM {t}")).scalar() for t in _tablas_db()}
        res["imagenes_modelos"] = con.execute(text("SELECT count(*) FROM imagenes_modelos")).scalar()
        return res

def generar_respaldo_zip():
    """ZIP con un CSV por tabla y las imágenes de los modelos (solo con la base de datos conectada)."""
    import zipfile
    from sqlalchemy import text
    buf = io.BytesIO()
    resumen = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in _tablas_db():
            df_t = db_tabla(nombre)
            z.writestr(f"{nombre}.csv", df_t.to_csv(index=False))
            resumen.append(f"{nombre}: {len(df_t)} filas")
        n_img = 0
        with _motor().connect() as con:
            for nombre_img, contenido in con.execute(text("SELECT nombre, contenido FROM imagenes_modelos")).fetchall():
                z.writestr(f"imagenes_modelos/{nombre_img}", bytes(contenido))
                n_img += 1
        resumen.append(f"imagenes_modelos: {n_img} archivos")
        z.writestr("LEEME.txt", "Respaldo de la app de Comodatos\n"
                                f"Generado: {datetime.now():%Y-%m-%d %H:%M:%S}\n\n" + "\n".join(resumen) + "\n")
    return buf.getvalue()

def guardar_imagen_db(modelo, jpeg_bytes):
    """Guarda (o reemplaza) la imagen de un modelo de forma permanente en la base de datos."""
    import psycopg2
    with _Transaccion("imagenes_modelos") as cur:
        cur.execute(
            "INSERT INTO imagenes_modelos (clave, nombre, contenido, actualizado) VALUES (%s, %s, %s, now()) "
            "ON CONFLICT (clave) DO UPDATE SET nombre = EXCLUDED.nombre, contenido = EXCLUDED.contenido, actualizado = now()",
            (_clave_modelo(modelo), _nombre_archivo_modelo(modelo), psycopg2.Binary(jpeg_bytes)))
    _invalidar_tabla("imagenes_modelos")

@st.cache_resource(show_spinner=False)
def _restaurar_imagenes(version):
    """Copia a la carpeta img_equipos las imágenes guardadas en la base de datos que falten en el servidor.
    Se ejecuta al iniciar la app (Streamlit Cloud borra los archivos del servidor al reiniciarse)."""
    from sqlalchemy import text
    os.makedirs(IMG_DIR, exist_ok=True)
    with _motor().connect() as con:
        nombres = [r[0] for r in con.execute(text("SELECT nombre FROM imagenes_modelos")).fetchall()]
        faltan = [n for n in nombres if not os.path.exists(os.path.join(IMG_DIR, n))]
        for i in range(0, len(faltan), 20):
            for nombre, contenido in con.execute(
                    text("SELECT nombre, contenido FROM imagenes_modelos WHERE nombre = ANY(:n)"),
                    {"n": faltan[i:i + 20]}).fetchall():
                with open(os.path.join(IMG_DIR, nombre), "wb") as f:
                    f.write(bytes(contenido))
    return len(faltan)

class _Transaccion:
    """Transacción con bloqueo por tabla: dos usuarios guardando a la vez se ponen en fila."""
    def __init__(self, nombre):
        self.nombre = nombre
    def __enter__(self):
        from sqlalchemy import text
        self._cm = _motor().begin()
        con = self._cm.__enter__()
        con.execute(text("SELECT pg_advisory_xact_lock(hashtext(:n))"), {"n": self.nombre})
        self.cur = con.connection.cursor()
        return self.cur
    def __exit__(self, tipo, valor, tb):
        try:
            self.cur.close()
        finally:
            return self._cm.__exit__(tipo, valor, tb)

def _insertar_filas(cur, nombre, columnas, filas):
    if not filas:
        return
    from psycopg2.extras import execute_values
    cols = ", ".join(f'"{c}"' for c in columnas)
    execute_values(cur, f"INSERT INTO {nombre} ({cols}) VALUES %s", filas, page_size=1000)

def _actualizar_filas(cur, nombre, columnas, pares):
    if not pares:
        return
    from psycopg2.extras import execute_values
    sets = ", ".join(f'"{c}" = v."{c}"' for c in columnas)
    alias = ", ".join(["id"] + [f'"{c}"' for c in columnas])
    execute_values(cur, f"UPDATE {nombre} AS t SET {sets} FROM (VALUES %s) AS v({alias}) WHERE t.id = v.id",
                   [(i,) + f for i, f in pares], page_size=500)

def _borrar_ids(cur, nombre, ids):
    if ids:
        cur.execute(f"DELETE FROM {nombre} WHERE id = ANY(%s)", (list(ids),))

def _leer_para_sync(cur, nombre, columnas):
    cols = ", ".join(f'"{c}"' for c in columnas)
    cur.execute(f"SELECT id, {cols} FROM {nombre} ORDER BY id")
    return cur.fetchall()

def _sincronizar_por_clave(nombre, df, columnas, clave):
    """Guarda solo lo que cambió, identificando cada fila por su clave (p. ej. la Serie)."""
    ic = columnas.index(clave)
    nuevas = {}
    for fila in _filas_norm(df, columnas):
        if fila[ic] is not None:
            nuevas[fila[ic]] = fila
    with _Transaccion(nombre) as cur:
        actuales = {r[1 + ic]: (r[0], tuple(r[1:])) for r in _leer_para_sync(cur, nombre, columnas)}
        borrar = [i for k, (i, _) in actuales.items() if k not in nuevas]
        actualizar = [(actuales[k][0], f) for k, f in nuevas.items() if k in actuales and actuales[k][1] != f]
        insertar = [f for k, f in nuevas.items() if k not in actuales]
        _borrar_ids(cur, nombre, borrar)
        _actualizar_filas(cur, nombre, columnas, actualizar)
        _insertar_filas(cur, nombre, columnas, insertar)
    _invalidar_tabla(nombre)

def _sincronizar_por_posicion(nombre, df, columnas):
    """
    Para tablas sin clave única (solicitudes, levantamientos...). Compara la tabla actual con la nueva
    y aplica solo la diferencia: filas agregadas al final, filas borradas o filas editadas.
    Si el cambio es más complejo, reemplaza la tabla completa dentro de una sola transacción.
    """
    nuevas = _filas_norm(df, columnas)
    with _Transaccion(nombre) as cur:
        filas_db = _leer_para_sync(cur, nombre, columnas)
        ids = [r[0] for r in filas_db]
        viejas = [tuple(r[1:]) for r in filas_db]
        n, m = len(viejas), len(nuevas)
        lim = min(n, m)
        p = 0
        while p < lim and viejas[p] == nuevas[p]:
            p += 1
        s_ = 0
        while s_ < lim - p and viejas[n - 1 - s_] == nuevas[m - 1 - s_]:
            s_ += 1
        lo, ln = n - p - s_, m - p - s_
        if lo == 0 and ln == 0:
            pass
        elif ln == 0:
            _borrar_ids(cur, nombre, ids[p:n - s_])
        elif lo == 0 and s_ == 0:
            _insertar_filas(cur, nombre, columnas, nuevas[p:])
        elif lo == ln:
            pares = [(ids[p + k], nuevas[p + k]) for k in range(lo) if viejas[p + k] != nuevas[p + k]]
            _actualizar_filas(cur, nombre, columnas, pares)
        else:
            _borrar_ids(cur, nombre, ids)
            _insertar_filas(cur, nombre, columnas, nuevas)
    _invalidar_tabla(nombre)

def _hash_tabla(df, columnas):
    if df is None or len(df) == 0:
        return 0
    d = df.reindex(columns=columnas).fillna("").astype(str)
    return hash(pd.util.hash_pandas_object(d, index=False).values.tobytes())

def guardia_cambios_externos(nombre, df, columnas):
    """Avisa si otra persona modificó la tabla desde la última pantalla de esta sesión. Mientras tanto no se permite guardar:
    las filas se identifican por su posición y, si alguien agregó o borró registros, se podría editar el registro equivocado."""
    clave = f"_vista_{nombre}"
    h = _hash_tabla(df, columnas)
    previo = st.session_state.get(clave)
    st.session_state[clave] = h
    cambio = previo is not None and previo != h
    st.session_state[f"_bloqueo_{nombre}"] = cambio
    if cambio:
        st.warning("Otra persona modificó esta información mientras la tenías abierta. La pantalla ya se actualizó: "
                   "revisa los datos y vuelve a seleccionar el registro antes de guardar.")
    return cambio

def _verificar_bloqueo(nombre):
    if st.session_state.get(f"_bloqueo_{nombre}"):
        st.error("No se guardó: otra persona modificó esta información justo antes de tu cambio. "
                 "Presiona cualquier botón para actualizar la pantalla, revisa el registro y vuelve a intentarlo.")
        st.stop()

def _marcar_vista(nombre, df, columnas):
    """Tras guardar, esta sesión ya conoce la versión nueva de la tabla (no es un cambio de otra persona)."""
    _MEMO_RUN.pop(nombre, None)
    st.session_state[f"_vista_{nombre}"] = _hash_tabla(df, columnas)
    st.session_state[f"_bloqueo_{nombre}"] = False
    registrar_actualizacion(nombre)

def _guardar_db(nombre, df, columnas, clave=None):
    _verificar_bloqueo(nombre)
    try:
        if clave:
            _sincronizar_por_clave(nombre, df, columnas, clave)
        else:
            _sincronizar_por_posicion(nombre, df, columnas)
        _marcar_vista(nombre, df, columnas)
        return True
    except Exception as e:
        st.error(f"No se pudo guardar en la base de datos: {type(e).__name__}: {str(e).splitlines()[0][:200] if str(e) else ''}")
        return False

def _insertar_en_db(nombre, columnas, filas):
    with _Transaccion(nombre) as cur:
        _insertar_filas(cur, nombre, columnas, filas)
    _invalidar_tabla(nombre)

def _leer_inventario_archivos():
    """Modo sin base de datos: Google Sheets y, si falla, el archivo CSV local."""
    try:
        response = requests.get(WEB_APP_URL, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data:
                return pd.DataFrame(data, dtype=str)
        return pd.DataFrame(columns=ESQUEMA_COLUMNAS)
    except Exception:
        if os.path.exists(INVENTARIO_FILE):
            try:
                return pd.read_csv(INVENTARIO_FILE, dtype=str)
            except Exception:
                pass
        return pd.DataFrame(columns=ESQUEMA_COLUMNAS)

def _fecha_estricta(val):
    val_s = str(val).strip()
    if not val_s or val_s.lower() in ('nan', 'nat'):
        return datetime.now().strftime("%Y-%m-%d")
    dt_parsed = pd.to_datetime(val_s, errors='coerce')
    if not pd.isna(dt_parsed):
        return dt_parsed.strftime("%Y-%m-%d")
    return val_s[:10]

def limpiar_fechas_movimiento(serie):
    """Normaliza las fechas a AAAA-MM-DD (vacías = hoy). Versión vectorizada: miles de filas en milisegundos."""
    f = serie.astype(str).str.strip()
    vacio = f.str.lower().isin(["", "nan", "nat"])
    try:
        parsed = pd.to_datetime(f, errors="coerce", format="mixed")
        res = parsed.dt.strftime("%Y-%m-%d").where(parsed.notna(), f.str[:10])
        res = res.where(~vacio, datetime.now().strftime("%Y-%m-%d"))
        return res.astype(str)
    except Exception:
        return serie.apply(_fecha_estricta).astype(str)

_MEMO_RUN = {}   # se reinicia en cada ejecución del script; evita volver a procesar la misma tabla varias veces

def _memo(nombre, construir):
    if nombre not in _MEMO_RUN:
        _MEMO_RUN[nombre] = construir()
    return _MEMO_RUN[nombre].copy()

def cargar_datos():
    return _memo("inventario", _cargar_datos_sin_memo)

def _cargar_datos_sin_memo():
    df = db_tabla("inventario") if db_activa() else _leer_inventario_archivos()
    df = limpiar_y_mapear_columnas(df, ESQUEMA_COLUMNAS).fillna("")
    df["Año"] = anios_de_df(df, "Tipo")
    df["Ultimo_Movimiento"] = limpiar_fechas_movimiento(df["Ultimo_Movimiento"])
    if not df.empty and 'Serie' in df.columns:
        df = df.drop_duplicates(subset=['Serie'], keep='last').reset_index(drop=True)
    return df

COLUMNAS_ESPECIFICACIONES = ['Modelo', 'Tipo', 'Marca', 'Puertas', 'Capacidad (Litros)',
                             'Dimensiones (Al x An x Pr)', 'Consumo de Energía']

def normalizar_especificaciones(df):
    """Deja la tabla con las columnas vigentes: 'Voltaje' pasa a 'Consumo de Energía',
    se agrega 'Marca' (vacía si no existe) y 'Peso Aprox.' ya no se usa."""
    df = df.copy()
    if 'Consumo de Energía' not in df.columns and 'Voltaje' in df.columns:
        df = df.rename(columns={'Voltaje': 'Consumo de Energía'})
    for c in COLUMNAS_ESPECIFICACIONES:
        if c not in df.columns:
            df[c] = ""
    return df[COLUMNAS_ESPECIFICACIONES].fillna("")

def cargar_especificaciones():
    if db_activa():
        df_db = db_tabla("especificaciones")
        if not df_db.empty:
            return normalizar_especificaciones(df_db)
    if os.path.exists(ESPECIFICACIONES_FILE):
        try:
            return normalizar_especificaciones(pd.read_csv(ESPECIFICACIONES_FILE, dtype=str))
        except Exception:
            pass
    return normalizar_especificaciones(pd.DataFrame([
        {"Modelo": "Visi Cooler 1 Pta (NV-10)", "Tipo": "Enfriador", "Puertas": "1 Puerta", "Capacidad (Litros)": "310 Lts", "Dimensiones (Al x An x Pr)": "178 x 62 x 65 cm"},
        {"Modelo": "Visi Cooler 2 Ptas (NV-20)", "Tipo": "Enfriador", "Puertas": "2 Puertas", "Capacidad (Litros)": "650 Lts", "Dimensiones (Al x An x Pr)": "200 x 110 x 70 cm"},
        {"Modelo": "Horizontal / Cofre (CH-400)", "Tipo": "Enfriador", "Puertas": "Tapa Ciega", "Capacidad (Litros)": "400 Lts", "Dimensiones (Al x An x Pr)": "90 x 130 x 70 cm"},
        {"Modelo": "PostMix 4 Válvulas", "Tipo": "PostMix", "Puertas": "N/A", "Capacidad (Litros)": "Sistema Dispensador", "Dimensiones (Al x An x Pr)": "85 x 55 x 60 cm"},
        {"Modelo": "Vending Glass", "Tipo": "Vending", "Puertas": "1 Puerta Automática", "Capacidad (Litros)": "Selecciones Múltiples", "Dimensiones (Al x An x Pr)": "183 x 100 x 80 cm"}
    ]))

def guardar_especificaciones(df_specs):
    if db_activa():
        return _guardar_db("especificaciones", normalizar_especificaciones(df_specs), COLUMNAS_ESPECIFICACIONES)
    try:
        df_specs.to_csv(ESPECIFICACIONES_FILE, index=False)
        return True
    except PermissionError:
        st.error(f"Error de permiso: El archivo '{ESPECIFICACIONES_FILE}' está abierto en Excel.")
        return False

# --- IMÁGENES DE EQUIPOS (una por modelo, carpeta img_equipos/) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(BASE_DIR, "img_equipos")
EXTENSIONES_IMG = (".jpg", ".jpeg", ".png", ".webp")

def _clave_modelo(texto):
    """Normaliza un nombre de modelo/archivo: 'V-17', 'v17' y 'V 17' -> 'v17'."""
    return re.sub(r"[^a-z0-9]+", "", str(texto).lower())

def indice_imagenes():
    """Devuelve {clave_modelo: ruta} leyendo img_equipos/ (ignora mayúsculas y extensión)."""
    if db_activa():
        try:
            _restaurar_imagenes(_versiones_tablas().get("imagenes_modelos", 0))
        except Exception:
            pass
    indice = {}
    if os.path.isdir(IMG_DIR):
        for nombre in sorted(os.listdir(IMG_DIR)):
            base, ext = os.path.splitext(nombre)
            if ext.lower() in EXTENSIONES_IMG:
                ruta = os.path.join(IMG_DIR, nombre)
                k = _clave_modelo(base)
                if k not in indice or os.path.getmtime(ruta) >= os.path.getmtime(indice[k]):
                    indice[k] = ruta
    return indice

def _nombre_archivo_modelo(modelo):
    return re.sub(r'[\\/:*?"<>|]+', "-", str(modelo).strip()) + ".jpg"

def procesar_imagen_jpeg(archivo_subido):
    """Convierte cualquier imagen subida a JPEG RGB (máx. 900 px de lado) y devuelve los bytes."""
    img = Image.open(archivo_subido).convert("RGB")
    img.thumbnail((900, 900))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return buf.getvalue()

def guardar_imagen_local(jpeg_bytes, modelo):
    """Copia local temporal (se pierde al reiniciar Streamlit Cloud; sirve para verla de inmediato)."""
    if os.path.isfile(IMG_DIR):
        raise RuntimeError("En el repositorio existe un ARCHIVO llamado 'img_equipos'; debe ser una carpeta. Elimínalo y vuelve a crear la carpeta.")
    os.makedirs(IMG_DIR, exist_ok=True)
    with open(os.path.join(IMG_DIR, _nombre_archivo_modelo(modelo)), "wb") as f:
        f.write(jpeg_bytes)
    if db_activa():
        try:
            guardar_imagen_db(modelo, jpeg_bytes)
        except Exception as e:
            raise RuntimeError(f"No se pudo guardar la imagen en la base de datos: {type(e).__name__}")

@st.cache_data(show_spinner=False)
def _miniatura_b64(ruta, mtime):
    """Miniatura JPEG (máx. 520 px) en base64 para incrustarla en la tarjeta HTML."""
    img = Image.open(ruta).convert("RGB")
    img.thumbnail((520, 520))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode()

def _esc(valor):
    texto = str(valor).strip()
    return _html.escape(texto.upper()) if texto and texto.lower() != "nan" else "—"

def _tiles_html(row):
    cap = str(row.get("Capacidad (Litros)", ""))
    unidad = " L" if re.fullmatch(r"\s*\d+([.,]\d+)?\s*", cap) else ""
    return (
        '<div class="sp-tiles">'
        f'<div class="sp-tile"><div class="k">{svg_icono("puerta")}Puertas</div><div class="v">{_esc(row.get("Puertas",""))}</div></div>'
        f'<div class="sp-tile"><div class="k">{svg_icono("paquete")}Capacidad</div><div class="v">{_esc(cap)}{unidad}</div></div>'
        f'<div class="sp-tile full"><div class="k">{svg_icono("regla")}Dimensiones (Al x An x Pr)</div><div class="v">{_esc(row.get("Dimensiones (Al x An x Pr)",""))}</div></div>'
        f'<div class="sp-tile"><div class="k">{svg_icono("etiqueta")}Marca</div><div class="v">{_esc(row.get("Marca",""))}</div></div>'
        f'<div class="sp-tile"><div class="k">{svg_icono("rayo")}Consumo de Energía</div><div class="v">{_esc(row.get("Consumo de Energía",""))}</div></div>'
        '</div>'
    )

def tarjeta_equipo_html(row, ruta_img):
    if ruta_img:
        try:
            b64 = _miniatura_b64(ruta_img, os.path.getmtime(ruta_img))
            zona_img = f'<img src="data:image/jpeg;base64,{b64}" alt="{_esc(row.get("Modelo",""))}">'
        except Exception:
            zona_img = f'<div class="sp-noimg">{svg_icono("alerta")}No se pudo abrir la imagen</div>'
    else:
        zona_img = f'<div class="sp-noimg">{svg_icono("imagen")}Imagen no disponible</div>'
    return (
        '<div class="sp-card">'
        f'<div class="sp-img">{zona_img}</div>'
        '<div class="sp-body">'
        f'<div class="sp-head"><div class="sp-model">{_esc(row.get("Modelo",""))}</div>'
        f'<div class="sp-badge">{_esc(row.get("Tipo",""))}</div></div>'
        + _tiles_html(row) +
        '</div></div>'
    )

def _contenido_ampliado(row, ruta):
    """Contenido de la ventana de ampliación: imagen grande + especificaciones."""
    st.markdown(
        f'<div class="sp-head"><div class="sp-model" style="font-size:1.6rem;">{_esc(row.get("Modelo",""))}</div>'
        f'<div class="sp-badge">{_esc(row.get("Tipo",""))}</div></div>', unsafe_allow_html=True)
    try:
        img = Image.open(ruta)
        img.thumbnail((1400, 1400))
        mostrar_imagen(img)
    except Exception as e_img:
        st.info(f"No se pudo abrir la imagen: {e_img}")
    st.markdown(_tiles_html(row), unsafe_allow_html=True)

# st.dialog (Streamlit reciente) o st.experimental_dialog (versiones anteriores)
_dialog_deco = getattr(st, "dialog", None) or getattr(st, "experimental_dialog", None)
if _dialog_deco:
    try:
        _ventana_ampliada = _dialog_deco("Vista ampliada", width="large")(_contenido_ampliado)
    except TypeError:
        _ventana_ampliada = _dialog_deco("Vista ampliada")(_contenido_ampliado)
else:
    _ventana_ampliada = None

def _boton_ancho(etiqueta, **kw):
    """Botón de ancho completo, compatible con distintas versiones de Streamlit."""
    for extra in ({"width": "stretch"}, {"use_container_width": True}, {}):
        try:
            return st.button(etiqueta, **kw, **extra)
        except Exception:
            continue
    return False

def mostrar_imagen(img, caption=None):
    """Imagen a todo el ancho, compatible con versiones nuevas y antiguas de Streamlit."""
    for extra in ({"width": "stretch"}, {"use_container_width": True}, {"use_column_width": True}):
        try:
            return st.image(img, caption=caption, **extra)
        except Exception:
            continue
    st.image(img, caption=caption)

def cargar_historial():
    if db_activa():
        df_h = db_tabla("historial")
    elif os.path.exists(HISTORIAL_FILE):
        try:
            df_h = pd.read_csv(HISTORIAL_FILE, dtype=str)
        except Exception:
            df_h = pd.DataFrame(columns=["Fecha_Hora", "Usuario", "Serie", "Modelo", "Tipo_Movimiento", "Detalles"])
    else:
        df_h = pd.DataFrame(columns=["Fecha_Hora", "Usuario", "Serie", "Modelo", "Tipo_Movimiento", "Detalles"])
    
    if "Usuario" not in df_h.columns:
        df_h["Usuario"] = "Sistema / Desconocido"
        
    if "Detalles" not in df_h.columns:
        df_h["Detalles"] = ""
    det = df_h["Detalles"].fillna("").astype(str)
    df_h["Ruta"] = det.str.extract(r"Ruta:\s*([^\|]+)", expand=False).fillna("").str.strip()
    df_h["Motivo"] = det.str.extract(r"Motivo:\s*(.+)$", expand=False).fillna("").str.strip()
    return df_h

def cargar_levantamientos():
    return _memo("levantamientos", _cargar_levantamientos_sin_memo)

def _cargar_levantamientos_sin_memo():
    if db_activa():
        df_lev = db_tabla("levantamientos")
    elif os.path.exists(LEVANTAMIENTOS_FILE):
        try:
            df_lev = pd.read_csv(LEVANTAMIENTOS_FILE, dtype=str)
        except Exception:
            df_lev = pd.DataFrame(columns=COLUMNAS_LEVANTAMIENTOS)
    else:
        df_lev = pd.DataFrame(columns=COLUMNAS_LEVANTAMIENTOS)
    
    df_lev = limpiar_y_mapear_columnas(df_lev, COLUMNAS_LEVANTAMIENTOS)
    df_lev["Jefe_de_Venta"] = unificar_jefes_serie(df_lev["Jefe_de_Venta"])
    df_lev["Ruta"] = unificar_rutas_serie(df_lev["Ruta"])
    return df_lev

def cargar_solicitudes():
    return _memo("solicitudes", _cargar_solicitudes_sin_memo)

def _cargar_solicitudes_sin_memo():
    if db_activa():
        df_sol = db_tabla("solicitudes")
    elif os.path.exists(SOLICITUDES_FILE):
        try:
            df_sol = pd.read_csv(SOLICITUDES_FILE, dtype=str)
        except Exception:
            df_sol = pd.DataFrame(columns=COLUMNAS_SOLICITUDES)
    else:
        df_sol = pd.DataFrame(columns=COLUMNAS_SOLICITUDES)
        
    df_sol = limpiar_y_mapear_columnas(df_sol, COLUMNAS_SOLICITUDES)
    df_sol["Año"] = anios_de_df(df_sol, "Equipo")
    df_sol["Año_Solicitado"] = df_sol["Año_Solicitado"].map(normalizar_rango_solicitado)
    df_sol = df_sol.fillna("")
    df_sol["Jefe_de_Venta"] = unificar_jefes_serie(df_sol["Jefe_de_Venta"])
    df_sol["Supervisor"] = unificar_jefes_serie(df_sol["Supervisor"])
    df_sol["Ruta"] = unificar_rutas_serie(df_sol["Ruta"])
    return df_sol

def guardar_datos(df):
    _MEMO_RUN.pop("inventario", None)
    if 'Serie' in df.columns:
        df = df.copy()
        df['Año'] = anios_de_df(df, 'Tipo')
    if not df.empty and 'Serie' in df.columns:
        df = df.drop_duplicates(subset=['Serie'], keep='last').reset_index(drop=True)
    if db_activa():
        _guardar_db("inventario", df, ESQUEMA_COLUMNAS, "Serie")
        return
    try:
        df.to_csv(INVENTARIO_FILE, index=False)
        registrar_actualizacion("inventario")
    except PermissionError:
        st.error(f"Error de permiso: El archivo '{INVENTARIO_FILE}' está abierto en Excel u otro programa. Ciérralo para guardar.")
        return
    try:
        records = df.to_dict(orient="records")
        requests.post(WEB_APP_URL, json=records, timeout=10)
    except Exception as e:
        st.error(f"Error al sincronizar con Google Sheets: {e}")

def guardar_levantamientos(df_lev):
    if db_activa():
        return _guardar_db("levantamientos", df_lev, COLUMNAS_LEVANTAMIENTOS)
    _verificar_bloqueo("levantamientos")
    try:
        df_lev.to_csv(LEVANTAMIENTOS_FILE, index=False)
        _marcar_vista("levantamientos", df_lev, COLUMNAS_LEVANTAMIENTOS)
        return True
    except PermissionError:
        st.error(f"Error: No se pudo guardar porque el archivo '{LEVANTAMIENTOS_FILE}' está abierto en Excel. Ciérralo para guardar.")
        return False

def guardar_solicitudes_seguro(df_sol):
    if 'Serie' in df_sol.columns:
        df_sol = df_sol.copy()
        df_sol['Año'] = anios_de_df(df_sol, 'Equipo')
        if 'Año_Solicitado' in df_sol.columns:
            df_sol['Año_Solicitado'] = df_sol['Año_Solicitado'].map(normalizar_rango_solicitado)
    if db_activa():
        return _guardar_db("solicitudes", df_sol, COLUMNAS_SOLICITUDES)
    _verificar_bloqueo("solicitudes")
    try:
        df_sol.to_csv(SOLICITUDES_FILE, index=False)
        _marcar_vista("solicitudes", df_sol, COLUMNAS_SOLICITUDES)
        return True
    except PermissionError:
        st.error(f"Error: No se pudo guardar porque el archivo '{SOLICITUDES_FILE}' está abierto en Excel. Por favor, ciérralo e inténtalo de nuevo.")
        return False

def registrar_historial_lote(movimientos):
    """movimientos: lista de (serie, modelo, tipo_movimiento, detalles). Se guardan todos de una sola vez."""
    if not movimientos:
        return
    usuario_actual = str(st.session_state.get('usuario_actual', 'Sistema'))
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    filas = [(ahora, usuario_actual, str(se), str(mo), tm, de) for se, mo, tm, de in movimientos]
    if db_activa():
        try:
            _insertar_en_db("historial", COLUMNAS_HISTORIAL, [tuple(_valor_db(v) for v in f) for f in filas])
        except Exception as e:
            st.error(f"No se pudo registrar el historial: {type(e).__name__}")
        return
    df_h = cargar_historial()
    nuevos = pd.DataFrame(filas, columns=COLUMNAS_HISTORIAL)
    df_h = pd.concat([df_h, nuevos], ignore_index=True)
    try:
        df_h[COLUMNAS_HISTORIAL].to_csv(HISTORIAL_FILE, index=False)
    except PermissionError:
        pass

def registrar_historial(serie, modelo, tipo_movimiento, detalles):
    registrar_historial_lote([(serie, modelo, tipo_movimiento, detalles)])

def guardar_historial(df_h):
    """Reemplaza el historial completo (solo para importaciones)."""
    if db_activa():
        return _guardar_db("historial", df_h, COLUMNAS_HISTORIAL)
    try:
        df_h.reindex(columns=COLUMNAS_HISTORIAL).to_csv(HISTORIAL_FILE, index=False)
        return True
    except PermissionError:
        st.error(f"Error: No se pudo guardar porque el archivo '{HISTORIAL_FILE}' está abierto en Excel.")
        return False

def mapa_clientes_por_cuc():
    """{CUC: nombre del cliente} usando el registro más reciente de Solicitudes y Levantamientos."""
    partes = []
    try:
        df_s = cargar_solicitudes()
        if not df_s.empty:
            partes.append(pd.DataFrame({"CUC": df_s["CUC"], "Cliente": df_s["Cliente"], "F": _fechas_a_datetime(df_s["Fecha_Recibido"])}))
        df_l = cargar_levantamientos()
        if not df_l.empty:
            partes.append(pd.DataFrame({"CUC": df_l["CUC"], "Cliente": df_l["Cliente"], "F": _fechas_a_datetime(df_l["Fecha"])}))
    except Exception:
        return {}
    if not partes:
        return {}
    d = pd.concat(partes, ignore_index=True)
    d["CUC"] = d["CUC"].astype(str).str.strip()
    d["Cliente"] = d["Cliente"].astype(str).str.strip()
    d = d[(d["CUC"] != "") & (d["Cliente"] != "") & ~d["Cliente"].str.lower().isin(["nan", "none"]) & ~d["CUC"].str.lower().isin(["nan", "none"])]
    d = d.sort_values("F", kind="stable", na_position="first")
    return dict(zip(d["CUC"], d["Cliente"]))

def autocompletar_cliente(key_cuc, key_cliente, key_auto):
    """Se ejecuta al cambiar el CUC: pone el nombre del cliente del registro más reciente de ese CUC.
    Si no hay registro, deja el campo para escribirlo a mano (y borra el nombre si venía de otro CUC)."""
    cuc = str(st.session_state.get(key_cuc, "")).strip()
    actual = str(st.session_state.get(key_cliente, "")).strip()
    anterior = st.session_state.get(key_auto, "")
    nombre = mapa_clientes_por_cuc().get(cuc, "") if cuc else ""
    if nombre:
        st.session_state[key_cliente] = nombre
        st.session_state[key_auto] = nombre
    else:
        if actual and actual == anterior:
            st.session_state[key_cliente] = ""
        st.session_state[key_auto] = ""

def pista_cliente(key_cuc, key_cliente, key_auto):
    cuc = str(st.session_state.get(key_cuc, "")).strip()
    cli = str(st.session_state.get(key_cliente, "")).strip()
    auto = st.session_state.get(key_auto, "")
    if not cuc:
        return
    if cli and auto and cli == auto:
        st.caption("Nombre tomado de los registros de este CUC. Si cambió, escríbelo de nuevo.")
    elif not cli and not auto:
        st.caption("Este CUC no tiene registros anteriores: escribe el nombre del cliente.")

def leer_excel_texto(archivo, hoja=0):
    """Lee una pestaña de Excel como texto y conserva los ceros a la izquierda, incluso en las celdas numéricas
    que Excel muestra con formato de ceros (p. ej. el número 456 con formato 00000 se lee como 00456)."""
    archivo.seek(0)
    df = pd.read_excel(archivo, sheet_name=hoja, dtype=str)
    try:
        import openpyxl
        archivo.seek(0)
        wb = openpyxl.load_workbook(archivo, read_only=True, data_only=True)
        ws = wb[hoja] if isinstance(hoja, str) else wb.worksheets[hoja]
        for r_idx, fila in enumerate(ws.iter_rows(min_row=2)):
            if r_idx >= len(df):
                break
            for c_idx, celda in enumerate(fila):
                v = celda.value
                if c_idx < df.shape[1] and isinstance(v, (int, float)) and not isinstance(v, bool) and float(v).is_integer():
                    formato = str(celda.number_format or "")
                    if re.fullmatch(r"0{2,}", formato):
                        df.iat[r_idx, c_idx] = str(int(v)).zfill(len(formato))
        wb.close()
    except Exception:
        pass  # archivos .xls antiguos u otros formatos: se queda la lectura normal
    return df

def parsear_series(texto):
    """Convierte un texto con varias series (una por línea o separadas por coma o punto y coma) en una lista
    sin repetidas (sin distinguir mayúsculas), respetando el orden."""
    vistos, resultado = set(), []
    for parte in re.split(r"[\n,;]+", str(texto)):
        p = parte.strip()
        if p and p.upper() not in vistos:
            vistos.add(p.upper())
            resultado.append(p)
    return resultado

def mascara_serie(df, serie):
    """Coincidencia de series sin distinguir mayúsculas/minúsculas ni espacios en los extremos."""
    return df['Serie'].astype(str).str.strip().str.upper() == str(serie).strip().upper()

def serie_en_inventario(df, serie):
    return (not df.empty) and bool(mascara_serie(df, serie).any())

def quitar_serie(df, serie):
    return df[~mascara_serie(df, serie)].reset_index(drop=True)

def _fechas_a_datetime(serie):
    t = serie.astype(str).str.strip().str[:10]
    f = pd.to_datetime(t, errors="coerce", format="%Y-%m-%d")
    pend = f.isna() & t.ne("") & ~t.str.lower().isin(["nan", "nat", "none"])
    if pend.any():
        try:
            f.loc[pend] = pd.to_datetime(t[pend], errors="coerce", dayfirst=True, format="mixed")
        except Exception:
            pass
    return f

def lista_choferes(df_sol):
    """Choferes registrados (usuarios de chofer) más cualquier nombre que ya aparezca en la columna Ruta."""
    base = [str(c).strip() for c in CHOFERES_AUTORIZADOS.keys()]
    vistos = {c.lower() for c in base}
    extra = []
    if df_sol is not None and 'Ruta' in df_sol.columns:
        for r in df_sol['Ruta'].dropna().astype(str).str.strip().unique():
            if r and r.lower() not in vistos and r.lower() not in ("nan", "none"):
                extra.append(r)
                vistos.add(r.lower())
    return base + sorted(extra)

def filtro_solicitudes_status_fecha(prefijo, opciones_status):
    """Filtros de solicitudes: Status (con 'Todos') y fecha (sin filtro, un día o un rango).
    Devuelve (status, desde, hasta); desde/hasta son None si no se filtra por fecha."""
    c1, c2 = st.columns([1, 1])
    with c1:
        status_sel = st.selectbox("Filtrar por Status:", ["Todos"] + list(opciones_status), key=f"{prefijo}_status")
    with c2:
        modo = st.radio("Filtrar por fecha:", ["Sin filtro", "Un día", "Rango de fechas"], horizontal=True, key=f"{prefijo}_modo_fecha")
    d1, d2 = st.columns([1, 1])
    with d1:
        dia = st.date_input("Día:", value=date.today(), key=f"{prefijo}_dia")
    with d2:
        rango = st.date_input("Rango de fechas (desde - hasta):", value=(date.today() - timedelta(days=30), date.today()), key=f"{prefijo}_fecha_rango")
    desde = hasta = None
    if modo == "Un día":
        desde = hasta = dia
    elif modo == "Rango de fechas":
        if isinstance(rango, (tuple, list)):
            desde = rango[0] if len(rango) > 0 else None
            hasta = rango[1] if len(rango) > 1 else desde
        else:
            desde = hasta = rango
    return status_sel, desde, hasta

def aplicar_filtros_solicitudes(df, status_sel, desde, hasta):
    """Aplica el Status elegido y, si se activó, el rango de fechas. La fecha usada es la Fecha Entrega
    cuando la solicitud ya la tiene y, si no, la Fecha Recibido (p. ej. las pendientes)."""
    if status_sel and status_sel != "Todos" and 'Status' in df.columns:
        df = df[df['Status'].astype(str).str.strip().str.lower() == status_sel.strip().lower()]
    if desde is not None and hasta is not None:
        f_ent = _fechas_a_datetime(df['Fecha_Entregado']) if 'Fecha_Entregado' in df.columns else pd.Series(pd.NaT, index=df.index)
        f_rec = _fechas_a_datetime(df['Fecha_Recibido']) if 'Fecha_Recibido' in df.columns else pd.Series(pd.NaT, index=df.index)
        f = f_ent.where(f_ent.notna(), f_rec)
        df = df[(f >= pd.Timestamp(desde)) & (f <= pd.Timestamp(hasta))]
    return df


# =====================================================================
# RENDIMIENTO DE CHOFERES POR CATORCENA (de miércoles a martes)
# =====================================================================
STATUS_COMPLETADO = ["entregado", "transferido", "realizado", "levantado"]
TIPOS_SERVICIO = ["Entregas", "Levantamientos", "Reubicaciones", "Documentales"]
REFERENCIA_CATORCENA_DEFECTO = date(2025, 12, 31)  # un miércoles; se puede cambiar en la pantalla

def _tabla_simple(nombre, archivo, columnas):
    if db_activa():
        df = db_tabla(nombre)
    elif os.path.exists(archivo):
        try:
            df = pd.read_csv(archivo, dtype=str)
        except Exception:
            df = pd.DataFrame(columns=columnas)
    else:
        df = pd.DataFrame(columns=columnas)
    return limpiar_y_mapear_columnas(df, columnas).fillna("")

def _guardar_tabla_simple(nombre, archivo, columnas, df):
    if db_activa():
        return _guardar_db(nombre, df, columnas)
    try:
        df.reindex(columns=columnas).to_csv(archivo, index=False)
        return True
    except PermissionError:
        st.error(f"Error: no se pudo guardar porque el archivo '{archivo}' está abierto en Excel.")
        return False

def cargar_horas_extras():
    return _tabla_simple("horas_extras", HORAS_EXTRAS_FILE, COLUMNAS_HORAS_EXTRAS)

def guardar_horas_extras(df):
    return _guardar_tabla_simple("horas_extras", HORAS_EXTRAS_FILE, COLUMNAS_HORAS_EXTRAS, df)

def leer_config(clave, defecto=""):
    df = _tabla_simple("configuracion", CONFIG_FILE, COLUMNAS_CONFIG)
    fila = df[df["Clave"].astype(str) == clave]
    return str(fila.iloc[-1]["Valor"]) if not fila.empty else defecto

def guardar_config(clave, valor):
    df = _tabla_simple("configuracion", CONFIG_FILE, COLUMNAS_CONFIG)
    df = df[df["Clave"].astype(str) != clave]
    df = pd.concat([df, pd.DataFrame([{"Clave": clave, "Valor": str(valor)}])], ignore_index=True)
    return _guardar_tabla_simple("configuracion", CONFIG_FILE, COLUMNAS_CONFIG, df)

# ---- Parámetros que el administrador puede cambiar (apartado Configuración) ----
PARAMETROS_ORIGINALES = {"limite_horas_extras": 12, "umbral_rezago_dias": 40, "brecha_diagnostico": 10,
                         "edad_verde": 3, "edad_amarillo": 7}

def _cfg_entero(clave, defecto, minimo, maximo):
    try:
        v = int(float(leer_config(clave, defecto)))
    except (TypeError, ValueError):
        return defecto
    return min(max(v, minimo), maximo)

LIMITE_HORAS_EXTRAS = _cfg_entero("limite_horas_extras", 12, 1, 100)    # horas extras permitidas por catorcena
UMBRAL_ALERTA_DIAS = _cfg_entero("umbral_rezago_dias", 40, 31, 365)     # días sin movimiento para rezago crítico
BRECHA_DIAGNOSTICO = _cfg_entero("brecha_diagnostico", 10, 5, 50)       # puntos para «Revisar» / «Eficiente»
EDAD_VERDE = _cfg_entero("edad_verde", 3, 1, 15)                        # enfriadores en verde hasta X años
EDAD_AMARILLO = max(_cfg_entero("edad_amarillo", 7, 2, 30), EDAD_VERDE + 1)

# ---- Fecha y hora del último cambio guardado ----
try:
    from zoneinfo import ZoneInfo
    ZONA_LOCAL = ZoneInfo("America/Cancun")
except Exception:
    from datetime import timezone as _tz
    ZONA_LOCAL = _tz(timedelta(hours=-5))

def _ahora_local():
    return datetime.now(ZONA_LOCAL)

def registrar_actualizacion(nombre):
    """Guarda cuándo ocurrió el último cambio (como máximo una vez por minuto)."""
    if nombre in ("configuracion", "historial"):
        return
    try:
        ahora = _ahora_local()
        previo = leer_config("ultima_actualizacion", "")
        try:
            ult = datetime.strptime(previo, "%Y-%m-%d %H:%M").replace(tzinfo=ZONA_LOCAL)
        except ValueError:
            ult = None
        if ult is None or (ahora - ult).total_seconds() >= 60:
            guardar_config("ultima_actualizacion", ahora.strftime("%Y-%m-%d %H:%M"))
    except Exception:
        pass

def texto_actualizacion():
    """(texto, antiguo) para los encabezados: fecha y hora del último cambio guardado."""
    ahora = _ahora_local().replace(tzinfo=None)
    dt = None
    try:
        dt = datetime.strptime(leer_config("ultima_actualizacion", ""), "%Y-%m-%d %H:%M")
    except ValueError:
        try:   # todavía no hay registro: se usa el último movimiento de la bitácora
            f = pd.to_datetime(cargar_historial()["Fecha_Hora"], errors="coerce", dayfirst=True).max()
            dt = None if pd.isna(f) else f.to_pydatetime()
        except Exception:
            dt = None
    if dt is None:
        return "Sin registro de actualización", True
    dias = (ahora.date() - dt.date()).days
    texto = f"Datos al {dt:%d/%m/%Y %H:%M}"
    if dias >= 1:
        texto += f" · hace {dias} día{'s' if dias != 1 else ''}"
    return texto, dias >= 1

def referencia_catorcena():
    """Fecha (siempre un miércoles) desde la que se cuentan las catorcenas de 14 días."""
    try:
        ref = datetime.strptime(leer_config("catorcena_referencia", ""), "%Y-%m-%d").date()
    except ValueError:
        ref = REFERENCIA_CATORCENA_DEFECTO
    return ref - timedelta(days=(ref.weekday() - 2) % 7)

def inicio_catorcena(fecha, ref):
    return ref + timedelta(days=14 * ((fecha - ref).days // 14))

def _clasificar_servicios(df_sol, inicio, fin):
    """Solicitudes cuya Fecha Entrega cae en la catorcena, con chofer (columna Ruta), estado y tipo de servicio."""
    d = df_sol.copy()
    d['_f'] = _fechas_a_datetime(d['Fecha_Entregado'])
    d = d[(d['_f'] >= pd.Timestamp(inicio)) & (d['_f'] <= pd.Timestamp(fin))].copy()
    ruta = d['Ruta'].fillna("").astype(str).str.strip()
    sin_ruta = int(ruta.isin(["", "nan", "None"]).sum())
    d = d[~ruta.isin(["", "nan", "None"])].copy()
    d['Chofer'] = ruta[d.index]
    est = d['Status'].astype(str).str.strip().str.lower()
    d['_completada'] = est.isin(STATUS_COMPLETADO)
    d['_cancelada'] = est == "cancelado"
    mov = d['Movimiento'].astype(str).str.lower()
    doc = d['Proyecto'].astype(str).str.strip().str.lower() == "documental"
    d['_tipo'] = ["Documentales" if es_doc else ("Levantamientos" if "levant" in m else ("Reubicaciones" if "reubic" in m else "Entregas"))
                  for m, es_doc in zip(mov, doc)]
    return d, sin_ruta

def _unificar_choferes(d, choferes_base):
    """Usa el nombre tal como está registrado en los usuarios de choferes (sin importar mayúsculas)."""
    mapa = {str(c).strip().lower(): str(c).strip() for c in choferes_base}
    d = d.copy()
    d['Chofer'] = d['Chofer'].map(lambda r: mapa.get(str(r).strip().lower(), str(r).strip()))
    return d

def _resumen_periodo(d, choferes_base):
    d = _unificar_choferes(d, choferes_base)
    nombres = list(dict.fromkeys([str(c).strip() for c in choferes_base] + list(d['Chofer'].unique())))
    r = pd.DataFrame(index=nombres)
    r['Asignadas'] = d.groupby('Chofer').size().reindex(nombres, fill_value=0)
    comp = d[d['_completada']]
    r['Completadas'] = comp.groupby('Chofer').size().reindex(nombres, fill_value=0)
    por_tipo = comp.groupby(['Chofer', '_tipo']).size().unstack(fill_value=0).reindex(index=nombres, columns=TIPOS_SERVICIO, fill_value=0)
    for t in TIPOS_SERVICIO:
        r[t] = por_tipo[t]
    r['Canceladas'] = d[d['_cancelada']].groupby('Chofer').size().reindex(nombres, fill_value=0)
    r['Pendientes'] = r['Asignadas'] - r['Completadas'] - r['Canceladas']
    base_cumpl = (r['Asignadas'] - r['Canceladas']).where(lambda x: x > 0)
    r['% Cumplimiento'] = (r['Completadas'] / base_cumpl * 100).fillna(0).round(1)
    r['Días con actividad'] = comp.groupby('Chofer')['_f'].nunique().reindex(nombres, fill_value=0)
    r['Promedio por día'] = (r['Completadas'] / r['Días con actividad'].where(lambda x: x > 0)).fillna(0).round(1)
    return r, d

def calcular_rendimiento(df_sol, inicio, fin, choferes_base, df_he):
    """Devuelve (resumen por chofer, servicios completados por día, solicitudes del periodo, solicitudes sin chofer asignado)."""
    d, sin_ruta = _clasificar_servicios(df_sol, inicio, fin)
    r, d = _resumen_periodo(d, choferes_base)
    ini_ant, fin_ant = inicio - timedelta(days=14), inicio - timedelta(days=1)
    d_ant, _ = _clasificar_servicios(df_sol, ini_ant, fin_ant)
    r_ant, _ = _resumen_periodo(d_ant, list(r.index))
    r['Anterior'] = r_ant['Completadas'].reindex(r.index, fill_value=0)
    r['Variación'] = r['Completadas'] - r['Anterior']
    horas = {}
    if df_he is not None and not df_he.empty:
        he = df_he[df_he['Catorcena_Inicio'].astype(str) == inicio.isoformat()].copy()
        he['_h'] = pd.to_numeric(he['Horas_Extras'], errors='coerce').fillna(0)
        he['_c'] = he['Chofer'].astype(str).str.strip().str.lower()
        horas = he.groupby('_c')['_h'].sum().to_dict()
    r['Horas extras'] = [round(float(horas.get(str(c).strip().lower(), 0)), 1) for c in r.index]
    tot_c, tot_h = float(r['Completadas'].sum()), float(r['Horas extras'].sum())
    r['% de servicios'] = (r['Completadas'] / tot_c * 100).round(1) if tot_c > 0 else 0.0
    r['% de horas extras'] = (r['Horas extras'] / tot_h * 100).round(1) if tot_h > 0 else 0.0
    r['Servicios por hora extra'] = (r['Completadas'] / r['Horas extras'].where(lambda x: x > 0)).round(2)
    r['Horas extras por servicio'] = (r['Horas extras'] / r['Completadas'].where(lambda x: x > 0)).round(2)
    r['Horas sobre el límite'] = (r['Horas extras'] - LIMITE_HORAS_EXTRAS).clip(lower=0).round(1)
    brecha = r['% de horas extras'] - r['% de servicios']
    if tot_h > 0:
        # Revisar: su parte de horas extras supera a su parte de servicios, o rebasó el límite permitido por catorcena
        r['Diagnóstico'] = [
            "Revisar" if (b >= BRECHA_DIAGNOSTICO or h > LIMITE_HORAS_EXTRAS) else ("Eficiente" if b <= -BRECHA_DIAGNOSTICO else "Equilibrado")
            for b, h in zip(brecha, r['Horas extras'])
        ]
    else:
        r['Diagnóstico'] = "Sin horas extras"
    r = r.sort_values(['Completadas', '% Cumplimiento', 'Promedio por día'], ascending=False)
    r.insert(0, 'Posición', r['Completadas'].rank(method='min', ascending=False).astype(int))
    r.index.name = 'Chofer'
    r = r.reset_index()
    comp = d[d['_completada']].copy()
    comp['Día'] = comp['_f'].dt.date
    diario = comp.groupby(['Chofer', 'Día', '_tipo']).size().unstack(fill_value=0).reindex(columns=TIPOS_SERVICIO, fill_value=0).reset_index()
    diario['Total'] = diario[TIPOS_SERVICIO].sum(axis=1)
    return r, diario, d, sin_ruta

def generar_pdf_rendimiento(resumen, diario, inicio, fin, modo="general", choferes=None):
    """PDF imprimible. modo='general': ranking de todos los choferes. modo='individual': una hoja por chofer."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics.charts.barcharts import VerticalBarChart

    naranja, azul, gris = colors.HexColor("#D95F00"), colors.HexColor("#1F2937"), colors.HexColor("#F3F4F6")
    estilos = getSampleStyleSheet()
    e_titulo = ParagraphStyle("t", parent=estilos["Title"], textColor=azul, fontSize=20, leading=24, alignment=0, spaceAfter=2)
    e_sub = ParagraphStyle("s", parent=estilos["Normal"], textColor=colors.HexColor("#4B5563"), fontSize=11, spaceAfter=10)
    e_h2 = ParagraphStyle("h2", parent=estilos["Heading2"], textColor=azul, fontSize=13, spaceBefore=10, spaceAfter=4)
    e_nota = ParagraphStyle("n", parent=estilos["Normal"], textColor=colors.HexColor("#6B7280"), fontSize=8, leading=10)
    periodo = f"Catorcena del {inicio:%d/%m/%Y} al {fin:%d/%m/%Y}"
    generado = f"Generado el {datetime.now():%d/%m/%Y %H:%M}"
    notas = ("Completadas: servicios con estatus Entregado, Transferido, Realizado o Levantado y fecha de entrega dentro de la catorcena. "
             "Documentales: solicitudes de proyecto Documental. % Cumplimiento = Completadas / (Asignadas - Canceladas). "
             "Prom/día = Completadas / días con actividad. vs ant. = diferencia de Completadas contra la catorcena anterior.")

    def _tabla(datos, anchos, encabezado=True, alinear_derecha_desde=1, tam=8.5):
        t = Table(datos, colWidths=anchos, repeatRows=1 if encabezado else 0)
        estilo = [("FONTSIZE", (0, 0), (-1, -1), tam), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D1D5DB")),
                  ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (alinear_derecha_desde, 0), (-1, -1), "CENTER"),
                  ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        if encabezado:
            estilo += [("BACKGROUND", (0, 0), (-1, 0), naranja), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                       ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
            for i in range(1, len(datos)):
                if i % 2 == 0:
                    estilo.append(("BACKGROUND", (0, i), (-1, i), gris))
        t.setStyle(TableStyle(estilo))
        return t

    def _fmt(v):
        return f"{v:g}" if isinstance(v, float) else str(v)

    buf = io.BytesIO()
    elementos = []
    if modo == "general":
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.2*cm, rightMargin=1.2*cm, topMargin=1.2*cm, bottomMargin=1.2*cm,
                                title="Rendimiento de Choferes")
        elementos += [Paragraph("Rendimiento de Choferes", e_titulo), Paragraph(f"{periodo} (de miércoles a martes) · {generado}", e_sub)]
        enc = ["Pos.", "Chofer", "Asign.", "Compl.", "Entregas", "Levant.", "Reubic.", "Docum.", "Cancel.", "Pend.", "% Cumpl.", "Días", "Prom/día", "Hrs extra", "vs ant."]
        filas = [enc]
        for _, f in resumen.iterrows():
            var = int(f['Variación'])
            filas.append([int(f['Posición']), str(f['Chofer']).upper(), int(f['Asignadas']), int(f['Completadas']), int(f['Entregas']),
                          int(f['Levantamientos']), int(f['Reubicaciones']), int(f['Documentales']), int(f['Canceladas']), int(f['Pendientes']),
                          f"{f['% Cumplimiento']:g}%", int(f['Días con actividad']), _fmt(float(f['Promedio por día'])),
                          _fmt(float(f['Horas extras'])), f"{var:+d}" if var else "0"])
        tot = resumen[["Asignadas", "Completadas", "Entregas", "Levantamientos", "Reubicaciones", "Documentales", "Canceladas", "Pendientes"]].sum()
        filas.append(["", "TOTAL", int(tot['Asignadas']), int(tot['Completadas']), int(tot['Entregas']), int(tot['Levantamientos']),
                      int(tot['Reubicaciones']), int(tot['Documentales']), int(tot['Canceladas']), int(tot['Pendientes']), "", "", "",
                      _fmt(float(resumen['Horas extras'].sum())), ""])
        anchos = [1.2, 4.2, 1.6, 1.7, 1.7, 1.7, 1.7, 1.7, 1.7, 1.5, 1.9, 1.3, 1.8, 1.8, 1.5]
        tabla = _tabla(filas, [a*cm for a in anchos], alinear_derecha_desde=2)
        tabla.setStyle(TableStyle([("FONTNAME", (0, len(filas)-1), (-1, len(filas)-1), "Helvetica-Bold"),
                                   ("BACKGROUND", (0, len(filas)-1), (-1, len(filas)-1), colors.HexColor("#FDE68A")),
                                   ("ALIGN", (1, 1), (1, -1), "LEFT")]))
        elementos += [tabla, Spacer(1, 10), Paragraph("Servicios completados por chofer", e_h2)]
        if len(resumen):
            dib = Drawing(24*cm, 5.2*cm)
            graf = VerticalBarChart()
            graf.x, graf.y, graf.width, graf.height = 40, 25, 24*cm - 80, 5.2*cm - 40
            graf.data = [list(resumen['Completadas'].astype(int))]
            graf.categoryAxis.categoryNames = [str(c).upper() for c in resumen['Chofer']]
            graf.categoryAxis.labels.fontSize = 8
            graf.valueAxis.valueMin = 0
            graf.valueAxis.labels.fontSize = 8
            graf.bars[0].fillColor = naranja
            graf.bars[0].strokeColor = None
            graf.barWidth = 28
            graf.groupSpacing = 40
            graf.barLabelFormat = "%d"
            graf.barLabels.fontSize = 8
            graf.barLabels.nudge = 7
            dib.add(graf)
            elementos.append(dib)
        if float(resumen['Horas extras'].sum()) > 0:
            elementos.append(Paragraph("Horas extras contra rendimiento", e_h2))
            filas_h = [["Chofer", "Completadas", "% de servicios", "Hrs extra", "% de hrs extra", "Servicios por hr extra", "Hrs extra por servicio", "Diagnóstico"]]
            for _, f in resumen.iterrows():
                sph = "—" if pd.isna(f['Servicios por hora extra']) else _fmt(float(f['Servicios por hora extra']))
                hps = "—" if pd.isna(f['Horas extras por servicio']) else _fmt(float(f['Horas extras por servicio']))
                filas_h.append([str(f['Chofer']).upper(), int(f['Completadas']), f"{f['% de servicios']:g}%", _fmt(float(f['Horas extras'])),
                                f"{f['% de horas extras']:g}%", sph, hps, str(f['Diagnóstico'])])
            th = _tabla(filas_h, [4.2*cm, 2.6*cm, 2.8*cm, 2.2*cm, 2.8*cm, 3.6*cm, 3.6*cm, 3.2*cm], alinear_derecha_desde=1)
            colores_d = {"Revisar": colors.HexColor("#FEE2E2"), "Eficiente": colors.HexColor("#DCFCE7"), "Equilibrado": colors.HexColor("#FEF9C3")}
            _hrs_lista = resumen['Horas extras'].tolist()
            th.setStyle(TableStyle([("BACKGROUND", (7, i), (7, i), colores_d.get(filas_h[i][7], colors.white)) for i in range(1, len(filas_h))]
                                   + [("TEXTCOLOR", (3, i), (3, i), colors.HexColor("#B91C1C")) for i in range(1, len(filas_h)) if _hrs_lista[i - 1] > LIMITE_HORAS_EXTRAS]
                                   + [("ALIGN", (0, 1), (0, -1), "LEFT")]))
            elementos += [th, Paragraph(f"Revisar: su parte de las horas extras del equipo supera en {BRECHA_DIAGNOSTICO} puntos o más su parte de los servicios, "
                                        f"o rebasó el límite permitido de {LIMITE_HORAS_EXTRAS} horas extras por catorcena (en rojo). "
                                        "Eficiente: ocurre lo contrario. Equilibrado: están parejas.", e_nota)]
        elementos += [Spacer(1, 6), Paragraph(notas, e_nota)]
        doc.build(elementos)
        return buf.getvalue()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8*cm, rightMargin=1.8*cm, topMargin=1.6*cm, bottomMargin=1.6*cm,
                            title="Hoja de rendimiento")
    lista = [c for c in (choferes or list(resumen['Chofer'])) if c in set(resumen['Chofer'])]
    total_choferes = len(resumen)
    prom_equipo = resumen[TIPOS_SERVICIO + ["Completadas"]].mean()
    for n, nombre in enumerate(lista):
        f = resumen[resumen['Chofer'] == nombre].iloc[0]
        elementos += [Paragraph("Hoja de rendimiento", e_titulo), Paragraph(f"<b>{str(nombre).upper()}</b> · {periodo} · {generado}", e_sub)]
        var = int(f['Variación'])
        kpis = [["Posición", "Completadas", "% Cumplimiento", "Promedio por día"],
                [f"{int(f['Posición'])}.º de {total_choferes}", int(f['Completadas']), f"{f['% Cumplimiento']:g}%", _fmt(float(f['Promedio por día']))],
                ["Días con actividad", "Horas extras", "vs catorcena anterior", "Canceladas / Pendientes"],
                [int(f['Días con actividad']), _fmt(float(f['Horas extras'])), f"{var:+d}" if var else "0", f"{int(f['Canceladas'])} / {int(f['Pendientes'])}"]]
        tk = Table(kpis, colWidths=[4.35*cm]*4)
        tk.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 10), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                ("BACKGROUND", (0, 0), (-1, 0), naranja), ("BACKGROUND", (0, 2), (-1, 2), naranja),
                                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("TEXTCOLOR", (0, 2), (-1, 2), colors.white),
                                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
                                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"), ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
                                ("FONTSIZE", (0, 1), (-1, 1), 14), ("FONTSIZE", (0, 3), (-1, 3), 14),
                                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D1D5DB")),
                                ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        elementos.append(tk)
        if float(resumen['Horas extras'].sum()) > 0:
            sph = "—" if pd.isna(f['Servicios por hora extra']) else _fmt(float(f['Servicios por hora extra']))
            prom_sph = resumen['Completadas'].sum() / resumen['Horas extras'].sum()
            elementos.append(Paragraph("Horas extras contra servicios", e_h2))
            th = _tabla([["Horas\nextras", "% de las horas\nextras del equipo", "% de los servicios\ndel equipo", "Servicios por\nhora extra", "Diagnóstico"],
                         [_fmt(float(f['Horas extras'])), f"{f['% de horas extras']:g}%", f"{f['% de servicios']:g}%",
                          f"{sph} (equipo: {prom_sph:.2f})", str(f['Diagnóstico'])]],
                        [2.6*cm, 3.6*cm, 3.6*cm, 4.0*cm, 3.6*cm], alinear_derecha_desde=0, tam=9.5)
            elementos.append(th)
            elementos.append(Paragraph(f"Límite permitido: {LIMITE_HORAS_EXTRAS} horas extras por catorcena.", e_nota))
        elementos.append(Paragraph("Servicios completados por tipo", e_h2))
        total = max(int(f['Completadas']), 1)
        filas_t = [["Tipo de servicio", "Cantidad", "% del total", "Promedio del equipo"]]
        for t in TIPOS_SERVICIO:
            filas_t.append([t, int(f[t]), f"{int(f[t]) / total * 100:.0f}%" if int(f['Completadas']) else "0%", _fmt(round(float(prom_equipo[t]), 1))])
        filas_t.append(["Total", int(f['Completadas']), "100%" if int(f['Completadas']) else "0%", _fmt(round(float(prom_equipo['Completadas']), 1))])
        tt = _tabla(filas_t, [6*cm, 3.5*cm, 3.5*cm, 4.3*cm], tam=10)
        tt.setStyle(TableStyle([("FONTNAME", (0, len(filas_t)-1), (-1, len(filas_t)-1), "Helvetica-Bold"), ("ALIGN", (0, 1), (0, -1), "LEFT")]))
        elementos += [tt, Paragraph("Servicios completados por día", e_h2)]
        dd = diario[diario['Chofer'] == nombre].sort_values('Día')
        filas_d = [["Fecha", "Entregas", "Levant.", "Reubic.", "Docum.", "Total"]]
        for _, r_ in dd.iterrows():
            filas_d.append([f"{r_['Día']:%d/%m/%Y}", int(r_['Entregas']), int(r_['Levantamientos']), int(r_['Reubicaciones']), int(r_['Documentales']), int(r_['Total'])])
        if len(filas_d) == 1:
            filas_d.append(["Sin servicios completados en la catorcena", "", "", "", "", ""])
        td = _tabla(filas_d, [5.5*cm, 2.4*cm, 2.4*cm, 2.4*cm, 2.4*cm, 2.2*cm], tam=10)
        elementos += [td, Spacer(1, 10), Paragraph(notas, e_nota)]
        if n < len(lista) - 1:
            elementos.append(PageBreak())
    doc.build(elementos)
    return buf.getvalue()

def calcular_dias_sin_movimiento(df):
    if df.empty:
        return df
    df_calc = df.copy()
    fechas = pd.to_datetime(df_calc['Ultimo_Movimiento'].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
    dias = (pd.Timestamp(datetime.now().date()) - fechas).dt.days
    df_calc['Días sin movimiento'] = dias.clip(lower=0).fillna(0).astype(int)
    return df_calc

def colorear_ubicaciones(val):
    val_lower = str(val).strip()
    if val_lower in ["En almacén de Comodatos", "En almacén de Publicidad"]:
        return 'background-color: #d1fae5; color: #065f46; font-weight: 500;'
    elif val_lower == "En patios":
        return 'background-color: #fef3c7; color: #92400e; font-weight: 500;'
    elif val_lower == "En proceso de Baja":
        return 'background-color: #fee2e2; color: #991b1b; font-weight: 500;'
    elif val_lower == "En taller":
        return 'background-color: #ffedd5; color: #9a3412; font-weight: 500;'
    elif val_lower in ["Uso Interno", "Asignado a Cliente"]:
        return 'background-color: #dbeafe; color: #1e40af; font-weight: 500;'
    return ''

def _edad_anio(val):
    try:
        return date.today().year - int(float(val))
    except (ValueError, TypeError):
        return None

def colorear_anio(val):
    """Verde: hasta EDAD_VERDE años. Amarillo: hasta EDAD_AMARILLO. Rojo: más (contando desde el año actual)."""
    edad = _edad_anio(val)
    if edad is None:
        return ''
    if edad <= EDAD_VERDE:
        return 'background-color: #dcfce7; color: #166534; font-weight: bold;'
    if edad <= EDAD_AMARILLO:
        return 'background-color: #fef9c3; color: #854d0e; font-weight: bold;'
    return 'background-color: #fee2e2; color: #991b1b; font-weight: bold;'

def color_anio_hex(val):
    edad = _edad_anio(val)
    if edad is None:
        return '#9CA3AF'
    return '#16A34A' if edad <= EDAD_VERDE else ('#EAB308' if edad <= EDAD_AMARILLO else '#DC2626')

def grafica_anios(df, titulo):
    conteo = df['Año'].fillna("").astype(str).replace("", "Sin año").value_counts()
    orden = sorted(conteo.index, key=lambda a: (1, 0) if a == "Sin año" else (0, int(a)))
    fig = go.Figure(go.Bar(x=[a.lower() for a in orden], y=[int(conteo[a]) for a in orden], marker_color=[color_anio_hex(a) for a in orden],
                           text=[int(conteo[a]) for a in orden], textposition="outside"))
    fig.update_xaxes(type="category")
    return _estilo_grafica(fig, titulo, 340)

def rango_anio_solicitado(anio):
    """Rango de antigüedad de un año de fabricación: Nuevos (año presente), Menos de 3, Entre 3 y 5 o Más de 5 años."""
    edad = _edad_anio(anio)
    if edad is None:
        return ""
    if edad <= 0:
        return RANGOS_ANIO_SOLICITADO[0]
    if edad < 3:
        return RANGOS_ANIO_SOLICITADO[1]
    if edad <= 5:
        return RANGOS_ANIO_SOLICITADO[2]
    return RANGOS_ANIO_SOLICITADO[3]

_COLORES_RANGO = {"Nuevos": "#16A34A", "Reciente": "#84CC16", "Menor a 5 años": "#EAB308", "Mayor a 5 años": "#DC2626"}

def colorear_rango_anio(val):
    return {"Nuevos": 'background-color: #dcfce7; color: #166534; font-weight: bold;',
            "Reciente": 'background-color: #ecfccb; color: #3f6212; font-weight: bold;',
            "Menor a 5 años": 'background-color: #fef9c3; color: #854d0e; font-weight: bold;',
            "Mayor a 5 años": 'background-color: #fee2e2; color: #991b1b; font-weight: bold;'}.get(str(val), '')

def grafica_rangos(df, columna, titulo):
    conteo = df[columna].fillna("").astype(str).replace("", "Sin especificar").value_counts()
    orden = [r for r in RANGOS_ANIO_SOLICITADO + ["Sin especificar"] if r in conteo.index]
    fig = go.Figure(go.Bar(x=[r.lower() for r in orden], y=[int(conteo[r]) for r in orden], marker_color=[_COLORES_RANGO.get(r, "#9CA3AF") for r in orden],
                           text=[int(conteo[r]) for r in orden], textposition="outside"))
    fig.update_xaxes(type="category")
    return _estilo_grafica(fig, titulo, 340)

def colorear_dias(val):
    try:
        if float(val) > UMBRAL_ALERTA_DIAS:
            return 'background-color: #fee2e2; color: #991b1b; font-weight: bold;'
    except (ValueError, TypeError):
        pass
    return ''

df_inv = cargar_datos()

# --- GESTIÓN DE SESIÓN EN LA BARRA LATERAL ---
for _k, _def in [('autenticado', False), ('es_chofer', False), ('es_gerente', False),
                 ('usuario_actual', ""), ('nombre_chofer', "")]:
    if _k not in st.session_state:
        st.session_state[_k] = _def

if st.session_state['autenticado'] or st.session_state['es_gerente'] or st.session_state['es_chofer']:
    _ahora_s = time.time()
    _limite_s = SESION_MINUTOS["chofer" if st.session_state['es_chofer'] else "admin"] * 60
    if _ahora_s - st.session_state.get('_ultima_actividad', _ahora_s) > _limite_s:
        _cerrar_sesion()
        st.session_state['_sesion_expirada'] = True
    else:
        st.session_state['_ultima_actividad'] = _ahora_s

st.sidebar.markdown('<div class="side-brand"><div class="t">Capacidades</div><div class="s">Control de inventario</div></div>', unsafe_allow_html=True)
st.sidebar.markdown("---")
if ENTORNO == "prueba":
    st.sidebar.markdown('<div class="entorno-prueba">ENTORNO DE PRUEBA<span>Los cambios no afectan los datos reales</span></div>', unsafe_allow_html=True)
if st.session_state.pop('_sesion_expirada', False):
    alerta_lateral("aviso", "Tu sesión se cerró por inactividad. Vuelve a ingresar.", barra=True)

# --- FILTRO GLOBAL GERENCIAL / OPERATIVO ---
filtro_global_canal = "Todos"
filtro_global_jefe = "Todos"

if st.session_state['autenticado'] or st.session_state['es_gerente']:
    rol_etiqueta = "Admin" if st.session_state['autenticado'] else "Gerencia"
    st.sidebar.markdown(
        f'<div class="session-chip"><span class="dot"></span><b>{st.session_state["usuario_actual"]}</b>'
        f'<span class="role-badge">{rol_etiqueta}</span></div>',
        unsafe_allow_html=True
    )

    # Espacio reservado en la barra lateral: los filtros globales se dibujan aquí solo si el menú es Dashboard Ejecutivo
    ph_filtros_globales = st.sidebar.container()

    # Menú agrupado por categorías para reducir la carga visual
    if st.session_state['autenticado']:
        categorias_menu = {
            "Gerencia y Análisis": [
                "Dashboard Ejecutivo",
                "Rendimiento de Choferes",
                "Estadía"
            ],
            "Operación Diaria": [
                "Equipos Disponibles",
                "Solicitudes Diarias",
                "Necesidades de Taller"
            ],
            "Gestión y Movimientos": [
                "Inventario General",
                "Solicitudes",
                "Levantamientos",
                "Registrar Entrada",
                "Registrar Salida",
                "Editar / Eliminar"
            ],
            "Catálogos y Bitácora": [
                "Catálogo de Equipos",
                "Historial de Movimientos",
                "Exportar a Excel",
                "Configuración"
            ]
        }
    else:
        # Menú exclusivo para Gerentes (100% consulta, sin vistas de captura/edición)
        categorias_menu = {
            "Gerencia y Análisis": [
                "Dashboard Ejecutivo",
                "Rendimiento de Choferes",
                "Estadía",
                "Exportar a Excel"
            ],
            "Consulta Operativa": [
                "Equipos Disponibles",
                "Solicitudes Diarias",
                "Necesidades de Taller",
                "Inventario General",
                "Catálogo de Equipos"
            ]
        }

    cat_sel = st.sidebar.selectbox("Módulo:", list(categorias_menu.keys()), key="nav_categoria")
    menu = st.sidebar.radio(
        "Sección:",
        categorias_menu[cat_sel],
        format_func=_etiqueta_menu,
        key="nav_seccion",
        label_visibility="collapsed"
    )

    # Filtros Globales de Consulta: solo visibles (y activos) en el Dashboard Ejecutivo
    if menu == "Dashboard Ejecutivo":
        with ph_filtros_globales.expander(":material/public: Filtros Globales del Dashboard", expanded=False):
            canales_glob = ["Todos"] + [c for c in OPCIONES_CANALES_SOL if c not in ["Otro", "Uso Interno", "Eventos Especiales", "Cedis"]]
            df_sol_tmp = cargar_solicitudes()
            jefes_glob = ["Todos"] + sorted({
                str(j).strip() for j in df_sol_tmp['Jefe_de_Venta'].dropna()
                if str(j).strip() and str(j).strip().lower() != "nan"
            }) if not df_sol_tmp.empty else ["Todos"]
            # Streamlit borra el valor de un filtro cuando no se dibuja; se restaura al volver al Dashboard
            for _kf, _opciones in (("glob_canal", canales_glob), ("glob_jefe", jefes_glob)):
                _guardado = st.session_state.get("_keep_" + _kf)
                if _kf not in st.session_state and _guardado in _opciones:
                    st.session_state[_kf] = _guardado
            filtro_global_canal = st.selectbox("Canal Global:", canales_glob, key="glob_canal")
            filtro_global_jefe = st.selectbox("Jefe de Venta:", jefes_glob, key="glob_jefe")
            st.session_state["_keep_glob_canal"] = filtro_global_canal
            st.session_state["_keep_glob_jefe"] = filtro_global_jefe

    if st.sidebar.button("Cerrar sesión"):
        _cerrar_sesion()
        st.rerun()

elif st.session_state['es_chofer']:
    st.sidebar.markdown(f'<div class="session-chip"><span class="dot"></span>Chofer en ruta: <b>{st.session_state["nombre_chofer"]}</b></div>', unsafe_allow_html=True)
    # Menú exclusivo para Choferes (solo Solicitudes Diarias)
    menu = st.sidebar.radio(
        "Menú de Chofer",
        [
            "Solicitudes Diarias"
        ],
        format_func=_etiqueta_menu,
        key="nav_chofer",
        label_visibility="collapsed"
    )
    if st.sidebar.button("Cerrar sesión"):
        _cerrar_sesion()
        st.rerun()

else:
    # Menú para usuarios generales (Público)
    menu = st.sidebar.radio(
        "Menú de Navegación",
        [
            "Equipos Disponibles",
            "Estadía",
            "Necesidades de Taller",
            "Solicitudes Diarias",
            "Catálogo de Equipos"
        ],
        format_func=_etiqueta_menu,
        key="nav_publico",
        label_visibility="collapsed"
    )
    
    st.sidebar.markdown("---")
    st.sidebar.markdown(f'<div class="acceso-card">{svg_icono("usuario", 18)}Acceso al sistema</div>', unsafe_allow_html=True)
    
    tipo_acceso = st.sidebar.radio("Tipo de Acceso:", ["Gerencia", "Administrativo", "Chofer en Ruta"], horizontal=True)
    if not USUARIOS_AUTORIZADOS and not CHOFERES_AUTORIZADOS and not GERENTES_AUTORIZADOS:
        alerta_lateral("aviso", "Credenciales no configuradas. Revise el archivo .streamlit/secrets.toml.", barra=True)
    elif tipo_acceso == "Gerencia" and not GERENTES_AUTORIZADOS:
        alerta_lateral("aviso", "No hay credenciales de gerencia configuradas. Agrega la sección [usuarios_gerente] en Secrets.", barra=True)
    
    if tipo_acceso == "Gerencia":
        with st.sidebar.form("form_login_gerente"):
            ger_input = st.text_input("Usuario Gerencia:", value="Gerentes").strip()
            pass_ger = st.text_input("Contraseña:", type="password").strip()
            btn_login_ger = st.form_submit_button("Ingresar como Gerente")
            
            if btn_login_ger:
                _min_bloq = login_bloqueado("gerente", ger_input)
                if _min_bloq:
                    alerta_lateral("error", f"Demasiados intentos fallidos. Intenta de nuevo en {_min_bloq} minuto(s).")
                elif _credencial_valida(GERENTES_AUTORIZADOS, ger_input, pass_ger):
                    limpiar_fallos("gerente", ger_input)
                    st.session_state['_ultima_actividad'] = time.time()
                    st.session_state['es_gerente'] = True
                    st.session_state['usuario_actual'] = ger_input
                    alerta_lateral("ok", "¡Bienvenido a Vista Gerencial!")
                    st.rerun()
                else:
                    registrar_fallo("gerente", ger_input)
                    time.sleep(1)
                    alerta_lateral("error", "Usuario o contraseña de gerencia incorrectos.")
    elif tipo_acceso == "Administrativo":
        with st.sidebar.form("form_login_admin"):
            user_input = st.text_input("Usuario Admin:").strip()
            pass_input = st.text_input("Contraseña Admin:", type="password").strip()
            btn_login = st.form_submit_button("Iniciar Sesión Admin")
            
            if btn_login:
                _min_bloq = login_bloqueado("admin", user_input)
                if _min_bloq:
                    alerta_lateral("error", f"Demasiados intentos fallidos. Intenta de nuevo en {_min_bloq} minuto(s).")
                elif _credencial_valida(USUARIOS_AUTORIZADOS, user_input, pass_input):
                    limpiar_fallos("admin", user_input)
                    st.session_state['_ultima_actividad'] = time.time()
                    st.session_state['autenticado'] = True
                    st.session_state['usuario_actual'] = user_input
                    alerta_lateral("ok", "¡Acceso administrativo concedido!")
                    st.rerun()
                else:
                    registrar_fallo("admin", user_input)
                    time.sleep(1)
                    alerta_lateral("error", "Usuario o contraseña incorrectos.")
    else:
        with st.sidebar.form("form_login_chofer"):
            chofer_input = st.text_input("Usuario Chofer:").strip()
            pass_chofer = st.text_input("Contraseña Chofer:", type="password").strip()
            btn_login_ch = st.form_submit_button("Iniciar Sesión Chofer")
            
            if btn_login_ch:
                _min_bloq = login_bloqueado("chofer", chofer_input)
                if _min_bloq:
                    alerta_lateral("error", f"Demasiados intentos fallidos. Intenta de nuevo en {_min_bloq} minuto(s).")
                elif _credencial_valida(CHOFERES_AUTORIZADOS, chofer_input, pass_chofer):
                    limpiar_fallos("chofer", chofer_input)
                    st.session_state['_ultima_actividad'] = time.time()
                    st.session_state['es_chofer'] = True
                    st.session_state['nombre_chofer'] = chofer_input
                    st.session_state['usuario_actual'] = f"Chofer ({chofer_input})"
                    alerta_lateral("ok", f"¡Bienvenido, {chofer_input}!")
                    st.rerun()
                else:
                    registrar_fallo("chofer", chofer_input)
                    time.sleep(1)
                    alerta_lateral("error", "Usuario o contraseña de chofer incorrectos.")

# Aplicar filtro global de Canal al dataframe de inventario si está activo
if filtro_global_canal != "Todos" and not df_inv.empty:
    df_inv = df_inv[df_inv['Canal'] == filtro_global_canal].copy()

# Pie de página fijo al fondo de la barra lateral (Copyright)
st.sidebar.markdown(
    """<div class='side-foot'><hr style='border-color: rgba(255,255,255,.25); margin: 0 0 10px 0;'>
    <p style='text-align: center; font-size: 12px; color: rgba(255,255,255,.75); line-height: 1.4; margin-bottom: 10px;'>
    <b>Desarrollado y diseñado por:</b><br>
    Eduardo Rivera Chulin<br><br>
    © 2026 Bepensa / Coca-Cola.<br>
    Todos los derechos reservados.
    </p></div>""",
    unsafe_allow_html=True
)

if st.session_state.get("_ultimo_menu") != menu:
    for _kv in [k for k in st.session_state if str(k).startswith(("_vista_", "_bloqueo_"))]:
        del st.session_state[_kv]
    st.session_state["_ultimo_menu"] = menu
if ENTORNO == "prueba":
    st.markdown('<div class="franja-prueba">ENTORNO DE PRUEBA · Los cambios no afectan los datos reales</div>', unsafe_allow_html=True)

# Bienvenida para usuarios generales (sin sesión) en la pantalla de inicio
if not (st.session_state['autenticado'] or st.session_state['es_chofer'] or st.session_state['es_gerente']) and menu == "Equipos Disponibles":
    st.markdown(
        f'<div class="bienvenida"><div class="ic">{svg_icono("usuario", 24)}</div><div>'
        '<div class="t">Bienvenido al control de Comodatos</div>'
        '<div class="s">Consulta equipos disponibles, estadía, solicitudes pendientes y necesidades de taller. Si eres usuario, '
        'abre el menú lateral (en el celular, la flecha de arriba a la izquierda) y entra en «Acceso al sistema».</div>'
        '</div></div>',
        unsafe_allow_html=True
    )

# 0. DASHBOARD EJECUTIVO (GERENTES Y ADMINISTRADORES)
if menu == "Dashboard Ejecutivo" and (st.session_state['autenticado'] or st.session_state['es_gerente']):
    # Estilos exclusivos de fondo negro intenso y estética neón para el Dashboard Ejecutivo
    st.markdown("""
        <style>
        .stApp {
            background-color: #05050A !important;
            color: #F3F4F6 !important;
        }
        [data-testid="stAppViewContainer"] > .main {
            background-color: #05050A !important;
        }
        .neon-hero {
            background: linear-gradient(135deg, #090D16 0%, #111827 60%, #1A1025 100%);
            border: 2px solid #FF7F00;
            box-shadow: 0 0 8px rgba(255, 127, 0, 0.75), 0 0 22px rgba(255, 127, 0, 0.45), inset 0 0 14px rgba(255, 127, 0, 0.25);
            border-radius: 14px;
            padding: 22px 28px;
            margin-bottom: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 14px;
        }
        .neon-hero h2 {
            color: #FF7F00 !important;
            margin: 0 0 4px 0 !important;
            font-size: 1.8rem;
            font-weight: 700;
        }
        .neon-hero p {
            color: #CBD5E1 !important;
            margin: 0 !important;
            font-size: 0.98rem;
        }
        .neon-hero .nh-date.old { color: #FF8A8A; border-color: #FF5C5C; background: rgba(255, 92, 92, 0.12); text-shadow: none; box-shadow: none; }
        .neon-hero .nh-date {
            background: rgba(255, 127, 0, 0.12);
            border: 2px solid #FF7F00;
            color: #FF7F00;
            text-shadow: 0 0 8px rgba(255, 127, 0, 0.85);
            box-shadow: 0 0 8px rgba(255, 127, 0, 0.7), 0 0 18px rgba(255, 127, 0, 0.4);
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 700;
        }
        .neon-kpi {
            background: #0B0F19;
            border: 1px solid var(--nc, #00F5D4);
            border-top: 3px solid var(--nc, #00F5D4);
            box-shadow: 0 0 16px var(--ng, rgba(0, 245, 212, 0.25));
            border-radius: 12px;
            padding: 16px 18px 14px 18px;
            margin-bottom: 14px;
        }
        .neon-kpi .lbl {
            font-size: 0.8rem;
            font-weight: 600;
            color: #9CA3AF;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 4px;
        }
        .neon-kpi .val {
            font-size: 1.9rem;
            font-weight: 800;
            color: var(--nc, #00F5D4);
            text-shadow: 0 0 12px var(--ng, rgba(0, 245, 212, 0.65));
            line-height: 1.15;
            font-variant-numeric: tabular-nums;
        }
        .neon-kpi .sub {
            font-size: 0.82rem;
            color: #D1D5DB;
            margin-top: 4px;
        }
        .neon-kpi .trend {
            display: inline-block;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 2px 10px;
            border-radius: 999px;
            margin-top: 6px;
            border: 1px solid currentColor;
        }
        .neon-kpi .trend.pos { background: rgba(57, 255, 20, 0.12); color: #39FF14; text-shadow: 0 0 6px rgba(57, 255, 20, 0.6); }
        .neon-kpi .trend.neg { background: rgba(255, 7, 58, 0.14); color: #FF073A; text-shadow: 0 0 6px rgba(255, 7, 58, 0.6); }
        .neon-kpi .trend.neu { background: rgba(77, 124, 255, 0.14); color: #7FA0FF; text-shadow: 0 0 6px rgba(77, 124, 255, 0.6); }
        .neon-hero h2 svg { vertical-align: -5px; margin-right: 10px; }
        .estado-vacio { background: #0B0F19; border: 1px dashed #374151; color: #9CA3AF; }
        .estado-vacio .ev-ic { background: rgba(255, 127, 0, 0.15); color: #FF7F00; }
        @media (max-width: 640px) {
            .neon-hero { padding: 14px 16px !important; }
            .neon-hero h2 { font-size: 1.3rem !important; }
        }
        /* Resto de gráficas del dashboard: borde tenue para que combinen con el tema oscuro */
        [data-testid="stPlotlyChart"] { border: 1px solid #1F2937; border-radius: 12px; overflow: hidden; }
        /* Tablas del dashboard en estilo neón (encabezado violeta oscuro, contorno naranja) */
        .neon-tbl-wrap { border: 2px solid #FF7F00; border-radius: 12px; overflow-x: auto; background: #0B0F19;
            box-shadow: 0 0 8px rgba(255, 127, 0, 0.55), 0 0 18px rgba(255, 127, 0, 0.3); margin-bottom: 14px; }
        .neon-tbl-wrap.scroll { max-height: 380px; overflow-y: auto; }
        .neon-tbl-wrap.scroll .neon-tbl thead th { position: sticky; top: 0; z-index: 1; }
        .neon-tbl { width: 100%; border-collapse: collapse; font-size: 0.9rem; color: #F3F4F6; }
        .neon-tbl thead th { background: #1B1030; color: #FF9E00; text-align: left; padding: 10px 12px; white-space: nowrap;
            border-bottom: 2px solid #FF7F00; font-size: 0.76rem; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; }
        .neon-tbl thead th.num { text-align: right; }
        .neon-tbl td { padding: 9px 12px; border-bottom: 1px solid #1F2937; text-transform: uppercase; }
        .neon-tbl tbody tr:nth-child(even) td { background: #0F1424; }
        .neon-tbl tbody tr:hover td { background: #16203A; }
        .neon-tbl tbody tr:last-child td { border-bottom: none; }
        .neon-tbl td.num { text-align: right; font-variant-numeric: tabular-nums; color: #9CC0FF; }
        .neon-tbl td.alerta { color: #FF073A; font-weight: 700; }
        .neon-sec-title {
            color: #FF9E00 !important;
            text-shadow: 0 0 10px rgba(255, 158, 0, 0.7);
            border-left: 4px solid #FF9E00;
            padding-left: 12px;
            font-size: 1.25rem;
            font-weight: 700;
            margin: 14px 0 10px 0;
        }
        </style>
    """, unsafe_allow_html=True)

    def render_kpi_neon(etiqueta, valor, apoyo="", neon_color="#4D7CFF", neon_glow="rgba(77, 124, 255, 0.4)", tendencia="", tipo_tendencia="neu"):
        if isinstance(valor, (int, float)):
            valor = f"{int(valor):,}"
        sub = f'<div class="sub">{apoyo}</div>' if apoyo else ""
        tr = f'<div class="trend {tipo_tendencia}">{tendencia}</div>' if tendencia else ""
        st.markdown(
            f'<div class="neon-kpi" style="--nc:{neon_color}; --ng:{neon_glow};">'
            f'<div class="lbl">{etiqueta}</div>'
            f'<div class="val">{valor}</div>{sub}{tr}</div>',
            unsafe_allow_html=True
        )

    _txt_d, _viejo_d = texto_actualizacion()
    st.markdown(
        f'<div class="neon-hero">'
        f'<div><h2>{svg_icono("rayo", 28)}Dashboard Ejecutivo</h2>'
        f'<p>Disponibilidad, estadía, taller, solicitudes y desempeño de choferes en un solo vistazo.</p></div>'
        f'<div class="nh-date{" old" if _viejo_d else ""}">{_txt_d}</div>'
        f'</div>',
        unsafe_allow_html=True
    )

    df_dias_dash = calcular_dias_sin_movimiento(df_inv)
    df_sol_dash = cargar_solicitudes()
    df_hist_dash = cargar_historial()

    if filtro_global_canal != "Todos" and not df_sol_dash.empty:
        df_sol_dash = df_sol_dash[df_sol_dash['Canal'] == filtro_global_canal]
    if filtro_global_jefe != "Todos" and not df_sol_dash.empty:
        df_sol_dash = df_sol_dash[df_sol_dash['Jefe_de_Venta'].astype(str).str.strip() == filtro_global_jefe]

    # --- KPIs Ejecutivos ---
    cond_disp = (
        df_dias_dash['Ubicación'].isin(["En almacén de Comodatos", "En almacén de Publicidad", "En patios"]) &
        df_dias_dash['Estatus'].astype(str).str.strip().str.lower().isin(["nuevo", "reparado"])
    ) if not df_dias_dash.empty else pd.Series(dtype=bool)

    total_disp = int(cond_disp.sum()) if not df_dias_dash.empty else 0
    total_inv = len(df_dias_dash)

    df_estadia_activa = df_dias_dash[~df_dias_dash['Ubicación'].isin(UBICACIONES_SIN_ESTADIA)] if not df_dias_dash.empty else pd.DataFrame()
    criticos_40 = int((pd.to_numeric(df_estadia_activa['Días sin movimiento'], errors='coerce') > UMBRAL_ALERTA_DIAS).sum()) if not df_estadia_activa.empty else 0
    en_taller_dash = int((df_dias_dash['Ubicación'] == 'En taller').sum()) if not df_dias_dash.empty else 0

    # Cumplimiento de la catorcena actual vs anterior
    ref_cat = referencia_catorcena()
    ini_cat = inicio_catorcena(date.today(), ref_cat)
    fin_cat = ini_cat + timedelta(days=13)
    res_cat, _, _, _ = calcular_rendimiento(df_sol_dash, ini_cat, fin_cat, list(CHOFERES_AUTORIZADOS.keys()), cargar_horas_extras())

    comp_actual = int(res_cat['Completadas'].sum()) if not res_cat.empty else 0
    comp_ant = int(res_cat['Anterior'].sum()) if not res_cat.empty else 0
    diff_comp = comp_actual - comp_ant
    pct_cumpl_global = round(float(res_cat['% Cumplimiento'].mean()), 1) if not res_cat.empty else 0.0

    # Tiempo promedio de ciclo de reparación (desde bitácora)
    ciclo_dias_txt = "Sin datos"
    if not df_hist_dash.empty:
        h_tmp = df_hist_dash.copy()
        h_tmp['_dt'] = pd.to_datetime(h_tmp['Fecha_Hora'], errors='coerce')
        h_tmp = h_tmp.dropna(subset=['_dt']).sort_values('_dt')
        ent_rep = h_tmp[h_tmp['Detalles'].str.contains("Para Reparar", case=False, na=False)].groupby('Serie')['_dt'].first()
        sal_rep = h_tmp[h_tmp['Detalles'].str.contains("Reparado", case=False, na=False)].groupby('Serie')['_dt'].last()
        ciclos = (sal_rep - ent_rep).dropna()
        ciclos = ciclos[ciclos.dt.total_seconds() > 0]
        if not ciclos.empty:
            prom_ciclo = round(ciclos.dt.total_seconds().mean() / 86400, 1)
            ciclo_dias_txt = f"{prom_ciclo} días"

    enf_total = enf_reparar = enf_reparar_taller = 0
    if not df_dias_dash.empty:
        _es_enf = df_dias_dash['Tipo'].astype(str).str.strip().str.lower() == 'enfriador'
        _por_rep = df_dias_dash['Estatus'].astype(str).str.strip().str.lower() == 'para reparar'
        enf_total = int(_es_enf.sum())
        enf_reparar = int((_es_enf & _por_rep).sum())
        enf_reparar_taller = int((_es_enf & _por_rep & (df_dias_dash['Ubicación'] == 'En taller')).sum())

    en_estadia_activa = len(df_estadia_activa)
    k0, k1, k2, k3, k4 = st.columns(5)
    with k0:
        render_kpi_neon("Inventario Total", total_inv, "Equipos registrados en todos los canales",
                        neon_color="#4D7CFF", neon_glow="rgba(77, 124, 255, 0.4)",
                        tendencia=f"{en_estadia_activa:,} en estadía activa", tipo_tendencia="neu")
    with k1:
        render_kpi_neon("Equipos Listos para Entrega", total_disp, porcentaje_texto(total_disp, total_inv, "del inventario"),
                        neon_color="#39FF14", neon_glow="rgba(57, 255, 20, 0.35)",
                        tendencia="Operativos", tipo_tendencia="pos")
    with k2:
        render_kpi_neon(f"Rezago Crítico (>{UMBRAL_ALERTA_DIAS} días)", criticos_40, "En almacén o patios sin movimiento",
                        neon_color="#FF073A", neon_glow="rgba(255, 7, 58, 0.38)",
                        tendencia="Atención prioritaria" if criticos_40 > 0 else "Bajo control",
                        tipo_tendencia="neg" if criticos_40 > 0 else "pos")
    with k3:
        render_kpi_neon("Enfriadores por Reparar", enf_reparar, porcentaje_texto(enf_reparar, enf_total, "de los enfriadores"),
                        neon_color="#FF9E00", neon_glow="rgba(255, 158, 0, 0.38)",
                        tendencia=f"{enf_reparar_taller:,} ya están en taller" if enf_reparar else "Sin pendientes",
                        tipo_tendencia="neg" if enf_reparar else "pos")
    with k4:
        render_kpi_neon("Equipos en Taller", en_taller_dash, f"Ciclo promedio reparación: {ciclo_dias_txt}",
                        neon_color="#4D7CFF", neon_glow="rgba(77, 124, 255, 0.4)",
                        tendencia=ciclo_dias_txt, tipo_tendencia="neu")

    # --- Solicitudes pendientes (para el semáforo y la gráfica por jefe de venta) ---
    def _fecha_sol(serie):
        f = pd.to_datetime(serie, errors='coerce', format='ISO8601')
        mal = f.isna() & serie.astype(str).str.strip().ne('')
        if mal.any():
            f[mal] = pd.to_datetime(serie[mal], errors='coerce', dayfirst=True)
        return f

    pend_ej = pd.DataFrame()
    if not df_sol_dash.empty:
        _st = df_sol_dash['Status'].astype(str).str.strip().str.lower()
        _f_sol = _fecha_sol(df_sol_dash['Fecha_Entregado'])
        _pend = _st == 'pendiente'
        pend_ej = df_sol_dash[_pend].copy()
        pend_ej['_atrasada'] = (_f_sol[_pend] < pd.Timestamp(date.today())).fillna(False)

    def _oscurecer(fig, color_titulo="#FF9E00"):
        """Fondo y ejes oscuros para que las gráficas combinen con el tema neón del dashboard."""
        fig.update_layout(paper_bgcolor="#0B0F19", plot_bgcolor="#0B0F19", font=dict(color="#E5E7EB"),
                          title=dict(font=dict(color=color_titulo, size=16)))
        fig.update_xaxes(gridcolor="#1F2937", color="#D1D5DB")
        fig.update_yaxes(gridcolor="#1F2937", color="#D1D5DB")
        return fig

    PALETA_CALIDA = ["#FFC83D", "#FF9F1C", "#F26B1D", "#E5383B", "#C1121F", "#FFE08A", "#FF7B54"]
    PALETA_TEXTO_OSCURO = ["#FFC83D", "#FF9F1C", "#FF7B54", "#F26B1D", "#FFE08A", "#FFB36B", "#F4845F", "#E5383B"]

    def _degradado(n, c1="#FFC83D", c2="#E5383B"):
        """n colores que van de amarillo a rojo (los valores más altos quedan en rojo)."""
        a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
        b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
        if n <= 1:
            return [c1] * max(n, 1)
        return ["#%02X%02X%02X" % tuple(round(a[k] + (b[k] - a[k]) * i / (n - 1)) for k in range(3)) for i in range(n)]

    def tabla_neon(df, columnas_alerta=(), colores_texto=None, scroll=False):
        """Tabla HTML en estilo neón (el encabezado de st.dataframe no se puede colorear).
        colores_texto: {columna: {valor: color}} pinta solo el texto de la celda, nunca el fondo."""
        colores_texto = colores_texto or {}
        cabeza, filas = [], []
        for c in df.columns:
            es_num_col = pd.api.types.is_numeric_dtype(df[c])
            cabeza.append(f'<th class="{"num" if es_num_col else ""}">{_html.escape(str(c))}</th>')
        for _, r in df.iterrows():
            celdas = []
            for c in df.columns:
                v = r[c]
                es_num = pd.api.types.is_number(v) and not isinstance(v, bool) and not pd.isna(v)
                if es_num:
                    txt = f"{int(v):,}" if float(v).is_integer() else f"{v:,.1f}"
                else:
                    txt = _html.escape("" if pd.isna(v) else str(v))
                clases = ["num"] if es_num else []
                if es_num and v > 0 and c in columnas_alerta:
                    clases.append("alerta")
                estilo = ""
                if c in colores_texto and colores_texto[c].get(str(v)):
                    estilo = f' style="color: {colores_texto[c][str(v)]}; font-weight: 700;"'
                celdas.append(f'<td class="{" ".join(clases)}"{estilo}>{txt}</td>')
            filas.append("<tr>" + "".join(celdas) + "</tr>")
        st.markdown(
            f'<div class="neon-tbl-wrap{" scroll" if scroll else ""}"><table class="neon-tbl"><thead><tr>' + "".join(cabeza) +
            "</tr></thead><tbody>" + "".join(filas) + "</tbody></table></div>",
            unsafe_allow_html=True
        )

    st.markdown("<hr style='border-color: #1F2937 !important;'>", unsafe_allow_html=True)

    # --- Fila 1 de gráficas: disponibilidad y antigüedad ---
    g_ej1, g_ej2 = st.columns(2)
    with g_ej1:
        if not df_dias_dash.empty and total_disp > 0:
            st.markdown('<span class="marca-disp-canal"></span>', unsafe_allow_html=True)
            fig_n1 = grafica_barras_conteo(df_dias_dash[cond_disp], 'Canal', 'Disponibilidad lista por canal', top=10)
            fig_n1.update_traces(marker_color=_degradado(len(fig_n1.data[0].y)), textfont_color="#E5E7EB")
            mostrar_grafica(_oscurecer(fig_n1, "#FF7F00"), use_container_width=True)
        else:
            estado_vacio("Sin equipos disponibles con los filtros actuales.")
    with g_ej2:
        if not df_estadia_activa.empty:
            fig_n2 = grafica_antiguedad(df_estadia_activa, "Antigüedad de inventario sin movimiento")
            fig_n2.update_traces(marker_color=["#FFC83D", "#FF9F1C", "#F26B1D", "#E5383B"], textfont_color="#F3F4F6")
            mostrar_grafica(_oscurecer(fig_n2), use_container_width=True)
        else:
            estado_vacio("Sin datos de estadía.")

    # --- Fila 2: inventario por ubicación y desempeño de choferes ---
    g_ej3, g_ej4 = st.columns(2)
    with g_ej3:
        if not df_dias_dash.empty:
            c_ub = df_dias_dash['Ubicación'].replace('', pd.NA).dropna().value_counts()
            fig_n3 = go.Figure(go.Pie(
                labels=list(c_ub.index), values=list(c_ub.values), hole=0.58, sort=False,
                marker=dict(colors=PALETA_CALIDA[:len(c_ub)], line=dict(color="#0B0F19", width=2)),
                textinfo="percent", textposition="outside", textfont=dict(color="#E5E7EB", size=13),
                hovertemplate="<b>%{label}</b><br>%{value} equipos (%{percent})<extra></extra>",
            ))
            _estilo_grafica(fig_n3, "Inventario por ubicación", 360)
            fig_n3.update_layout(showlegend=True, legend=dict(orientation="v", y=0.5, x=1.0, font=dict(color="#E5E7EB")))
            fig_n3.add_annotation(text=f"<b>{int(c_ub.sum()):,}</b><br>equipos", showarrow=False,
                                  font=dict(size=18, color="#F3F4F6"))
            mostrar_grafica(_oscurecer(fig_n3), use_container_width=True)
        else:
            estado_vacio("Sin datos de inventario.")
    with g_ej4:
        rc = res_cat[(res_cat['Asignadas'] > 0) | (res_cat['Completadas'] > 0)] if not res_cat.empty else res_cat
        if not rc.empty:
            rc = rc.sort_values('Completadas', ascending=True).tail(10)
            nombres_ch = [str(c).upper() for c in rc['Chofer']]
            fig_n4 = go.Figure()
            fig_n4.add_trace(go.Bar(y=nombres_ch, x=rc['Anterior'], name="Catorcena anterior", orientation='h',
                                    marker_color="#FFC83D", text=rc['Anterior'], textposition='outside', cliponaxis=False))
            fig_n4.add_trace(go.Bar(y=nombres_ch, x=rc['Completadas'], name="Catorcena actual", orientation='h',
                                    marker_color="#F26B1D", text=rc['Completadas'], textposition='outside', cliponaxis=False))
            fig_n4.update_layout(barmode='group')
            fig_n4.update_xaxes(showgrid=True, zeroline=False, title=None,
                                range=[0, max(float(rc[['Anterior', 'Completadas']].max().max()), 1) * 1.2])
            fig_n4.update_yaxes(title=None, automargin=True)
            _estilo_grafica(fig_n4, "Servicios completados por chofer", max(300, 62 * len(rc) + 120))
            fig_n4.update_layout(showlegend=True, legend=dict(orientation="h", y=1.14, x=0, font=dict(color="#E5E7EB")))
            mostrar_grafica(_oscurecer(fig_n4), use_container_width=True)
        else:
            estado_vacio("Sin actividad registrada en la catorcena actual.")

    # --- Fila 3: modelos disponibles y pendientes por jefe de venta ---
    g_ej5, g_ej6 = st.columns(2)
    with g_ej5:
        if not df_dias_dash.empty and total_disp > 0:
            c_mod = df_dias_dash[cond_disp]['Modelo'].replace('', pd.NA).dropna().value_counts().head(12)
            fig_n5 = go.Figure(go.Treemap(
                labels=[str(m) for m in c_mod.index], parents=[""] * len(c_mod), values=list(c_mod.values),
                marker=dict(colors=[PALETA_TEXTO_OSCURO[i % len(PALETA_TEXTO_OSCURO)] for i in range(len(c_mod))],
                            line=dict(color="#0B0F19", width=3)),
                texttemplate="%{label}<br><span style='font-size:11px; font-weight:400'>%{value}</span>",
                textfont=dict(color="#1F1300", size=14, family="Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"),
                textposition="middle center",
                hovertemplate="<b>%{label}</b><br>%{value} equipos listos<extra></extra>",
                tiling=dict(pad=2),
            ))
            _estilo_grafica(fig_n5, "Modelos con más equipos listos", 360)
            fig_n5.update_layout(margin=dict(t=64, l=8, r=8, b=8))
            mostrar_grafica(_oscurecer(fig_n5), use_container_width=True)
        else:
            estado_vacio("Sin equipos disponibles con los filtros actuales.")
    with g_ej6:
        _jefes_ok = (not pend_ej.empty) and pend_ej['Jefe_de_Venta'].astype(str).str.strip().replace("nan", "").ne("").any()
        if _jefes_ok:
            pj = pend_ej[pend_ej['Jefe_de_Venta'].astype(str).str.strip().replace("nan", "").ne("")]
            tab_j = pj.groupby(['Jefe_de_Venta', 'Movimiento']).size().unstack(fill_value=0)
            tab_j = tab_j.loc[tab_j.sum(axis=1).sort_values(ascending=False).head(8).index]
            colores_mov = {"Entrega": "#FF9F1C", "Levantamiento": "#E5383B", "Reubicación": "#FFC83D"}
            fig_n6 = go.Figure()
            for i, mov in enumerate(tab_j.columns):
                vals = tab_j[mov]
                fig_n6.add_trace(go.Bar(
                    x=[str(j).upper() for j in tab_j.index], y=vals, name=str(mov),
                    marker_color=colores_mov.get(mov, PALETA_TEXTO_OSCURO[(i + 3) % len(PALETA_TEXTO_OSCURO)]),
                    text=[str(v) if v > 0 else "" for v in vals], textposition="inside",
                    textfont=dict(color="#05050A"),
                    hovertemplate="<b>%{x}</b><br>" + str(mov) + ": %{y}<extra></extra>",
                ))
            fig_n6.update_layout(barmode="stack")
            fig_n6.update_yaxes(title=None, showgrid=True, zeroline=False)
            fig_n6.update_xaxes(title=None)
            _estilo_grafica(fig_n6, "Solicitudes pendientes por jefe de venta", 360)
            fig_n6.update_layout(showlegend=True, legend=dict(orientation="h", y=1.14, x=0, font=dict(color="#E5E7EB")))
            mostrar_grafica(_oscurecer(fig_n6), use_container_width=True)
        else:
            estado_vacio("No hay solicitudes pendientes con jefe de venta asignado.")

    # --- Tablas: semáforo de pendientes y rezago crítico ---
    t1, t2 = st.columns(2)
    with t1:
        st.markdown('<div class="neon-sec-title">Solicitudes Pendientes sin Asignar</div>', unsafe_allow_html=True)
        sin_asig = pd.DataFrame()
        if not df_sol_dash.empty:
            _st2 = df_sol_dash['Status'].astype(str).str.strip().str.lower()
            _mv2 = df_sol_dash['Movimiento'].astype(str).str.strip()
            _sv2 = df_sol_dash['Serie'].fillna("").astype(str).str.strip().replace("nan", "").eq("")
            sin_asig = df_sol_dash[(_st2 == 'pendiente') & (_mv2 == 'Entrega') & _sv2].copy()
        if not sin_asig.empty:
            sin_asig['_f'] = _fechas_a_datetime(sin_asig['Fecha_Recibido'])
            sin_asig = sin_asig.sort_values('_f', na_position='last')
            def _limpio(col, vacio=""):
                return sin_asig[col].fillna("").astype(str).str.strip().replace("nan", "").replace("", vacio)
            tabla_sa = pd.DataFrame({
                'Fecha recibido': sin_asig['_f'].dt.strftime('%d/%m/%Y').fillna(""),
                'Cliente': _limpio('Cliente'),
                'Modelo': _limpio('Modelo'),
                'Año solicitado': _limpio('Año_Solicitado', "Sin especificar"),
                'Canal': _limpio('Canal'),
                'Jefe de venta': _limpio('Jefe_de_Venta'),
            })
            st.markdown(f'<div style="color:#9CA3AF; font-size:0.82rem; margin:-4px 0 8px 0;">{len(tabla_sa):,} entregas pendientes sin serie asignada, de la más antigua a la más reciente</div>', unsafe_allow_html=True)
            tabla_neon(tabla_sa, scroll=True, colores_texto={'Año solicitado': {
                "Nuevos": "#4ADE80", "Reciente": "#A3E635", "Menor a 5 años": "#FACC15",
                "Mayor a 5 años": "#F87171", "Sin especificar": "#9CA3AF"}})
        else:
            st.success("No hay solicitudes pendientes sin asignar con los filtros aplicados.")
    with t2:
        st.markdown('<div class="neon-sec-title">Rezago Crítico: Equipos con Más Días sin Movimiento</div>', unsafe_allow_html=True)
        if not df_estadia_activa.empty:
            rez = df_estadia_activa.copy()
            rez['Días'] = pd.to_numeric(rez['Días sin movimiento'], errors='coerce')
            rez = rez[rez['Días'] > UMBRAL_ALERTA_DIAS]
            if not rez.empty:
                # Año solo para Enfriadores; Vending, Postmix e Hidro quedan en blanco
                rez['Año'] = rez['Año'].fillna("").astype(str).replace("nan", "")
                rez = (rez.groupby(['Modelo', 'Año', 'Canal', 'Ubicación'], dropna=False)
                          .agg(Cantidad=('Días', 'size'), Días_máx=('Días', 'max')).reset_index())
                rez['Días máx.'] = rez['Días_máx'].astype(int)
                rez = rez.sort_values(['Días máx.', 'Cantidad'], ascending=False).head(10)
                # Ubicación abreviada para que la tabla no se ensanche
                _abrev_ubic = {"En almacén de Comodatos": "ALM COMODATOS", "En almacén de Publicidad": "ALM PUBLICIDAD",
                               "En patios": "PATIOS", "En taller": "TALLER", "Uso Interno": "USO INTERNO",
                               "En proceso de Baja": "PROC. BAJA", "Asignado a Cliente": "CLIENTE"}
                rez['Ubicación'] = rez['Ubicación'].map(lambda u: _abrev_ubic.get(str(u).strip(), u))
                tabla_neon(rez[['Modelo', 'Año', 'Canal', 'Cantidad', 'Ubicación', 'Días máx.']], columnas_alerta=("Días máx.",))
            else:
                st.success(f"Ningún equipo supera los {UMBRAL_ALERTA_DIAS} días sin movimiento.")
        else:
            st.success("Sin datos de estadía.")

# 1. EQUIPOS DISPONIBLES (PÚBLICO Y PRIMERA OPCIÓN PARA GENERALES)
elif menu == "Equipos Disponibles":
    render_banner("equipos", "Equipos Disponibles", "Equipos listos para distribución.")
    
    canales_validos_kpi = [c for c in OPCIONES_CANALES_SOL if c not in ["Otro", "Uso Interno", "Eventos Especiales", "Cedis"]]
    
    opciones_disp_filtro = canales_validos_kpi

    canal_disp_seleccionado = st.selectbox("Seleccione el Canal a visualizar:", opciones_disp_filtro, key="filtro_canal_disp")
    st.markdown("---")

    if not df_inv.empty:
        # Disponible = en almacén o patios Y con estatus Nuevo o Reparado (los "Para Reparar" no están disponibles hasta que el taller los repare)
        condicion_disponibles = (
            df_inv['Ubicación'].isin(["En almacén de Comodatos", "En almacén de Publicidad", "En patios"]) &
            df_inv['Estatus'].astype(str).str.strip().str.lower().isin(["nuevo", "reparado"])
        )
        df_disp_global = df_inv[condicion_disponibles & (df_inv['Canal'] != "Cedis")].copy()
    else:
        df_disp_global = pd.DataFrame(columns=ESQUEMA_COLUMNAS)

    st.markdown("### Disponibilidad")
    
    if not df_disp_global.empty:
        canales_disp_mostrar = [canal_disp_seleccionado]
        
        totales_kpi_canales = {}
        dataframes_canales_filtrados = {}

        for c_d in canales_disp_mostrar:
            df_c_disp = df_disp_global[df_disp_global['Canal'] == c_d]
            if not df_c_disp.empty:
                f_col1, f_col2, f_col3 = st.columns(3)
                
                modelos_disp = ["Todos"] + sorted(df_c_disp['Modelo'].dropna().unique().tolist())
                with f_col1:
                    sel_modelo = st.selectbox(f"Filtrar Modelo ({c_d}):", modelos_disp, key=f"mod_{c_d}")
                
                df_f1 = df_c_disp.copy()
                if sel_modelo != "Todos":
                    df_f1 = df_f1[df_f1['Modelo'] == sel_modelo]
                
                imagenes_disp = ["Todos"] + sorted(df_f1['Imagen'].dropna().unique().tolist())
                with f_col2:
                    sel_imagen = st.selectbox(f"Filtrar Imagen ({c_d}):", imagenes_disp, key=f"img_{c_d}")
                
                df_f2 = df_f1.copy()
                if sel_imagen != "Todos":
                    df_f2 = df_f2[df_f2['Imagen'] == sel_imagen]
                
                estatus_disp = ["Todos"] + sorted(df_f2['Estatus'].dropna().unique().tolist())
                with f_col3:
                    sel_estatus = st.selectbox(f"Filtrar Estatus ({c_d}):", estatus_disp, key=f"est_{c_d}")
                
                df_tabla_filtrada = df_f2.copy()
                if sel_estatus != "Todos":
                    df_tabla_filtrada = df_tabla_filtrada[df_tabla_filtrada['Estatus'] == sel_estatus]
                
                totales_kpi_canales[c_d] = len(df_tabla_filtrada)
                dataframes_canales_filtrados[c_d] = df_tabla_filtrada
            else:
                totales_kpi_canales[c_d] = 0
                dataframes_canales_filtrados[c_d] = pd.DataFrame()

        for c_kpi in canales_disp_mostrar:
            df_kpi = dataframes_canales_filtrados.get(c_kpi, pd.DataFrame())
            cant_canal = totales_kpi_canales.get(c_kpi, 0)
            n_nuevos = int((df_kpi['Estatus'] == 'Nuevo').sum()) if not df_kpi.empty else 0
            n_reparados = int((df_kpi['Estatus'] == 'Reparado').sum()) if not df_kpi.empty else 0
            n_modelos = int(df_kpi['Modelo'].nunique()) if not df_kpi.empty else 0
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi(f"Disponibles en {c_kpi}", cant_canal, "Con los filtros aplicados", "#1F2937")
            with k2:
                render_kpi("Nuevos", n_nuevos, porcentaje_texto(n_nuevos, cant_canal, "de los disponibles"), "#16A34A")
            with k3:
                render_kpi("Reparados", n_reparados, porcentaje_texto(n_reparados, cant_canal, "de los disponibles"), "#0F766E")
            with k4:
                render_kpi("Modelos distintos", n_modelos, "", "#3B6FA8")

        st.markdown("---")

        for c_d in canales_disp_mostrar:
            st.markdown(f"### {c_d}")
            
            df_tabla_filtrada = dataframes_canales_filtrados.get(c_d, pd.DataFrame())
            if not df_tabla_filtrada.empty:
                vista_disp = st.radio("Vista", ["Por modelo e imagen", "Mostrar por año"], horizontal=True,
                                      key=f"vista_disp_{c_d}", label_visibility="collapsed")
                if vista_disp == "Mostrar por año":
                    mostrar_grafica(grafica_anios(df_tabla_filtrada, f"Equipos disponibles por año de fabricación en {c_d}"), use_container_width=True)
                    df_por_anio = df_tabla_filtrada.copy()
                    df_por_anio['Año'] = df_por_anio['Año'].fillna("").astype(str).replace("", "Sin año")
                    df_por_anio = df_por_anio.groupby(['Tipo', 'Modelo', 'Año', 'Imagen', 'Estatus']).size().reset_index(name='Cantidad Disponible')
                    mostrar_tabla(df_por_anio.style.map(colorear_anio, subset=['Año']), use_container_width=True, hide_index=True)
                    st.caption(f"Año de fabricación según la serie. Verde: hasta {EDAD_VERDE} años. Amarillo: más de {EDAD_VERDE} y hasta {EDAD_AMARILLO}. Rojo: más de {EDAD_AMARILLO}.")
                else:
                    mostrar_grafica(grafica_barras_conteo(df_tabla_filtrada, 'Modelo', f"Equipos disponibles por modelo en {c_d}", top=12), use_container_width=True)
                    df_por_modelo = df_tabla_filtrada.groupby(['Tipo', 'Modelo', 'Imagen', 'Estatus']).size().reset_index(name='Cantidad Disponible')
                    mostrar_tabla(df_por_modelo, use_container_width=True, hide_index=True)
                
                # Desplegable exacto de series solo visible para administradores
                if st.session_state.get('autenticado', False) or st.session_state.get('es_gerente', False):
                    with st.expander(f":material/search: Ver el listado exacto de Series de Equipos - Canal {c_d}"):
                        df_det_disp = df_tabla_filtrada[['Serie', 'Modelo', 'Año', 'Tipo', 'Imagen', 'Ubicación', 'Estatus', 'Ultimo_Movimiento']].copy()
                        df_det_disp = df_det_disp.rename(columns={'Ultimo_Movimiento': 'Último Movimiento'})
                        df_det_disp_estilizado = df_det_disp.style.map(colorear_ubicaciones, subset=['Ubicación']).map(colorear_anio, subset=['Año'])
                        mostrar_tabla(df_det_disp_estilizado, use_container_width=True, hide_index=True)
            else:
                estado_vacio(f"No hay equipos disponibles que coincidan con los filtros seleccionados para {c_d}.")
    else:
        estado_vacio("No hay equipos disponibles en el inventario que cumplan con los criterios actuales.")

# 2. ESTADÍA (PÚBLICO)
elif menu == "Estadía":
    render_banner("estadia", "Estadía y Saturación", f"Promedio de días sin movimiento y saturación de inventario. Las barras en <b>rojo</b> superan los <b>{UMBRAL_ALERTA_DIAS} días</b>; las <b>ámbar</b> se acercan al límite.")
    if not df_inv.empty:
        st.markdown("### Mapa de saturación por ubicación")
        st.caption("Haz clic en un bloque para ver el detalle por canal, modelo e imagen.")
        # Los valores vacíos se agrupan como "Sin dato" (un campo en blanco haría fallar el mapa)
        df_tm = df_inv.copy()
        for _c_tm in ['Ubicación', 'Canal', 'Modelo', 'Imagen']:
            df_tm[_c_tm] = df_tm[_c_tm].fillna("").astype(str).str.strip().replace({"": "Sin dato", "nan": "Sin dato", "None": "Sin dato"})
        fig_treemap = px.treemap(
            df_tm,
            path=['Ubicación', 'Canal', 'Modelo', 'Imagen'],
            color='Ubicación',
            color_discrete_map={**COLOR_UBICACION, "(?)": "#1965C1"},
            maxdepth=2
        )
        fig_treemap.update_traces(textinfo="label+value", root_color="#F5F7FA")
        # Etiquetas en minúsculas, salvo canal y modelo (niveles: ubicación > canal > modelo > imagen)
        _tr = fig_treemap.data[0]
        _padre = dict(zip(_tr.ids, _tr.parents))
        def _nivel(i_):
            n_ = 0
            while _padre.get(i_, "") != "":
                i_ = _padre[i_]
                n_ += 1
            return n_
        def _raiz(i_):
            while _padre.get(i_, "") != "":
                i_ = _padre[i_]
            return i_
        # Cada ubicación con su color; los niveles internos van un poco más claros
        _tr.marker.colors = [_aclarar_hex(COLORES_TREEMAP.get(_raiz(i_), "#64748B"), min(0.16 * _nivel(i_), 0.45)) for i_ in _tr.ids]
        _tr.marker.line = dict(width=2, color="#FFFFFF")
        try:
            _tr.marker.cornerradius = 6
        except Exception:
            pass
        _tr.textfont = dict(color="#FFFFFF", size=14)
        _tr.labels = [str(l_).upper() if _nivel(i_) in (1, 2) else str(l_).lower() for l_, i_ in zip(_tr.labels, _tr.ids)]
        fig_treemap.update_layout(
            margin=dict(t=20, l=0, r=0, b=0), height=460,
            paper_bgcolor="rgba(0,0,0,0)", font=dict(family=FUENTE_GRAFICAS, size=13)
        )
        mostrar_grafica(fig_treemap, use_container_width=True)
        st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("---")
    
    opciones_estadia_filtro = [c for c in OPCIONES_CANALES_SOL if c not in ["Otro", "Uso Interno", "Eventos Especiales", "Cedis"]]
    canal_estadia_seleccionado = st.selectbox("Seleccione el Canal a visualizar:", opciones_estadia_filtro, key="filtro_canal_estadia")
    st.markdown("---")
    
    df_con_dias = calcular_dias_sin_movimiento(df_inv)
    
    if not df_con_dias.empty:
        df_con_dias['Días sin movimiento'] = pd.to_numeric(df_con_dias['Días sin movimiento'], errors='coerce')
        
        c_val = canal_estadia_seleccionado
        
        col_t_title, col_t_vista = st.columns([1, 1.3])
        with col_t_title:
            st.markdown(f"### Canal {c_val}")

        key_btn_ubicacion = f"btn_ubicacion_{c_val}"
        key_btn_modelo = f"btn_modelo_{c_val}"

        with col_t_vista:
            vista_sel = st.radio("Vista", ["Por ubicación", "Por modelo e imagen"], horizontal=True,
                                 key=f"vista_estadia_{c_val}", label_visibility="collapsed")
        st.session_state[key_btn_ubicacion] = (vista_sel == "Por ubicación")
        st.session_state[key_btn_modelo] = (vista_sel == "Por modelo e imagen")
        
        df_canal = df_con_dias[
            (df_con_dias['Canal'] == c_val) & 
            (~df_con_dias['Ubicación'].isin(['Uso Interno', 'En proceso de Baja', 'Asignado a Cliente']))
        ].copy()
        
        if not df_canal.empty:
            if st.session_state[key_btn_ubicacion]:
                df_prom_mean = df_canal.groupby('Ubicación')['Días sin movimiento'].mean().reset_index()
                df_prom_count = df_canal.groupby('Ubicación')['Días sin movimiento'].count().reset_index()
                df_prom = pd.merge(df_prom_mean, df_prom_count, on='Ubicación')
                df_prom.columns = ['Ubicación', 'Promedio de Días', 'Cantidad']
                df_prom = df_prom[['Ubicación', 'Cantidad', 'Promedio de Días']]
                df_prom = df_prom.sort_values(by='Promedio de Días', ascending=False)
                
                mostrar_grafica_estadia(df_prom, 'Ubicación', f"Estadía promedio por ubicación, canal {c_val}")
                
                df_c_tabla = df_prom.copy()
                df_c_tabla['Estado de Alerta'] = df_c_tabla['Promedio de Días'].apply(lambda x: f"Alerta: supera los {UMBRAL_ALERTA_DIAS} días" if x > UMBRAL_ALERTA_DIAS else "Normal")
                df_c_tabla['Promedio de Días'] = df_c_tabla['Promedio de Días'].round(1)
                mostrar_tabla(df_c_tabla, use_container_width=True, hide_index=True, column_config=config_col_estadia(df_c_tabla))

            elif st.session_state[key_btn_modelo]:
                df_modelo_grafica = df_canal.groupby('Modelo')['Días sin movimiento'].mean().reset_index()
                df_modelo_grafica.columns = ['Modelo', 'Promedio de Días']
                df_modelo_grafica = df_modelo_grafica.sort_values(by='Promedio de Días', ascending=False)
                
                mostrar_grafica_estadia(df_modelo_grafica, 'Modelo', f"Estadía promedio por modelo, canal {c_val}")

                st.markdown(f"#### Desglose por Modelo e Imagen - Canal {c_val}")
                df_modelo_imagen_mean = df_canal.groupby(['Modelo', 'Imagen'])['Días sin movimiento'].mean().reset_index()
                df_modelo_imagen_count = df_canal.groupby(['Modelo', 'Imagen'])['Días sin movimiento'].count().reset_index()
                df_modelo_imagen = pd.merge(df_modelo_imagen_mean, df_modelo_imagen_count, on=['Modelo', 'Imagen'])
                df_modelo_imagen.columns = ['Modelo', 'Imagen', 'Promedio de Días', 'Cantidad']
                df_modelo_imagen = df_modelo_imagen[['Modelo', 'Imagen', 'Cantidad', 'Promedio de Días']]
                df_modelo_imagen = df_modelo_imagen.sort_values(by='Promedio de Días', ascending=False)
                
                df_m_tabla = df_modelo_imagen.copy()
                df_m_tabla['Estado de Alerta'] = df_m_tabla['Promedio de Días'].apply(lambda x: f"Alerta: supera los {UMBRAL_ALERTA_DIAS} días" if x > UMBRAL_ALERTA_DIAS else "Normal")
                df_m_tabla['Promedio de Días'] = df_m_tabla['Promedio de Días'].round(1)
                mostrar_tabla(df_m_tabla, use_container_width=True, hide_index=True, column_config=config_col_estadia(df_m_tabla))

            if st.session_state.get('autenticado', False) or st.session_state.get('es_gerente', False):
                with st.expander(f":material/search: Ver el listado exacto de Series de Equipos - Canal {c_val}"):
                    df_detalle_series = df_canal[['Serie', 'Tipo', 'Modelo', 'Imagen', 'Ubicación', 'Estatus', 'Días sin movimiento', 'Ultimo_Movimiento']].copy()
                    df_detalle_series['Días sin movimiento'] = pd.to_numeric(df_detalle_series['Días sin movimiento'], errors='coerce')
                    df_detalle_series = df_detalle_series.sort_values(by='Días sin movimiento', ascending=False)
                    df_detalle_series = df_detalle_series.rename(columns={'Ultimo_Movimiento': 'Último Movimiento'})
                    
                    df_series_estilizado = df_detalle_series.style.map(colorear_ubicaciones, subset=['Ubicación']).map(colorear_dias, subset=['Días sin movimiento'])
                    mostrar_tabla(df_series_estilizado, use_container_width=True, hide_index=True)

        else:
            estado_vacio(f"No hay equipos registrados para el Canal {c_val}.")
    else:
        estado_vacio("No hay datos suficientes en el inventario.")
    
# 3. SOLICITUDES DIARIAS (ADMINISTRADORES Y CHOFERES CON FILTRO Y EDICIÓN RÁPIDA)
elif menu == "Necesidades de Taller":
    render_banner("taller", "Necesidades de Taller", "Solicitudes pendientes por modelo y año solicitado para que Taller priorice su reparación.")
    df_sol_nt = cargar_solicitudes()
    if not df_sol_nt.empty:
        pend_todas = df_sol_nt[df_sol_nt['Status'].astype(str).str.strip().str.lower() == 'pendiente'].copy()
    else:
        pend_todas = df_sol_nt.copy()
    _tiene_serie = pend_todas['Serie'].fillna("").astype(str).str.strip().replace("nan", "").ne("")

    pend_todas = pend_todas[pend_todas['Movimiento'].astype(str).str.strip() == "Entrega"]
    f_nt1, _f_nt2 = st.columns(2)
    with f_nt1:
        canales_nt = ["Todos"] + sorted({str(c).strip() for c in pend_todas['Canal'].dropna() if str(c).strip() and str(c).strip().lower() != 'nan'})
        canal_nt = st.selectbox("Canal:", canales_nt, key="nt_canal")
    if canal_nt != "Todos":
        pend_todas = pend_todas[pend_todas['Canal'].astype(str).str.strip() == canal_nt]
    _tiene_serie = pend_todas['Serie'].fillna("").astype(str).str.strip().replace("nan", "").ne("")
    pend = pend_todas[~_tiene_serie].copy()
    n_con_serie = int(_tiene_serie.sum())

    if pend.empty:
        estado_vacio("No hay solicitudes pendientes sin asignar con los filtros seleccionados.")
    else:
        pend['Equipo'] = pend['Equipo'].fillna("").astype(str).str.strip().replace("", "Sin equipo")
        pend['Modelo'] = pend['Modelo'].fillna("").astype(str).str.strip().replace("", "Sin modelo")
        pend['Año_Solicitado'] = pend['Año_Solicitado'].fillna("").astype(str).str.strip().replace("", "Sin especificar")

        necesidad, inv_nt, es_disp, es_rep = calcular_necesidad_taller(pend, df_inv, canal_nt)
        _orden_r = {r: i for i, r in enumerate(RANGOS_ANIO_SOLICITADO)}

        k_nt1, k_nt2, k_nt3 = st.columns(3)
        with k_nt1:
            render_kpi("Pendientes sin Asignación", len(pend), "Equipos por entregar", "#E60012")
        with k_nt2:
            render_kpi("Modelos distintos", pend['Modelo'].nunique(), "Que se están necesitando", "#1F2937")
        with k_nt3:
            render_kpi("A reparar (sugerido)", int(necesidad['A reparar (sugerido)'].sum()), "Equipos Para Reparar que cubren la necesidad", "#FF7F00")

        g_nt1, g_nt2 = st.columns(2)
        with g_nt1:
            mostrar_grafica(grafica_barras_conteo(pend, 'Modelo', "Pendientes por modelo", top=12), use_container_width=True)
        with g_nt2:
            mostrar_grafica(grafica_rangos(pend, 'Año_Solicitado', "Pendientes por año solicitado"), use_container_width=True)

        st.markdown("### Equipos pendientes por modelo y año solicitado")
        mostrar_tabla(
            necesidad.style.map(colorear_rango_anio, subset=['Año solicitado']).map(
                lambda v: 'background-color: #fed7aa; font-weight: bold;' if isinstance(v, (int, float)) and v > 0 else '',
                subset=['A reparar (sugerido)']),
            use_container_width=True, hide_index=True)
        st.caption("Rangos: Nuevos = Año presente, Reciente = 1 o 2 años, Menor a 5 años = de 3 a 5 años y Mayor a 5 años = 6 o más años.")
        st.caption("Para descargar esta tabla en Excel ve a «Exportar a Excel» › Necesidades de Taller.")

        if st.session_state['autenticado'] or st.session_state['es_gerente']:
            with st.expander("Series de los equipos Disponibles y Para Reparar"):
                filas_series = []
                if not inv_nt.empty:
                    for _, fila_n in necesidad.iterrows():
                        m_n = str(fila_n['Modelo']).strip().upper()
                        rango_n = fila_n['Año solicitado']
                        base_n = inv_nt[inv_nt['_m'] == m_n]
                        if rango_n in RANGOS_ANIO_SOLICITADO and str(fila_n['Equipo']).lower().startswith("enfriador"):
                            base_n = base_n[base_n['_r'] == rango_n]
                        for categoria, mascara in (("Disponible", es_disp), ("Para Reparar", es_rep)):
                            sub_n = base_n[mascara.loc[base_n.index]]
                            for _, eq in sub_n.iterrows():
                                filas_series.append({"Modelo": fila_n['Modelo'], "Año solicitado": rango_n, "Categoría": categoria,
                                                     "Serie": eq['Serie'], "Año": eq['Año'], "Ubicación": eq['Ubicación'],
                                                     "Estatus": eq['Estatus'], "Canal": eq['Canal']})
                if filas_series:
                    df_series_nt = pd.DataFrame(filas_series)
                    df_series_nt['_o1'] = df_series_nt['Año solicitado'].map(lambda r: _orden_r.get(r, 99))
                    df_series_nt['_o2'] = df_series_nt['Categoría'].map({"Disponible": 0, "Para Reparar": 1})
                    df_series_nt = df_series_nt.sort_values(['Modelo', '_o1', '_o2', 'Serie']).drop(columns=['_o1', '_o2']).reset_index(drop=True)
                    mostrar_tabla(df_series_nt.style.map(colorear_rango_anio, subset=['Año solicitado']).map(colorear_anio, subset=['Año']),
                                  use_container_width=True, hide_index=True)
                else:
                    estado_vacio("No hay equipos Disponibles ni Para Reparar de los modelos pendientes.")
            with st.expander("Detalle de las solicitudes pendientes sin asignar"):
                det_nt = pend[['Fecha_Recibido', 'CUC', 'Cliente', 'Jefe_de_Venta', 'Movimiento', 'Equipo', 'Modelo', 'Año_Solicitado', 'Canal', 'Motivo']].copy()
                det_nt = det_nt.rename(columns={'Fecha_Recibido': 'Fecha Recibido', 'Jefe_de_Venta': 'Jefe de Venta', 'Año_Solicitado': 'Año solicitado'})
                mostrar_tabla(det_nt.style.map(colorear_rango_anio, subset=['Año solicitado']), use_container_width=True, hide_index=True)

elif menu == "Rendimiento de Choferes" and (st.session_state['autenticado'] or st.session_state['es_gerente']):
    render_banner("choferes", "Rendimiento de Choferes", "Servicios completados por chofer en cada catorcena (de miércoles a martes): entregas, levantamientos, reubicaciones, documentales y horas extras.")
    df_sol_r = cargar_solicitudes()
    df_he_r = cargar_horas_extras()
    ref_cat = referencia_catorcena()
    inicio_actual = inicio_catorcena(date.today(), ref_cat)
    opciones_cat = [inicio_actual - timedelta(days=14 * i) for i in range(0, 27)]
    cc1, cc2 = st.columns([2, 1])
    with cc1:
        inicio_sel = st.selectbox("Catorcena:", opciones_cat, key="rc_catorcena",
                                  format_func=lambda i: f"{i:%d/%m/%Y} al {i + timedelta(days=13):%d/%m/%Y}" + (" (actual)" if i == inicio_actual else ""))
    fin_sel = inicio_sel + timedelta(days=13)
    if st.session_state['autenticado']:
        with st.expander("Calendario de catorcenas"):
            st.caption("Las catorcenas duran 14 días y empiezan en miércoles. Indica un miércoles en el que haya comenzado una catorcena para alinear el calendario con el de la empresa.")
            nueva_ref = st.date_input("Un miércoles de inicio de catorcena:", value=ref_cat, key="rc_ref")
            if st.button(":material/save: Guardar calendario", key="rc_guardar_ref"):
                if guardar_config("catorcena_referencia", nueva_ref.isoformat()):
                    st.success("Calendario actualizado.")
                    time.sleep(1.2)
                    st.rerun()

    choferes_base = list(CHOFERES_AUTORIZADOS.keys())
    resumen, diario, serv_periodo, sin_ruta = calcular_rendimiento(df_sol_r, inicio_sel, fin_sel, choferes_base, df_he_r)

    if resumen.empty or int(resumen['Asignadas'].sum()) == 0 and float(resumen['Horas extras'].sum()) == 0:
        estado_vacio("No hay solicitudes con Fecha Entrega y chofer (Ruta) asignados en esta catorcena.")
    else:
        mas = resumen.iloc[0]
        menos = resumen.sort_values(['Completadas', '% Cumplimiento'], ascending=True).iloc[0]
        k_r1, k_r2, k_r3, k_r4 = st.columns(4)
        with k_r1:
            render_kpi("Servicios completados", int(resumen['Completadas'].sum()), "Entre todos los choferes", "#1F2937")
        with k_r2:
            render_kpi("Más servicios", str(mas['Chofer']).upper(), f"{int(mas['Completadas'])} completados", "#16A34A")
        with k_r3:
            render_kpi("Menos servicios", str(menos['Chofer']).upper(), f"{int(menos['Completadas'])} completados", "#E60012")
        with k_r4:
            _n_exc = int((resumen['Horas extras'] > LIMITE_HORAS_EXTRAS).sum())
            render_kpi("Horas extras", f"{float(resumen['Horas extras'].sum()):g}",
                       f"{_n_exc} chofer(es) sobre el límite de {LIMITE_HORAS_EXTRAS} h" if _n_exc else "Capturadas en la catorcena", "#FF7F00")

        st.markdown("### Ranking de la catorcena")
        cols_vista = ['Posición', 'Chofer', 'Asignadas', 'Completadas', 'Entregas', 'Levantamientos', 'Reubicaciones', 'Documentales',
                      'Canceladas', 'Pendientes', '% Cumplimiento', 'Días con actividad', 'Promedio por día', 'Horas extras', 'Anterior', 'Variación']
        tabla_ranking_html(resumen, cols_vista, LIMITE_HORAS_EXTRAS)
        st.caption(f"Horas extras: la barra se llena al llegar al límite permitido de {LIMITE_HORAS_EXTRAS} horas por catorcena; "
                   "si se pasa, la barra se pinta de rojo y se indica cuántas horas de más.")
        if sin_ruta:
            st.caption(f"{sin_ruta} solicitud(es) de esta catorcena no tienen chofer (Ruta) asignado y no se cuentan.")

        g_r1, g_r2 = st.columns(2)
        with g_r1:
            fig_t = go.Figure()
            for t_, c_ in zip(TIPOS_SERVICIO, ["#D95F00", COLOR_BARRA, "#16A34A", "#9CA3AF"]):
                fig_t.add_trace(go.Bar(name=t_.lower(), x=[str(c).lower() for c in resumen['Chofer']], y=resumen[t_], marker_color=c_))
            fig_t = _estilo_grafica(fig_t, "Servicios completados por chofer y tipo", 360)
            fig_t.update_layout(barmode="stack", showlegend=True, legend=dict(orientation="h", y=-0.15))
            mostrar_grafica(fig_t, use_container_width=True)
        with g_r2:
            fig_d = go.Figure()
            if not diario.empty:
                for ch_ in diario['Chofer'].unique():
                    dd_ = diario[diario['Chofer'] == ch_].sort_values('Día')
                    fig_d.add_trace(go.Scatter(name=str(ch_).lower(), x=[f"{x:%d/%m}" for x in dd_['Día']], y=dd_['Total'], mode="lines+markers"))
            fig_d = _estilo_grafica(fig_d, "Servicios completados por día", 360)
            fig_d.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.15))
            mostrar_grafica(fig_d, use_container_width=True)

        st.markdown("### Horas extras vs. rendimiento")
        if float(resumen['Horas extras'].sum()) <= 0:
            estado_vacio("Todavía no hay horas extras capturadas en esta catorcena. Captúralas en el desplegable de abajo para compararlas con los servicios.")
        else:
            _col_diag = {"Revisar": "#DC2626", "Equilibrado": "#EAB308", "Eficiente": "#16A34A"}
            fig_s = go.Figure(go.Scatter(
                x=resumen['Horas extras'], y=resumen['Completadas'], mode="markers+text",
                text=[str(c).lower() for c in resumen['Chofer']], textposition="top center",
                marker=dict(size=15, color=[_col_diag.get(d_, "#9CA3AF") for d_ in resumen['Diagnóstico']])))
            fig_s.add_hline(y=float(resumen['Completadas'].mean()), line_dash="dash", line_color="#9CA3AF")
            fig_s.add_vline(x=float(resumen['Horas extras'].mean()), line_dash="dash", line_color="#9CA3AF")
            fig_s = _estilo_grafica(fig_s, "Horas extras contra servicios completados (las líneas son el promedio del equipo)", 380)
            fig_s.update_xaxes(title_text="Horas extras", range=[0, max(float(LIMITE_HORAS_EXTRAS), float(resumen['Horas extras'].max())) * 1.15])
            fig_s.add_vline(x=LIMITE_HORAS_EXTRAS, line_dash="dot", line_color="#DC2626",
                            annotation_text=f"Límite {LIMITE_HORAS_EXTRAS} h", annotation_position="top")
            fig_s.update_yaxes(title_text="Servicios completados")
            fig_s.add_annotation(xref="paper", yref="paper", x=1, y=0, text="Más horas extras, menos servicios", showarrow=False,
                                 xanchor="right", yanchor="bottom", font=dict(color="#991b1b", size=11))
            fig_s.add_annotation(xref="paper", yref="paper", x=0, y=1, text="Menos horas extras, más servicios", showarrow=False,
                                 xanchor="left", yanchor="top", font=dict(color="#166534", size=11))
            mostrar_grafica(fig_s, use_container_width=True)
            cmp_cols = ['Chofer', 'Completadas', '% de servicios', 'Horas extras', 'Horas sobre el límite', '% de horas extras',
                        'Servicios por hora extra', 'Horas extras por servicio', 'Diagnóstico']
            _entero = lambda v: f"{int(v + 0.5)}"   # sin decimales (redondeo normal: 8.5 → 9)
            estilo_cmp = resumen[cmp_cols].style.format({
                'Horas extras': _entero, 'Horas sobre el límite': _entero, 'Horas extras por servicio': _entero,
                'Servicios por hora extra': "{:.2f}"}, na_rep="—").map(
                lambda v: 'color: #991b1b; font-weight: bold;' if v > 0 else '', subset=['Horas sobre el límite']).map(
                lambda v: {"Revisar": 'background-color: #fee2e2; color: #991b1b; font-weight: bold;',
                           "Eficiente": 'background-color: #dcfce7; color: #166534; font-weight: bold;',
                           "Equilibrado": 'background-color: #fef9c3; color: #854d0e; font-weight: bold;'}.get(v, ''),
                subset=['Diagnóstico'])
            mostrar_tabla(estilo_cmp, use_container_width=True, hide_index=True,
                          column_config=config_barras(resumen, ['% de servicios', '% de horas extras'], formato="%.1f%%", maximo=100))
            st.caption(f"Revisar: su parte de las horas extras del equipo supera en {BRECHA_DIAGNOSTICO} puntos o más su parte de los servicios, "
                       f"o rebasó el límite permitido de {LIMITE_HORAS_EXTRAS} horas extras por catorcena. "
                       "Eficiente: ocurre lo contrario. Equilibrado: están parejas.")

        with st.expander("Detalle por día"):
            if diario.empty:
                estado_vacio("Todavía no hay servicios completados en esta catorcena.")
            else:
                dv = diario.sort_values(['Día', 'Chofer']).copy()
                dv['Día'] = dv['Día'].map(lambda x: f"{x:%d/%m/%Y}")
                mostrar_tabla(dv, use_container_width=True, hide_index=True)
        with st.expander("Detalle de solicitudes de la catorcena"):
            nombres_det = ["Todos"] + list(resumen['Chofer'])
            ch_det = st.selectbox("Chofer:", nombres_det, key="rc_det")
            det = serv_periodo.copy()
            if ch_det != "Todos":
                det = det[det['Chofer'].str.lower() == str(ch_det).lower()]
            det = det[['Fecha_Entregado', 'Chofer', 'CUC', 'Cliente', 'Movimiento', 'Proyecto', 'Equipo', 'Modelo', 'Serie', 'Status']].rename(columns={'Fecha_Entregado': 'Fecha Entrega'})
            mostrar_tabla(det, use_container_width=True, hide_index=True)

    # ----- Horas extras (solo administradores pueden capturar) -----
    if st.session_state['autenticado']:
        with st.expander("Capturar horas extras de la catorcena"):
            nombres_he = list(dict.fromkeys([str(c).strip() for c in choferes_base] + list(resumen['Chofer'] if not resumen.empty else [])))
            he_ini = df_he_r[df_he_r['Catorcena_Inicio'].astype(str) == inicio_sel.isoformat()]
            he_prev = {str(r_['Chofer']).strip().lower(): (r_['Horas_Extras'], r_['Observaciones']) for _, r_ in he_ini.iterrows()}
            st.caption(f"Catorcena del {inicio_sel:%d/%m/%Y} al {fin_sel:%d/%m/%Y}. Escribe el total de horas extras de cada chofer en la catorcena.")
            with st.form(f"form_horas_extras_{inicio_sel.isoformat()}"):
                captura = {}
                for ch_ in nombres_he:
                    h_prev, o_prev = he_prev.get(ch_.lower(), ("0", ""))
                    try:
                        h_prev_f = int(float(h_prev) + 0.5)   # horas completas
                    except (ValueError, TypeError):
                        h_prev_f = 0
                    x1, x2, x3 = st.columns([2, 1, 3])
                    x1.markdown(f"**{ch_}**")
                    horas_in = x2.number_input("Horas extras", min_value=0, max_value=300, step=1, value=h_prev_f, format="%d",
                                               key=f"he_h_{inicio_sel.isoformat()}_{ch_}", label_visibility="collapsed")
                    obs_in = x3.text_input("Observaciones", value=str(o_prev), key=f"he_o_{inicio_sel.isoformat()}_{ch_}",
                                           placeholder="Observaciones (opcional)", label_visibility="collapsed")
                    captura[ch_] = (horas_in, obs_in.strip())
                guardar_he = st.form_submit_button(":material/save: Guardar horas extras")
            if guardar_he:
                df_resto = df_he_r[df_he_r['Catorcena_Inicio'].astype(str) != inicio_sel.isoformat()]
                nuevas_he = [{"Catorcena_Inicio": inicio_sel.isoformat(), "Chofer": ch_, "Horas_Extras": f"{h_:g}", "Observaciones": o_}
                             for ch_, (h_, o_) in captura.items() if h_ > 0 or o_]
                df_nuevo_he = pd.concat([df_resto, pd.DataFrame(nuevas_he, columns=COLUMNAS_HORAS_EXTRAS)], ignore_index=True)
                if guardar_horas_extras(df_nuevo_he):
                    st.success("Horas extras guardadas.")
                    time.sleep(1.2)
                    st.rerun()

    st.caption("Los PDF para imprimir (reporte general y hojas por chofer) están en «Exportar a Excel» › Rendimiento de Choferes.")

elif menu == "Solicitudes Diarias":
    render_banner("calendario", "Solicitudes Diarias", "Seguimiento de solicitudes por fecha.")
    
    if st.session_state['es_chofer']:
        chofer_activo = st.session_state['nombre_chofer']
        st.markdown(
            f'<div class="chofer-hola"><div class="ic">{svg_icono("usuario", 26)}</div><div>'
            f'<div class="hi">Hola, {_html.escape(str(chofer_activo))}</div>'
            '<div class="sb">Aquí están tus solicitudes asignadas. Elige una para actualizar su estatus y motivo.</div>'
            '</div></div>',
            unsafe_allow_html=True
        )
        if st.button(":material/logout: Cerrar sesión", key="btn_logout_chofer_main"):
            _cerrar_sesion()
            st.rerun()
    elif st.session_state['autenticado']:
        st.info(f"**Panel de Administrador:** Puede visualizar cualquier solicitud del día y actualizar su estatus o motivo directamente.")
    elif st.session_state['es_gerente']:
        st.info(f"**Panel de Gerencia:** Consulta ejecutiva de las solicitudes programadas del día.")
    
    st.markdown("---")
    
    df_sol_diarias = cargar_solicitudes()
    if st.session_state['autenticado'] or st.session_state['es_chofer']:
        guardia_cambios_externos("solicitudes", df_sol_diarias, COLUMNAS_SOLICITUDES)
    
    if not df_sol_diarias.empty:
        def limpiar_fecha_str(val):
            val_s = str(val).strip()
            if not val_s or val_s.lower() == 'nan' or val_s.lower() == 'nat':
                return ""
            if re.match(r'^\d{4}-\d{2}-\d{2}$', val_s[:10]):
                return val_s[:10]
            dt_parsed = pd.to_datetime(val_s, errors='coerce', dayfirst=True)
            if not pd.isna(dt_parsed):
                return dt_parsed.strftime('%Y-%m-%d')
            return val_s[:10]

        df_sol_diarias['Fecha_Entregado_Limpia'] = df_sol_diarias['Fecha_Entregado'].apply(limpiar_fecha_str)
        
        # Filtrado previo si es chofer por su nombre en la columna 'Ruta'
        df_base_consulta = df_sol_diarias.copy()
        if st.session_state['es_chofer']:
            chofer_activo = st.session_state['nombre_chofer']
            df_base_consulta = df_base_consulta[df_base_consulta['Ruta'].str.strip().str.lower() == chofer_activo.lower()].copy()

        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            fecha_consulta = st.date_input("Seleccione la Fecha:", value=date.today(), key="input_fecha_sol_diarias")
        
        fecha_consulta_str = fecha_consulta.strftime("%Y-%m-%d")
        df_filtradas_dia = df_base_consulta[df_base_consulta['Fecha_Entregado_Limpia'] == fecha_consulta_str].copy()
        
        canales_disponibles = ["Todos"] + sorted(df_filtradas_dia['Canal'].dropna().unique().tolist()) if not df_filtradas_dia.empty else ["Todos"]
        with col_f2:
            filtro_canal_dia = st.selectbox("Filtrar por Canal:", canales_disponibles, key="filtro_canal_sol_diarias")
        
        if filtro_canal_dia != "Todos":
            df_filtradas_dia = df_filtradas_dia[df_filtradas_dia['Canal'] == filtro_canal_dia]
            
        jefes_disponibles = ["Todos"] + sorted(df_filtradas_dia['Jefe_de_Venta'].dropna().unique().tolist()) if not df_filtradas_dia.empty else ["Todos"]
        with col_f3:
            filtro_jefe_dia = st.selectbox("Filtrar por Jefe de Venta:", jefes_disponibles, key="filtro_jefe_sol_diarias")
            
        if filtro_jefe_dia != "Todos":
            df_filtradas_dia = df_filtradas_dia[df_filtradas_dia['Jefe_de_Venta'] == filtro_jefe_dia]
        
        _st_dia = df_filtradas_dia['Status'].astype(str).str.strip().str.lower()
        _total_dia = len(df_filtradas_dia)
        _pend_dia = int((_st_dia == 'pendiente').sum())
        _comp_dia = int(_st_dia.isin(['entregado', 'levantado', 'realizado', 'transferido']).sum())
        _canc_dia = int((_st_dia == 'cancelado').sum())
        kd1, kd2, kd3, kd4 = st.columns(4)
        with kd1:
            render_kpi("Solicitudes del día", _total_dia, fecha_consulta.strftime("%d/%m/%Y"), "#1F2937")
        with kd2:
            render_kpi("Pendientes", _pend_dia, porcentaje_texto(_pend_dia, _total_dia), "#F59E0B")
        with kd3:
            render_kpi("Completadas", _comp_dia, porcentaje_texto(_comp_dia, _total_dia), "#16A34A")
        with kd4:
            render_kpi("Canceladas", _canc_dia, porcentaje_texto(_canc_dia, _total_dia), "#DC2626")

        st.markdown("### Detalle de solicitudes")
        
        if not df_filtradas_dia.empty:
            # Panel interactivo de actualización de estatus y motivo disponible tanto para Admins como para Choferes
            if st.session_state['es_chofer'] or st.session_state['autenticado']:
                st.markdown("---")
                st.markdown("#### Actualización de Estatus y Motivo en Ruta")
                
                indices_dia = df_filtradas_dia.index.tolist()
                def format_opcion_usuario(idx_i):
                    r = df_sol_diarias.loc[idx_i]
                    ruta_txt = f" | Ruta: {r['Ruta']}" if not st.session_state['es_chofer'] else ""
                    return f"CUC: {r['CUC']} - Cliente: {r['Cliente']} (Modelo: {r['Modelo']}{ruta_txt} | Estatus: {r['Status']})"
                
                idx_sel_user = st.selectbox("Seleccione la solicitud que desea actualizar:", indices_dia, format_func=format_opcion_usuario, key="sel_solicitud_diaria_act")
                
                if idx_sel_user < len(df_sol_diarias):
                    row_user = df_sol_diarias.loc[idx_sel_user]
                    mov_u = str(row_user.get('Movimiento', 'Entrega'))
                    status_permitidos_u = obtener_status_validos(mov_u)
                    
                    st.markdown("")
                    with st.form(f"form_usuario_update_{idx_sel_user}"):
                        st.markdown(f"**Cliente:** `{row_user['Cliente']}` | **CUC:** `{row_user['CUC']}` | **Modelo:** `{row_user['Modelo']}` | **Serie:** `{row_user['Serie']}`")
                        
                        st_actual = row_user['Status']
                        idx_def = status_permitidos_u.index(st_actual) if st_actual in status_permitidos_u else 0
                        
                        nuevo_estatus_user = st.selectbox("Cambiar Estatus:", status_permitidos_u, index=idx_def, key=f"new_st_u_{idx_sel_user}")
                        observacion_user = st.text_input("Motivo / Comentarios:", value=str(row_user.get('Observaciones', '')), key=f"obs_u_{idx_sel_user}").strip()
                        
                        st.markdown("<br>", unsafe_allow_html=True)
                        btn_guardar_user = st.form_submit_button(":material/save: Guardar y Actualizar Estatus")
                        
                        if btn_guardar_user:
                            df_sol_diarias.loc[idx_sel_user, 'Status'] = nuevo_estatus_user
                            if observacion_user:
                                df_sol_diarias.loc[idx_sel_user, 'Observaciones'] = observacion_user
                                
                            if guardar_solicitudes_seguro(df_sol_diarias):
                                serie_usr = str(row_user.get('Serie', '')).strip()
                                modelo_usr = str(row_user.get('Modelo', '')).strip()
                                cliente_usr = str(row_user.get('Cliente', '')).strip()
                                cuc_usr = str(row_user.get('CUC', '')).strip()
                                
                                status_ok_eliminar = ["entregado", "realizado", "transferido"]
                                if nuevo_estatus_user.strip().lower() in status_ok_eliminar and serie_usr:
                                    if not df_inv.empty and serie_en_inventario(df_inv, serie_usr):
                                        df_inv = quitar_serie(df_inv, serie_usr)
                                        guardar_datos(df_inv)
                                        usr_tipo_log = st.session_state['usuario_actual']
                                        registrar_historial(serie_usr, modelo_usr, f"SOLICITUD {nuevo_estatus_user.upper()} ({usr_tipo_log.upper()})", f"Usuario: {usr_tipo_log} | Cliente: {cliente_usr} | CUC: {cuc_usr} | Actualizado en Solicitudes Diarias")
                                
                                st.success("¡Estatus y motivo actualizados con éxito!")
                                time.sleep(1.5)
                                st.rerun()
                            else:
                                st.error("Error al guardar el cambio en el archivo de solicitudes.")
                
                st.markdown("---")

            # Mostrar la tabla general informativa del día
            df_tabla_diaria = df_filtradas_dia[['Proyecto', 'CUC', 'Cliente', 'Modelo', 'Serie', 'Año', 'Canal', 'Jefe_de_Venta', 'Supervisor', 'Ruta', 'Movimiento', 'Status', 'Observaciones']].copy()
            df_tabla_diaria = df_tabla_diaria.rename(columns={'Jefe_de_Venta': 'Jefe de Venta', 'Observaciones': 'Motivo / Comentarios'})
            if st.session_state['es_chofer']:
                tarjetas_solicitudes(df_tabla_diaria)
            else:
                mostrar_tabla(df_tabla_diaria.style.map(colorear_status, subset=['Status']).map(colorear_anio, subset=['Año']), use_container_width=True, hide_index=True)
            st.success(f"Se encontraron {len(df_tabla_diaria)} solicitudes registradas bajo los criterios seleccionados.")
        else:
            if st.session_state['es_chofer']:
                estado_vacio(f"No hay solicitudes asignadas a su nombre ('{st.session_state['nombre_chofer']}') para el día {fecha_consulta_str}.")
            else:
                estado_vacio(f"No hay solicitudes registradas que coincidan con los filtros seleccionados para el día {fecha_consulta_str}.")
    else:
        estado_vacio("El archivo de solicitudes se encuentra vacío.")

# --- APARTADO: ESPECIFICACIONES DE EQUIPOS (MEJORADO CON FILTRO POR TIPO Y MODELO) ---
elif menu == "Catálogo de Equipos":
    render_banner("especificaciones", "Especificaciones", "Consulta marca, dimensiones, capacidad, puertas y consumo de energía de cada modelo de enfriador y equipo de frío.")
    
    # CARGA EXCLUSIVA DE EXCEL DE ESPECIFICACIONES PARA ADMINISTRADORES
    if st.session_state.get('autenticado', False):
        with st.expander(":material/build: [Administrador] Actualizar o Subir Tabla de Especificaciones via Excel", expanded=False):
            st.markdown("Sube un archivo Excel con las columnas: `Modelo`, `Tipo`, `Marca`, `Puertas`, `Capacidad (Litros)`, `Dimensiones (Al x An x Pr)`, `Consumo de Energía`.")
            archivo_specs = st.file_uploader("Archivo Excel de Especificaciones", type=["xlsx", "xls"], key="up_specs")
            if archivo_specs is not None:
                try:
                    df_nuevo_s = pd.read_excel(archivo_specs, dtype=str).fillna("")
                    if st.button(":material/send: Guardar y Actualizar Especificaciones"):
                        if guardar_especificaciones(normalizar_especificaciones(df_nuevo_s)):
                            st.success("¡Especificaciones actualizadas correctamente desde el archivo Excel!")
                            time.sleep(1.5)
                            st.rerun()
                except Exception as e:
                    st.error(f"Error al leer el archivo: {e}")

        with st.expander(":material/image: [Administrador] Cargar imágenes de modelos", expanded=False):
            st.markdown("Sube varias imágenes a la vez. **El nombre de cada archivo debe ser el modelo** (ej. `V17.jpg`). No importan mayúsculas ni la extensión.")
            _df_todos = cargar_especificaciones()
            _modelos_csv = _df_todos['Modelo'].dropna().astype(str).str.strip().tolist() if 'Modelo' in _df_todos.columns else []
            _mapa_modelos = {_clave_modelo(m): m for m in _modelos_csv}
            archivos_img = st.file_uploader("Imágenes (JPG / PNG / WEBP)", type=["jpg", "jpeg", "png", "webp"],
                                            accept_multiple_files=True, key="up_imgs_modelos")
            if archivos_img:
                reconocidos = [(a, _mapa_modelos[_clave_modelo(os.path.splitext(a.name)[0])]) for a in archivos_img
                               if _clave_modelo(os.path.splitext(a.name)[0]) in _mapa_modelos]
                sin_match = [a.name for a in archivos_img if _clave_modelo(os.path.splitext(a.name)[0]) not in _mapa_modelos]
                st.write(f"{len(reconocidos)} coinciden con un modelo del catálogo.")
                if sin_match:
                    st.warning("Sin modelo coincidente (revisa el nombre): " + ", ".join(sin_match))
                if db_activa():
                    st.info("Las imágenes que subas aquí se guardan de forma permanente en la base de datos.")
                else:
                    st.info("Lo que se sube aquí es temporal en Streamlit Cloud (se pierde al reiniciar). Para que sea permanente, copia las imágenes a la carpeta img_equipos/ del repositorio.")
                if reconocidos and st.button(":material/save: Guardar imágenes"):
                    try:
                        with st.spinner("Procesando imágenes..."):
                            for archivo, modelo in reconocidos:
                                guardar_imagen_local(procesar_imagen_jpeg(archivo), modelo)
                        st.success(f"{len(reconocidos)} imagen(es) guardada(s) de forma temporal.")
                        time.sleep(1.2)
                        st.rerun()
                    except RuntimeError as e_g:
                        st.error(f"{e_g}")
                    except OSError as e_g:
                        st.error(f"No se pudo guardar: {e_g}")
            _idx_img = indice_imagenes()
            _faltan = [m for m in _modelos_csv if _clave_modelo(m) not in _idx_img]
            st.caption(f"{len(_modelos_csv) - len(_faltan)} de {len(_modelos_csv)} modelos con imagen.")
            if _faltan:
                st.markdown("**Modelos sin imagen:** " + ", ".join(_faltan))

    df_specs = cargar_especificaciones()
    _idx_img = indice_imagenes()
    for _c in COLUMNAS_ESPECIFICACIONES:
        if _c not in df_specs.columns:
            df_specs[_c] = ""
    df_specs['Modelo'] = df_specs['Modelo'].astype(str).str.strip()
    df_specs['_litros'] = pd.to_numeric(df_specs['Capacidad (Litros)'].astype(str).str.extract(r'(\d+[.,]?\d*)')[0].str.replace(',', '.'), errors='coerce')
    df_specs['_con_img'] = df_specs['Modelo'].apply(lambda m: _clave_modelo(m) in _idx_img)

    # Resumen del catálogo
    _total = len(df_specs)
    _n_img = int(df_specs['_con_img'].sum())
    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi("Modelos en catálogo", _total, "Registrados con especificaciones", "#1F2937")
    with k2:
        render_kpi("Tipos de equipo", df_specs['Tipo'].replace("", pd.NA).dropna().nunique(), "Categorías distintas", "#005B8C")
    with k3:
        render_kpi("Modelos con imagen", _n_img, porcentaje_texto(_n_img, _total, "del catálogo"), "#E60012")

    # Filtros
    f1, f2, f3 = st.columns([2, 1.3, 1.5])
    with f1:
        busqueda_spec = st.text_input("Buscar modelo", placeholder="Ej. V17").strip()
    with f2:
        tipos_disponibles = ["Todos"] + sorted([t for t in df_specs['Tipo'].dropna().unique().tolist() if str(t).strip()])
        filtro_tipo_spec = st.selectbox("Tipo de equipo", tipos_disponibles)
    with f3:
        orden_spec = st.selectbox("Ordenar por", ["Modelo (A-Z)", "Capacidad (mayor a menor)", "Capacidad (menor a mayor)"])

    if busqueda_spec:
        df_specs = df_specs[df_specs['Modelo'].str.contains(busqueda_spec, case=False, na=False)]
    if filtro_tipo_spec != "Todos":
        df_specs = df_specs[df_specs['Tipo'] == filtro_tipo_spec]
    if orden_spec == "Capacidad (mayor a menor)":
        df_specs = df_specs.sort_values('_litros', ascending=False, na_position='last')
    elif orden_spec == "Capacidad (menor a mayor)":
        df_specs = df_specs.sort_values('_litros', ascending=True, na_position='last')
    else:
        df_specs = df_specs.sort_values('Modelo', key=lambda c: c.str.lower())

    vista_spec = st.radio("Vista", ["Tarjetas", "Tabla comparativa"], horizontal=True, label_visibility="collapsed")
    st.markdown(f'<div class="sp-count">Mostrando <b>{len(df_specs)}</b> de <b>{_total}</b> modelos</div>', unsafe_allow_html=True)

    if df_specs.empty:
        st.warning("No se encontraron equipos con los filtros seleccionados.")
    elif vista_spec.startswith("Tabla"):
        _cols_tabla = COLUMNAS_ESPECIFICACIONES
        _df_tabla = df_specs[_cols_tabla].copy()
        _df_tabla.insert(1, 'Imagen', df_specs['_con_img'].map({True: "Sí", False: "—"}))
        mostrar_tabla(_df_tabla, use_container_width=True, hide_index=True)
    else:
        POR_PAGINA = 9
        _paginas = max(1, -(-len(df_specs) // POR_PAGINA))
        pagina = 1
        if _paginas > 1:
            pagina = st.number_input(f"Página (de {_paginas})", min_value=1, max_value=_paginas, value=1, step=1)
        _pagina_df = df_specs.iloc[(pagina - 1) * POR_PAGINA: pagina * POR_PAGINA]
        _filas = [r for _, r in _pagina_df.iterrows()]
        for i in range(0, len(_filas), 3):
            cols_cards = st.columns(3)
            for col, fila in zip(cols_cards, _filas[i:i + 3]):
                with col:
                    _ruta_f = _idx_img.get(_clave_modelo(fila['Modelo']))
                    st.markdown(tarjeta_equipo_html(fila, _ruta_f), unsafe_allow_html=True)
                    _kb = f"amp_{pagina}_{_clave_modelo(fila['Modelo'])}"
                    if _ruta_f:
                        if _boton_ancho(":material/zoom_in: Ampliar imagen", key=_kb):
                            if _ventana_ampliada:
                                _ventana_ampliada(fila.to_dict(), _ruta_f)
                            else:
                                _contenido_ampliado(fila.to_dict(), _ruta_f)
                    else:
                        _boton_ancho(":material/image_not_supported: Sin imagen", key=_kb, disabled=True)
                    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

# 4. INVENTARIO GENERAL Y BUSCADOR (SOLO ADMINISTRADORES)
elif menu == "Inventario General" and (st.session_state['autenticado'] or st.session_state['es_gerente']):
    render_banner("inventario", "Inventario General", "Inventario actual de equipos.")
    
    df_con_dias = calcular_dias_sin_movimiento(df_inv)
    
    with st.expander(":material/search: Filtros Avanzados y Búsqueda Rápida", expanded=False):
        f_col1, f_col2, f_col3 = st.columns(3)
        with f_col1:
            busqueda = st.text_input("Buscar Serie o Modelo:").strip()
            filtro_tipo = st.selectbox("Filtrar por Tipo:", ["Todos"] + TIPOS_EQUIPO)
        with f_col2:
            filtro_imagen = st.selectbox("Filtrar por Imagen:", ["Todos"] + OPCIONES_IMAGEN)
            filtro_canal = st.selectbox("Filtrar por Canal:", ["Todos"] + [c for c in OPCIONES_CANALES_SOL if c not in ["Otro", "Uso Interno", "Eventos Especiales"]], key="filtro_canal_inv")
        with f_col3:
            filtro_ubicacion = st.selectbox("Filtrar por Ubicación:", ["Todos"] + UBICACIONES)
            filtro_estatus = st.selectbox("Filtrar por Estatus:", ["Todos"] + ESTATUS)

    df_filtrado = df_con_dias.copy()

    if 'busqueda' in locals() and busqueda:
        df_filtrado = df_filtrado[
            df_filtrado['Serie'].str.contains(busqueda, case=False, na=False) | 
            df_filtrado['Modelo'].str.contains(busqueda, case=False, na=False)
        ]
    if 'filtro_tipo' in locals() and filtro_tipo != "Todos":
        df_filtrado = df_filtrado[df_filtrado['Tipo'] == filtro_tipo]
    if 'filtro_imagen' in locals() and filtro_imagen != "Todos":
        df_filtrado = df_filtrado[df_filtrado['Imagen'] == filtro_imagen]
    if 'filtro_canal' in locals() and filtro_canal != "Todos":
        df_filtrado = df_filtrado[df_filtrado['Canal'] == filtro_canal]
    if 'filtro_ubicacion' in locals() and filtro_ubicacion != "Todos":
        df_filtrado = df_filtrado[df_filtrado['Ubicación'] == filtro_ubicacion]
    if 'filtro_estatus' in locals() and filtro_estatus != "Todos":
        df_filtrado = df_filtrado[df_filtrado['Estatus'] == filtro_estatus]

    st.markdown("<br>", unsafe_allow_html=True)
    
    st.markdown("### Resumen Ejecutivo")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    total_eq = len(df_filtrado)
    en_taller = len(df_filtrado[df_filtrado['Ubicación'] == 'En taller']) if not df_filtrado.empty else 0
    para_reparar = len(df_filtrado[(df_filtrado['Estatus'] == 'Para Reparar') & (df_filtrado['Ubicación'] != 'En taller')]) if not df_filtrado.empty else 0
    nuevos = len(df_filtrado[df_filtrado['Estatus'] == 'Nuevo']) if not df_filtrado.empty else 0
    reparados = len(df_filtrado[df_filtrado['Estatus'] == 'Reparado']) if not df_filtrado.empty else 0

    with col1:
        render_kpi("Total de equipos", total_eq, "Con los filtros aplicados", "#1F2937")
    with col2:
        render_kpi("En taller", en_taller, porcentaje_texto(en_taller, total_eq), "#EA7A1A")
    with col3:
        render_kpi("Para reparar", para_reparar, porcentaje_texto(para_reparar, total_eq), "#DC2626")
    with col4:
        render_kpi("Nuevos", nuevos, porcentaje_texto(nuevos, total_eq), "#16A34A")
    with col5:
        render_kpi("Reparados", reparados, porcentaje_texto(reparados, total_eq), "#0F766E")
        
    st.markdown("<br>", unsafe_allow_html=True)

    if not df_filtrado.empty:
        st.markdown("### Distribución del inventario")
        g1, g2 = st.columns(2)
        with g1:
            mostrar_grafica(grafica_dona(df_filtrado, 'Estatus', 'Equipos por estatus', COLOR_ESTATUS), use_container_width=True)
        with g2:
            mostrar_grafica(grafica_barras_conteo(df_filtrado, 'Ubicación', 'Equipos por ubicación', COLOR_UBICACION), use_container_width=True)

        if 'Días sin movimiento' in df_filtrado.columns:
            df_estadia_gen = df_filtrado[~df_filtrado['Ubicación'].isin(UBICACIONES_SIN_ESTADIA)]
            if not df_estadia_gen.empty:
                st.markdown("### Estadía del inventario")
                g3, g4 = st.columns(2)
                with g3:
                    mostrar_grafica(grafica_antiguedad(df_estadia_gen), use_container_width=True)
                with g4:
                    mostrar_grafica(grafica_top_modelos(df_estadia_gen), use_container_width=True)
                st.caption("Excluye equipos en uso interno, en proceso de baja y asignados a cliente.")

        st.markdown("### Detalle de equipos")

    columnas_visibles = ["Serie", "Modelo", "Año", "Tipo", "Imagen", "Canal", "Ubicación", "Estatus", "Días sin movimiento", "Ultimo_Movimiento"]
    df_filtrado = df_filtrado[[col for col in columnas_visibles if col in df_filtrado.columns]]
    
    if not df_filtrado.empty and 'Días sin movimiento' in df_filtrado.columns:
        df_filtrado['Días sin movimiento'] = pd.to_numeric(df_filtrado['Días sin movimiento'], errors='coerce')
        df_filtrado = df_filtrado.sort_values(by='Días sin movimiento', ascending=False)
    
    if not df_filtrado.empty:
        df_mostrar = df_filtrado.copy()
        if 'Ultimo_Movimiento' in df_mostrar.columns:
            df_mostrar['Ultimo_Movimiento'] = pd.to_datetime(df_mostrar['Ultimo_Movimiento'], errors='coerce').dt.strftime('%Y-%m-%d').fillna(df_mostrar['Ultimo_Movimiento'])
            df_mostrar = df_mostrar.rename(columns={'Ultimo_Movimiento': 'Último Movimiento'})

        df_estilizado = df_mostrar.style.map(colorear_ubicaciones, subset=['Ubicación'])
        if 'Año' in df_mostrar.columns:
            df_estilizado = df_estilizado.map(colorear_anio, subset=['Año'])
        if 'Días sin movimiento' in df_filtrado.columns:
            df_estilizado = df_estilizado.map(colorear_dias, subset=['Días sin movimiento'])
        mostrar_tabla(df_estilizado, use_container_width=True, hide_index=True)
    else:
        mostrar_tabla(df_filtrado, use_container_width=True, hide_index=True)

# 5. SOLICITUDES (SOLO ADMINISTRADORES)
elif menu == "Solicitudes" and st.session_state['autenticado']:
    render_banner("solicitudes", "Solicitudes", "Registro de solicitudes y entregas de equipos.")
    
    modo_solicitud = st.radio(
        "Selecciona una acción:", 
        [
            "Registrar Nueva Solicitud", 
            "Actualizar o Eliminar Solicitudes",
            "Historial de Solicitudes OK",
            "Importar Archivo Excel de Solicitudes",
            "Unificar Nombres"
        ], 
        horizontal=True
    )
    st.markdown("---")
    
    df_sol = cargar_solicitudes()
    guardia_cambios_externos("solicitudes", df_sol, COLUMNAS_SOLICITUDES)
    
    if modo_solicitud == "Registrar Nueva Solicitud":
        titulo_paso(1, "Tipo de solicitud", "#111827")
        col_p1, col_m1, col_v1 = st.columns([2, 2, 2])
        with col_p1:
            proyecto = st.selectbox("Proyecto:", OPCIONES_PROYECTOS, key="widget_proyecto_nuevo")
        with col_m1:
            movimiento = st.selectbox(
                "Movimiento:", 
                OPCIONES_MOVIMIENTO_SOL, 
                key="widget_movimiento", 
                on_change=actualizar_estatus_formulario
            )
        with col_v1:
            st.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
            st.checkbox("Capturar varias series (una solicitud por serie)", key="widget_multi_series")

        titulo_paso(2, "Cliente", "#D95F00")
        cc1, cc2 = st.columns(2)
        with cc1:
            cuc = st.text_input("CUC:", key="sol_cuc", on_change=autocompletar_cliente, args=("sol_cuc", "sol_cliente", "sol_cliente_auto")).strip()
        with cc2:
            cliente_sol = st.text_input("Nombre de Cliente:", key="sol_cliente").strip()
            pista_cliente("sol_cuc", "sol_cliente", "sol_cliente_auto")
        
        with st.form("form_solicitud_nueva_ordenada", clear_on_submit=False):
            titulo_paso(3, "Equipo solicitado", "#B45309")
            col_e1, col_e2, col_e3 = st.columns(3)
            with col_e1:
                equipo_tipo = st.selectbox("Equipo:", TIPOS_EQUIPO)
            with col_e2:
                modelo_sol = st.text_input("Modelo:").strip()
            with col_e3:
                if st.session_state.get('form_movimiento') == "Entrega":
                    anio_sol_sel = st.selectbox("Año solicitado:", OPCIONES_ANIO_SOLICITADO,
                                                help="Antigüedad del equipo que piden cuando todavía no hay serie asignada.")
                else:
                    anio_sol_sel = "Sin especificar"
                anio_solicitado = "" if anio_sol_sel == "Sin especificar" else anio_sol_sel
            if st.session_state.get("widget_multi_series"):
                serie_sol = st.text_area("Series (una por línea o separadas por coma):", height=120)
            else:
                serie_sol = st.text_input("Número de Serie (Opcional):").strip()

            titulo_paso(4, "Estatus y fechas", "#4D7C0F")
            col_s1, col_s2, col_s3 = st.columns(3)
            with col_s1:
                status_permitidos_nuevos = obtener_status_validos(st.session_state['form_movimiento'])
                idx_st_default = 0
                if st.session_state['form_status'] in status_permitidos_nuevos:
                    idx_st_default = status_permitidos_nuevos.index(st.session_state['form_status'])
                status_sol = st.selectbox("Status:", status_permitidos_nuevos, index=idx_st_default, key="widget_status")
            with col_s2:
                fecha_recibido = st.date_input("Fecha de Recibido", value=date.today())
            with col_s3:
                incluir_fecha_entregado = st.checkbox("¿Asignar Fecha Entrega ahora?", value=False)
                fecha_entregado = st.date_input("Fecha Entrega", value=date.today())

            titulo_paso(5, "Asignación y detalles", "#6B7280")
            col_a1, col_a2, col_a3 = st.columns(3)
            with col_a1:
                canal_sol = st.selectbox("Canal:", OPCIONES_CANALES_SOL)
            with col_a2:
                ruta_sol = selector_ruta("Chofer / Ruta (Opcional):", "ruta_nueva_sol")
            with col_a3:
                jefe_sol = selector_jefe("Jefe de Venta:", "jefe_nueva_sol")
            col_b1, col_b2 = st.columns(2)
            with col_b1:
                supervisor = selector_jefe("Supervisor (Opcional):", "sup_nueva_sol", campo="Supervisor")
            with col_b2:
                motivo_sol = st.text_input("Motivo:").strip()
            observaciones = st.text_area("Observaciones (Obligatorio si Canal es 'Otro'):").strip()
            
            submit_sol = st.form_submit_button(":material/save: Guardar Solicitud")
            
            if submit_sol:
                if st.session_state.get("widget_multi_series"):
                    series_lista = parsear_series(serie_sol)
                else:
                    series_lista = [serie_sol] if serie_sol else [""]
                movimiento_final = st.session_state['form_movimiento']
                status_validos_actuales = obtener_status_validos(movimiento_final)
                
                if status_sol not in status_validos_actuales:
                    st.error(f"ADVERTENCIA: Los datos son incorrectos. Para el movimiento '{movimiento_final}' NO está permitido el estatus '{status_sol}'. Opciones válidas: {', '.join(status_validos_actuales)}. Corríjalo para continuar.")
                    st.stop()
                elif canal_sol == "Otro" and not observaciones:
                    st.error("El campo Observaciones es obligatorio cuando el Canal es 'Otro'.")
                    st.stop()
                elif not cuc or not modelo_sol or not cliente_sol:
                    st.error("Por favor, ingresa al menos el CUC, el Modelo y el Cliente.")
                    st.stop()
                elif st.session_state.get("widget_multi_series") and not series_lista:
                    st.error("Activaste 'Capturar varias series', pero no escribiste ninguna serie.")
                    st.stop()
                elif (_r_jefe := resolver_jefe(jefe_sol, "nueva_sol"))[1] is not None:
                    st.warning(_r_jefe[1])
                    st.stop()
                elif (_r_sup := resolver_jefe(supervisor, "nueva_sol_sup", campo="Supervisor"))[1] is not None:
                    st.warning(_r_sup[1])
                    st.stop()
                elif (_aviso_dup := aviso_series_pendientes(df_sol, series_lista)) and \
                        st.session_state.get("_dup_conf_nueva") != "|".join(sorted(_limpiar_nombre(x).casefold() for x in series_lista)):
                    st.session_state["_dup_conf_nueva"] = "|".join(sorted(_limpiar_nombre(x).casefold() for x in series_lista))
                    st.warning(_aviso_dup + " Si es correcto, presiona Guardar de nuevo para confirmarlo.")
                    st.stop()
                elif status_sol.lower() in ["entregado", "realizado", "transferido", "levantado"] and not incluir_fecha_entregado:
                    st.error(f"No se guardaron los cambios: Seleccionó el estatus '{status_sol}' pero no activó ni asignó la Fecha Entrega. La solicitud no puede avanzar de estatus sin su respectiva fecha.")
                    st.stop()
                else:
                    st.session_state.pop("_dup_conf_nueva", None)
                    fecha_e_str = fecha_entregado.strftime("%Y-%m-%d") if incluir_fecha_entregado else ""
                    fecha_r_str = fecha_recibido.strftime("%Y-%m-%d")
                    
                    filas_nuevas = [{
                        "Fecha_Entregado": fecha_e_str, "Status": status_sol, "Fecha_Recibido": fecha_r_str,
                        "Proyecto": proyecto, "CUC": cuc, "Cliente": cliente_sol, "Jefe_de_Venta": _r_jefe[0],
                        "Supervisor": _r_sup[0], "Movimiento": movimiento_final, "Equipo": equipo_tipo,
                        "Modelo": modelo_sol, "Serie": ser, "Año_Solicitado": anio_solicitado, "Canal": canal_sol, "Ruta": ruta_sol,
                        "Motivo": motivo_sol, "Observaciones": observaciones
                    } for ser in series_lista]
                    df_sol = pd.concat([df_sol, pd.DataFrame(filas_nuevas)], ignore_index=True)
                    
                    if guardar_solicitudes_seguro(df_sol):
                        status_ok_eliminar = ["entregado", "realizado", "transferido"]
                        series_eliminadas, series_no_encontradas, mov_hist = [], [], []
                        if status_sol.strip().lower() in status_ok_eliminar:
                            for ser in series_lista:
                                if not ser:
                                    continue
                                if serie_en_inventario(df_inv, ser):
                                    df_inv = quitar_serie(df_inv, ser)
                                    series_eliminadas.append(ser)
                                    mov_hist.append((ser, modelo_sol, f"SOLICITUD {status_sol.upper()}", f"Cliente: {cliente_sol} | CUC: {cuc} | Eliminado automáticamente del Inventario General por estatus OK"))
                                else:
                                    series_no_encontradas.append(ser)
                                    mov_hist.append((ser, modelo_sol, f"SOLICITUD {status_sol.upper()} (SIN INVENTARIO)",
                                                     f"Movimiento: {movimiento_final} | Cliente: {cliente_sol} | CUC: {cuc} | La serie no estaba en el Inventario General; no se modificó el inventario"))
                            if series_eliminadas:
                                guardar_datos(df_inv)
                            registrar_historial_lote(mov_hist)

                        if len(series_lista) == 1:
                            ser = series_lista[0]
                            if series_eliminadas:
                                st.success(f"¡Solicitud guardada! La serie {ser} ha sido eliminada automáticamente del Inventario General debido al estatus '{status_sol}'.")
                            elif series_no_encontradas:
                                st.success("¡Solicitud guardada correctamente!")
                                st.warning(f"La serie {ser} no está en el Inventario General; la solicitud se guardó sin afectar el inventario.")
                            else:
                                st.success("¡Solicitud guardada correctamente (sin afectar el Inventario General)!")
                        else:
                            st.success(f"¡{len(series_lista)} solicitudes guardadas correctamente (una por cada serie)!")
                            if series_eliminadas:
                                st.success(f"Series eliminadas automáticamente del Inventario General por el estatus '{status_sol}': {', '.join(series_eliminadas)}")
                            if series_no_encontradas:
                                st.warning(f"Estas series no están en el Inventario General (las solicitudes se guardaron sin afectar el inventario): {', '.join(series_no_encontradas)}")
                            if not series_eliminadas and not series_no_encontradas:
                                st.caption("Con este estatus no se modifica el Inventario General.")

    elif modo_solicitud == "Actualizar o Eliminar Solicitudes":
        st.markdown("#### Buscar Solicitud en el Sistema")
        
        with st.form("form_buscar_canal"):
            b_canal = st.selectbox("Filtrar por Canal:", ["Todos"] + OPCIONES_CANALES_SOL, key="filtro_canal_busqueda_sol")
            b_cuc_busqueda = st.text_input("O busque por CUC exacto (Opcional):").strip()
            b_chofer = st.selectbox("Filtrar por Chofer:", ["Todos", "Sin chofer"] + lista_choferes(df_sol))
            b_status, b_desde, b_hasta = filtro_solicitudes_status_fecha("sol_busq", ["Pendiente", "Entregado", "Transferido", "Realizado", "Levantado", "Cancelado"])
            btn_buscar = st.form_submit_button("Buscar Solicitud")
            
        if btn_buscar:
            df_pend_busq = df_sol.copy()
            
            if b_canal != "Todos":
                df_pend_busq = df_pend_busq[df_pend_busq['Canal'] == b_canal]
            if b_cuc_busqueda:
                df_pend_busq = df_pend_busq[df_pend_busq['CUC'].str.contains(b_cuc_busqueda, case=False, na=False)]
            if b_chofer == "Sin chofer":
                df_pend_busq = df_pend_busq[df_pend_busq['Ruta'].fillna("").astype(str).str.strip().isin(["", "nan", "None"])]
            elif b_chofer != "Todos":
                df_pend_busq = df_pend_busq[df_pend_busq['Ruta'].fillna("").astype(str).str.strip().str.lower() == b_chofer.lower()]
            df_pend_busq = aplicar_filtros_solicitudes(df_pend_busq, b_status, b_desde, b_hasta)

            st.session_state['df_pend_busq_resultado'] = df_pend_busq

        if 'df_pend_busq_resultado' in st.session_state:
            df_pend_busq = st.session_state['df_pend_busq_resultado']
            
            if df_pend_busq.empty:
                st.warning("No se encontraron solicitudes con los criterios seleccionados.")
            else:
                total_pendientes = len(df_pend_busq[df_pend_busq['Status'].str.strip().str.lower() == 'pendiente'])
                st.success(f"Se encontraron {total_pendientes} solicitudes pendientes.")
                
                st.markdown("##### Listado de Solicitudes Encontradas:")
                df_mostrar_pend = df_pend_busq[['CUC', 'Cliente', 'Modelo', 'Serie', 'Canal', 'Jefe_de_Venta', 'Ruta', 'Status']].copy()
                df_mostrar_pend = df_mostrar_pend.rename(columns={'Jefe_de_Venta': 'Jefe de Venta', 'Ruta': 'Chofer'})
                mostrar_tabla(df_mostrar_pend, use_container_width=True, hide_index=True)
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                opciones_indices = df_pend_busq.index.tolist()
                
                def format_opcion(idx_item):
                    r = df_sol.loc[idx_item]
                    serie_txt = f" | Serie: {r['Serie']}" if str(r['Serie']).strip() else " | Sin Serie"
                    status_txt = f" | Status: {r['Status']}"
                    chofer_txt = f" | Chofer: {str(r['Ruta']).strip()}" if str(r['Ruta']).strip() not in ("", "nan", "None") else " | Sin chofer"
                    return f"CUC: {r['CUC']} - Cliente: {r['Cliente']} (Modelo: {r['Modelo']}{serie_txt}{status_txt}{chofer_txt})"

                with st.expander("Acciones en grupo: cambiar el Status, el chofer o eliminar varias solicitudes a la vez"):
                    _orden_st = ["Pendiente", "Entregado", "Transferido", "Realizado", "Levantado", "Cancelado"]
                    _presentes = {str(x).strip().lower() for x in df_pend_busq['Status'].dropna()}
                    estados_grp = ["Todos"] + [e for e in _orden_st if e.lower() in _presentes]
                    filtro_status_grp = st.selectbox("Filtrar por Status:", estados_grp, key="grp_filtro_status")
                    opciones_grupo = opciones_indices if filtro_status_grp == "Todos" else [
                        i for i in opciones_indices if str(df_sol.loc[i, 'Status']).strip().lower() == filtro_status_grp.lower()]
                    grp_todas = st.checkbox("Seleccionar todas las solicitudes mostradas", key="grp_todas")
                    seleccion_grupo = st.multiselect(
                        "Solicitudes del grupo:", opciones_grupo,
                        default=opciones_grupo if grp_todas else [],
                        format_func=format_opcion, key=f"grp_sel_{'todas' if grp_todas else 'manual'}_{filtro_status_grp}")
                    st.caption(f"{len(seleccion_grupo)} solicitud(es) seleccionada(s) de {len(opciones_grupo)} mostradas.")

                    st.markdown("**Cambiar Status de las seleccionadas**")
                    g1, g2 = st.columns(2)
                    with g1:
                        status_grupo = st.selectbox("Nuevo Status:", ["Pendiente", "Entregado", "Transferido", "Realizado", "Levantado", "Cancelado"], key="grp_status")
                    with g2:
                        fecha_grupo = st.date_input("Fecha Entrega (para Entregado, Transferido, Realizado o Levantado):", value=date.today(), key="grp_fecha")
                    aplicar_grupo = st.button(":material/save: Aplicar Status a las seleccionadas", key="grp_aplicar")

                    st.markdown("**Cambiar chofer de las seleccionadas**")
                    h1, h2 = st.columns(2)
                    with h1:
                        chofer_grupo = st.selectbox("Nuevo chofer:", ["(Sin chofer)"] + lista_choferes(df_sol), key="grp_chofer")
                    with h2:
                        st.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
                        aplicar_chofer = st.button(":material/save: Aplicar chofer a las seleccionadas", key="grp_aplicar_chofer")
                    if aplicar_chofer:
                        if not seleccion_grupo:
                            st.error("Selecciona al menos una solicitud.")
                        else:
                            df_sol.loc[seleccion_grupo, 'Ruta'] = "" if chofer_grupo == "(Sin chofer)" else chofer_grupo
                            if guardar_solicitudes_seguro(df_sol):
                                st.success(f"Chofer '{chofer_grupo}' asignado a {len(seleccion_grupo)} solicitud(es).")
                                if 'df_pend_busq_resultado' in st.session_state:
                                    del st.session_state['df_pend_busq_resultado']
                                time.sleep(2.5)
                                st.rerun()
                            else:
                                st.error("Error: No se pudo guardar el cambio de chofer.")

                    st.markdown("**Eliminar las seleccionadas**")
                    grp_confirma = st.checkbox("Confirmo que deseo eliminar definitivamente las solicitudes seleccionadas", key="grp_confirma")
                    eliminar_grupo = st.button(":material/delete: Eliminar las seleccionadas", disabled=not grp_confirma, key="grp_eliminar")

                    if aplicar_grupo:
                        if not seleccion_grupo:
                            st.error("Selecciona al menos una solicitud.")
                        else:
                            status_cierre = ["entregado", "realizado", "transferido", "levantado"]
                            status_baja = ["entregado", "realizado", "transferido"]
                            fecha_txt = fecha_grupo.strftime("%Y-%m-%d") if status_grupo.lower() in status_cierre else ""
                            omitidas, aplicadas, previos = [], [], {}
                            for idx_g in seleccion_grupo:
                                fila_g = df_sol.loc[idx_g]
                                mov_g = str(fila_g.get('Movimiento', 'Entrega')).strip()
                                if status_grupo not in obtener_status_validos(mov_g):
                                    omitidas.append(f"CUC {fila_g['CUC']} ({mov_g})")
                                    continue
                                previos[idx_g] = str(fila_g.get('Status', '')).strip().lower()
                                df_sol.loc[idx_g, 'Status'] = status_grupo
                                df_sol.loc[idx_g, 'Fecha_Entregado'] = fecha_txt
                                aplicadas.append(idx_g)
                            if not aplicadas:
                                st.error(f"Ninguna de las solicitudes seleccionadas admite el status '{status_grupo}' según su movimiento.")
                            elif guardar_solicitudes_seguro(df_sol):
                                series_eliminadas, series_no_encontradas, mov_hist = [], [], []
                                if status_grupo.lower() in status_baja:
                                    for idx_g in aplicadas:
                                        fila_g = df_sol.loc[idx_g]
                                        ser = str(fila_g.get('Serie', '')).strip()
                                        if not ser:
                                            continue
                                        if serie_en_inventario(df_inv, ser):
                                            df_inv = quitar_serie(df_inv, ser)
                                            series_eliminadas.append(ser)
                                            mov_hist.append((ser, fila_g['Modelo'], f"SOLICITUD {status_grupo.upper()}", f"Cliente: {fila_g['Cliente']} | CUC: {fila_g['CUC']} | Eliminado por actualización en grupo"))
                                        else:
                                            series_no_encontradas.append(ser)
                                            if previos.get(idx_g) not in status_baja:
                                                mov_hist.append((ser, fila_g['Modelo'], f"SOLICITUD {status_grupo.upper()} (SIN INVENTARIO)",
                                                                 f"Movimiento: {fila_g['Movimiento']} | Cliente: {fila_g['Cliente']} | CUC: {fila_g['CUC']} | La serie no estaba en el Inventario General; no se modificó el inventario"))
                                    if series_eliminadas:
                                        guardar_datos(df_inv)
                                    registrar_historial_lote(mov_hist)
                                st.success(f"Status '{status_grupo}' aplicado a {len(aplicadas)} solicitud(es).")
                                if series_eliminadas:
                                    st.success(f"Series eliminadas del Inventario General: {', '.join(series_eliminadas)}")
                                if series_no_encontradas:
                                    st.warning(f"Series que no están en el Inventario General (no se modificó el inventario): {', '.join(series_no_encontradas)}")
                                if omitidas:
                                    st.warning(f"No se cambiaron (el status no es válido para su movimiento): {', '.join(omitidas)}")
                                if 'df_pend_busq_resultado' in st.session_state:
                                    del st.session_state['df_pend_busq_resultado']
                                time.sleep(6 if (series_no_encontradas or omitidas) else 2.5)
                                st.rerun()
                            else:
                                st.error("Error: No se pudieron guardar los cambios.")

                    if eliminar_grupo:
                        if not seleccion_grupo:
                            st.error("Selecciona al menos una solicitud.")
                        else:
                            n_borrar = len(seleccion_grupo)
                            df_sol = df_sol.drop(seleccion_grupo).reset_index(drop=True)
                            if guardar_solicitudes_seguro(df_sol):
                                st.success(f"Se eliminaron definitivamente {n_borrar} solicitud(es).")
                                if 'df_pend_busq_resultado' in st.session_state:
                                    del st.session_state['df_pend_busq_resultado']
                                time.sleep(2.5)
                                st.rerun()
                            else:
                                st.error("Error: No se pudieron eliminar las solicitudes.")

                idx_seleccionado = st.selectbox(
                    "Seleccione la solicitud que desea actualizar, cambiar a pendiente/cancelar o eliminar individualmente:", 
                    opciones_indices, 
                    format_func=format_opcion,
                    key="sel_solicitud_edit"
                )
                
                if idx_seleccionado < len(df_sol):
                    row_sel = df_sol.loc[idx_seleccionado]
                    
                    st.markdown("---")
                    st.markdown(f"**Editando Solicitud de:** `{row_sel['Cliente']}` | **CUC:** `{row_sel['CUC']}` | **Estatus Actual:** `{row_sel['Status']}`")
                    
                    key_sesion_mov = f"edit_mov_{idx_seleccionado}"
                    key_sesion_stat = f"edit_stat_{idx_seleccionado}"
                    
                    movimiento_original = str(row_sel.get('Movimiento', 'Entrega')).strip()
                    if movimiento_original not in OPCIONES_MOVIMIENTO_SOL:
                        movimiento_original = "Entrega"
                        
                    if key_sesion_mov not in st.session_state:
                        st.session_state[key_sesion_mov] = movimiento_original
                        
                    def callback_cambio_mov():
                        m_actual = st.session_state.get(key_sesion_mov, "Entrega")
                        val_s = obtener_status_validos(m_actual)
                        if st.session_state.get(key_sesion_stat) not in val_s:
                            st.session_state[key_sesion_stat] = val_s[0]

                    col_sel_m1, _ = st.columns([2, 2])
                    with col_sel_m1:
                        movimiento_edit = st.selectbox(
                            "Movimiento:", 
                            OPCIONES_MOVIMIENTO_SOL, 
                            index=OPCIONES_MOVIMIENTO_SOL.index(st.session_state[key_sesion_mov]) if st.session_state[key_sesion_mov] in OPCIONES_MOVIMIENTO_SOL else 0,
                            key=key_sesion_mov,
                            on_change=callback_cambio_mov
                        )
                    
                    st.markdown("---")
                    
                    with st.form("form_actualizar_o_entregar"):
                        col_ed1, col_ed2, col_ed3 = st.columns(3)
                        
                        dt_ent_val = str(row_sel.get('Fecha_Entregado', '')).strip()
                        has_entregado_orig = bool(dt_ent_val and dt_ent_val.lower() != 'nan' and dt_ent_val != '')
                        try:
                            dt_ent = datetime.strptime(dt_ent_val, "%Y-%m-%d").date() if has_entregado_orig else date.today()
                        except ValueError:
                            dt_ent = date.today()

                        with col_ed1:
                            titulo_paso(1, "Estatus y fechas", "#4D7C0F")
                            status_permitidos_edit = obtener_status_validos(movimiento_edit)
                            status_actual_val = row_sel['Status']
                            
                            if key_sesion_stat not in st.session_state:
                                if status_actual_val in status_permitidos_edit:
                                    st.session_state[key_sesion_stat] = status_actual_val
                                else:
                                    st.session_state[key_sesion_stat] = status_permitidos_edit[0]
                            elif st.session_state[key_sesion_stat] not in status_permitidos_edit:
                                st.session_state[key_sesion_stat] = status_permitidos_edit[0]
                                
                            idx_status_default = status_permitidos_edit.index(st.session_state[key_sesion_stat]) if st.session_state[key_sesion_stat] in status_permitidos_edit else 0

                            status_edit = st.selectbox("Status:", status_permitidos_edit, index=idx_status_default, key=key_sesion_stat)
                            
                            incluir_fecha_entregado_edit = st.checkbox("¿Asignar Fecha Entrega ahora?", value=has_entregado_orig, key=f"chk_ent_{idx_seleccionado}")
                            f_entregado_edit = st.date_input("Fecha Entrega", value=dt_ent, key=f"f_ent_{idx_seleccionado}")
                            
                            idx_proy = OPCIONES_PROYECTOS.index(row_sel['Proyecto']) if row_sel['Proyecto'] in OPCIONES_PROYECTOS else 0
                            proyecto_edit = st.selectbox("Proyecto:", OPCIONES_PROYECTOS, index=idx_proy, key=f"proy_{idx_seleccionado}")
                            
                            cuc_edit = st.text_input("CUC:", value=str(row_sel.get('CUC', '')), key=f"cuc_{idx_seleccionado}").strip()

                        with col_ed2:
                            titulo_paso(2, "Cliente y equipo", "#B45309")
                            cliente_edit = st.text_input("Nombre de Cliente:", value=str(row_sel.get('Cliente', '')), key=f"cli_{idx_seleccionado}").strip()
                            jefe_edit = selector_jefe("Jefe de Venta:", f"jefe_{idx_seleccionado}", str(row_sel.get('Jefe_de_Venta', '')))
                            supervisor_edit = selector_jefe("Supervisor:", f"sup_{idx_seleccionado}", str(row_sel.get('Supervisor', '')), campo="Supervisor")
                            
                            idx_eq = TIPOS_EQUIPO.index(row_sel['Equipo']) if row_sel['Equipo'] in TIPOS_EQUIPO else 0
                            equipo_edit = st.selectbox("Equipo:", TIPOS_EQUIPO, index=idx_eq, key=f"eq_{idx_seleccionado}")
                            
                            modelo_edit = st.text_input("Modelo:", value=str(row_sel.get('Modelo', '')), key=f"mod_{idx_seleccionado}").strip()
                            _as_actual = str(row_sel.get('Año_Solicitado', '')).strip()
                            anio_sol_edit = st.selectbox("Año solicitado:", OPCIONES_ANIO_SOLICITADO,
                                                         index=OPCIONES_ANIO_SOLICITADO.index(_as_actual) if _as_actual in OPCIONES_ANIO_SOLICITADO else 0,
                                                         key=f"aso_{idx_seleccionado}")

                        with col_ed3:
                            titulo_paso(3, "Serie y asignación", "#6B7280")
                            serie_edit = st.text_input("Número de Serie:", value=str(row_sel.get('Serie', '')), key=f"ser_{idx_seleccionado}").strip()
                            
                            idx_canal = OPCIONES_CANALES_SOL.index(row_sel['Canal']) if row_sel['Canal'] in OPCIONES_CANALES_SOL else 0
                            canal_edit = st.selectbox("Canal:", OPCIONES_CANALES_SOL, index=idx_canal, key=f"can_{idx_seleccionado}")
                            
                            ruta_edit = selector_ruta("Ruta:", f"rut_{idx_seleccionado}", str(row_sel.get('Ruta', '')))
                            motivo_edit = st.text_input("Motivo:", value=str(row_sel.get('Motivo', '')), key=f"mot_{idx_seleccionado}").strip()

                        observaciones_edit = st.text_area("Observaciones:", value=str(row_sel.get('Observaciones', '')), key=f"obs_{idx_seleccionado}").strip()
                        
                        st.markdown("<br>", unsafe_allow_html=True)
                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            btn_actualizar = st.form_submit_button(":material/save: Guardar Cambios en la Solicitud")
                        with col_btn2:
                            btn_eliminar_individual = st.form_submit_button(":material/delete: Eliminar esta Solicitud")
                        
                        if btn_actualizar:
                            status_validos_verificacion = obtener_status_validos(movimiento_edit)
                            
                            if status_edit not in status_validos_verificacion:
                                st.error(f"ADVERTENCIA: Los datos son incorrectos. Para el movimiento '{movimiento_edit}' NO está permitido el estatus '{status_edit}'. Opciones válidas: {', '.join(status_validos_verificacion)}. Corríjalo para continuar.")
                            elif canal_edit == "Otro" and not observaciones_edit:
                                st.error("El campo Observaciones es obligatorio cuando el Canal es 'Otro'.")
                            elif not cuc_edit or not modelo_edit or not cliente_edit:
                                st.error("Por favor, ingresa al menos el CUC, el Modelo y el Cliente.")
                            elif status_edit.lower() in ["entregado", "realizado", "transferido", "levantado"] and not incluir_fecha_entregado_edit:
                                st.error(f"No se guardaron los cambios: Seleccionó el estatus '{status_edit}' pero no activó ni asignó la Fecha Entrega.")
                            elif (_r_jefe_e := resolver_jefe(jefe_edit, f"edit_{idx_seleccionado}"))[1] is not None:
                                st.warning(_r_jefe_e[1])
                            elif (_r_sup_e := resolver_jefe(supervisor_edit, f"edit_sup_{idx_seleccionado}", campo="Supervisor"))[1] is not None:
                                st.warning(_r_sup_e[1])
                            else:
                                f_rec_str = str(row_sel.get('Fecha_Recibido', ''))
                                f_ent_str = f_entregado_edit.strftime("%Y-%m-%d") if incluir_fecha_entregado_edit else ""
                                
                                df_sol.loc[idx_seleccionado, 'Fecha_Recibido'] = f_rec_str
                                df_sol.loc[idx_seleccionado, 'Fecha_Entregado'] = f_ent_str
                                df_sol.loc[idx_seleccionado, 'Status'] = status_edit
                                df_sol.loc[idx_seleccionado, 'Proyecto'] = proyecto_edit
                                df_sol.loc[idx_seleccionado, 'CUC'] = cuc_edit
                                df_sol.loc[idx_seleccionado, 'Cliente'] = cliente_edit
                                df_sol.loc[idx_seleccionado, 'Jefe_de_Venta'] = _r_jefe_e[0]
                                df_sol.loc[idx_seleccionado, 'Supervisor'] = _r_sup_e[0]
                                df_sol.loc[idx_seleccionado, 'Movimiento'] = movimiento_edit
                                df_sol.loc[idx_seleccionado, 'Equipo'] = equipo_edit
                                df_sol.loc[idx_seleccionado, 'Modelo'] = modelo_edit
                                df_sol.loc[idx_seleccionado, 'Serie'] = serie_edit
                                df_sol.loc[idx_seleccionado, 'Año_Solicitado'] = "" if anio_sol_edit == "Sin especificar" else anio_sol_edit
                                df_sol.loc[idx_seleccionado, 'Canal'] = canal_edit
                                df_sol.loc[idx_seleccionado, 'Ruta'] = ruta_edit
                                df_sol.loc[idx_seleccionado, 'Motivo'] = motivo_edit
                                df_sol.loc[idx_seleccionado, 'Observaciones'] = observaciones_edit
                                
                                if guardar_solicitudes_seguro(df_sol):
                                    status_ok_eliminar = ["entregado", "realizado", "transferido"]
                                    aviso_sin_inventario = False
                                    if status_edit.strip().lower() in status_ok_eliminar and serie_edit:
                                        if not df_inv.empty and serie_en_inventario(df_inv, serie_edit):
                                            df_inv = quitar_serie(df_inv, serie_edit)
                                            guardar_datos(df_inv)
                                            registrar_historial(serie_edit, modelo_edit, f"SOLICITUD {status_edit.upper()}", f"Cliente: {cliente_edit} | CUC: {cuc_edit} | Eliminado por actualización a estatus OK")
                                    
                                        else:
                                            aviso_sin_inventario = True
                                            st.warning(f"La serie {serie_edit} no está en el Inventario General; la solicitud se guardó sin afectar el inventario.")
                                            estatus_previo = str(row_sel.get('Status', '')).strip().lower()
                                            serie_previa = str(row_sel.get('Serie', '')).strip()
                                            if estatus_previo not in status_ok_eliminar or serie_previa != serie_edit:
                                                registrar_historial(serie_edit, modelo_edit, f"SOLICITUD {status_edit.upper()} (SIN INVENTARIO)",
                                                                    f"Movimiento: {movimiento_edit} | Cliente: {cliente_edit} | CUC: {cuc_edit} | La serie no estaba en el Inventario General; no se modificó el inventario")

                                    st.success("¡Cambios guardados con éxito! La solicitud ha sido actualizada y sincronizada correctamente en el sistema.")
                                    if 'df_pend_busq_resultado' in st.session_state:
                                        del st.session_state['df_pend_busq_resultado']
                                    time.sleep(6 if aviso_sin_inventario else 2.5)
                                    st.rerun()
                                else:
                                    st.error("Error: No se pudieron guardar los cambios en la solicitud.")

                        if btn_eliminar_individual:
                            cliente_borrado = row_sel['Cliente']
                            cuc_borrado = row_sel['CUC']
                            df_sol = df_sol.drop(idx_seleccionado).reset_index(drop=True)
                            if guardar_solicitudes_seguro(df_sol):
                                st.success(f"¡Solicitud eliminada con éxito! El registro del cliente '{cliente_borrado}' (CUC: {cuc_borrado}) fue dado de baja definitivamente del sistema.")
                                if 'df_pend_busq_resultado' in st.session_state:
                                    del st.session_state['df_pend_busq_resultado']
                                time.sleep(2.5)
                                st.rerun()
                            else:
                                st.error("Error: No se pudo eliminar la solicitud.")

    elif modo_solicitud == "Historial de Solicitudes OK":
        st.markdown("#### Historial de Solicitudes (Entregadas, Transferidas, Realizadas o Levantadas)")
        
        filtro_cuc_ok = st.text_input("Filtrar por CUC:").strip()
        ok_status, ok_desde, ok_hasta = filtro_solicitudes_status_fecha("sol_ok", ["Entregado", "Transferido", "Realizado", "Levantado"])
        st.markdown("---")

        if not df_sol.empty:
            status_filtrar = ['Entregado', 'Transferido', 'Realizado', 'Levantado']
            generadas_df = df_sol[df_sol['Status'].isin(status_filtrar)].copy()
            if not generadas_df.empty:
                def limpiar_fecha_para_mostrar(val):
                    val_s = str(val).strip()
                    if not val_s or val_s.lower() == 'nan' or val_s.lower() == 'nat':
                        return ""
                    if re.match(r'^\d{4}-\d{2}-\d{2}$', val_s[:10]):
                        return val_s[:10]
                    dt_parsed = pd.to_datetime(val_s, errors='coerce', dayfirst=True)
                    if not pd.isna(dt_parsed):
                        return dt_parsed.strftime('%Y-%m-%d')
                    return val_s[:10]

                if 'Fecha_Entregado' in generadas_df.columns:
                    generadas_df['Fecha_Entregado'] = generadas_df['Fecha_Entregado'].apply(limpiar_fecha_para_mostrar)

                if filtro_cuc_ok:
                    generadas_df = generadas_df[generadas_df['CUC'].str.contains(filtro_cuc_ok, case=False, na=False)]

                generadas_df = aplicar_filtros_solicitudes(generadas_df, ok_status, ok_desde, ok_hasta)
                df_mostrar_gen = generadas_df[['Fecha_Entregado', 'CUC', 'Cliente', 'Modelo', 'Serie', 'Canal', 'Jefe_de_Venta', 'Supervisor', 'Ruta', 'Status']].copy()
                df_mostrar_gen = df_mostrar_gen.rename(columns={
                    'Fecha_Entregado': 'Fecha Entrega',
                    'Jefe_de_Venta': 'Jefe de Venta'
                })
                
                if not df_mostrar_gen.empty:
                    mostrar_tabla(df_mostrar_gen, use_container_width=True, hide_index=True)
                else:
                    st.warning("No se encontraron solicitudes que coincidan con los filtros seleccionados.")
            else:
                estado_vacio("No hay solicitudes con estatus Entregado, Transferido, Realizado o Levantado registradas todavía.")
        else:
            estado_vacio("El archivo de solicitudes está vacío.")

    elif modo_solicitud == "Unificar Nombres":
        st.markdown("Junta en un solo nombre las variantes de una misma persona (por ejemplo «Juan Pérez» y «Juan Pérez López»). "
                    "El cambio se aplica a todas las solicitudes y levantamientos.")
        campo_u = st.radio("Campo a unificar:", ["Jefe de Venta", "Supervisor", "Ruta (chofer)"], horizontal=True, key="uni_campo")
        col_u = {"Jefe de Venta": "Jefe_de_Venta", "Supervisor": "Supervisor", "Ruta (chofer)": "Ruta"}[campo_u]
        df_lev_u = cargar_levantamientos()
        conteo = pd.concat([df_sol[col_u]] + ([df_lev_u[col_u]] if col_u in df_lev_u.columns else [])).fillna("").astype(str).str.strip()
        conteo = conteo[(conteo != "") & (conteo.str.lower() != "nan")].value_counts()
        if conteo.empty:
            estado_vacio(f"Todavía no hay datos de «{campo_u}» registrados.")
        else:
            nombres_j = sorted(conteo.index, key=_norm_nombre)
            grupos, usados = [], set()
            for n_ in nombres_j:
                if n_ in usados:
                    continue
                par = [x for x in jefes_parecidos(n_, nombres_j) if x not in usados]
                if par:
                    grupos.append([n_] + par)
                    usados.update([n_] + par)
            titulo_paso(1, "Posibles duplicados detectados", "#B45309")
            if grupos:
                for g_ in grupos:
                    st.markdown("- " + "  ·  ".join(f"**{x}** ({conteo[x]})" for x in g_))
            else:
                st.success("No se detectaron nombres parecidos.")
            titulo_paso(2, "Unificar", "#111827")
            variantes = st.multiselect("Nombres que son la misma persona:", nombres_j,
                                       format_func=lambda x: f"{x} ({conteo[x]})", key=f"uni_variantes_{col_u}")
            _opc_dest = list(dict.fromkeys(list(variantes) + (sorted(CHOFERES_AUTORIZADOS) if col_u == "Ruta" else [])))
            destino = st.selectbox("Nombre correcto:", _opc_dest, index=None, accept_new_options=True,
                                   placeholder="Elige uno de los seleccionados o escribe el nombre correcto", key=f"uni_destino_{col_u}")
            if st.button(":material/merge: Unificar nombres", key="btn_unificar_nombres"):
                destino_l = _limpiar_nombre(destino or "")
                if len(variantes) < 1 or not destino_l:
                    st.error("Selecciona al menos un nombre y el nombre correcto.")
                else:
                    df_sol_u = df_sol.copy()
                    for df_x in (df_sol_u, df_lev_u):
                        if col_u in df_x.columns:
                            df_x[col_u] = df_x[col_u].where(~df_x[col_u].isin(variantes), destino_l)
                    ok_s = guardar_solicitudes_seguro(df_sol_u)
                    guardar_levantamientos(df_lev_u)
                    if ok_s is not False:
                        st.success(f"Listo: {len(variantes)} nombre(s) quedaron como «{destino_l}».")
                        time.sleep(1.2)
                        st.rerun()

    elif modo_solicitud == "Importar Archivo Excel de Solicitudes":
        st.markdown("#### Subir y Sincronizar Archivo Excel (.xlsx) de Solicitudes")
        st.markdown("Selecciona o arrastra tu archivo Excel actualizado con las solicitudes.")
        
        archivo_subido = st.file_uploader("Sube tu archivo Excel de solicitudes", type=["xlsx", "xls"])
        
        if archivo_subido is not None:
            try:
                df_importado = leer_excel_texto(archivo_subido)
                df_importado = df_importado.fillna("")
                df_importado = limpiar_y_mapear_columnas(df_importado, COLUMNAS_SOLICITUDES)
                
                if st.button(":material/send: Confirmar e Importar Datos"):
                    if guardar_solicitudes_seguro(df_importado):
                        st.success(f"¡Se han importado exitosamente {len(df_importado)} registros desde tu archivo Excel!")
                        mostrar_tabla(df_importado.head(10), use_container_width=True)
            except Exception as e:
                st.error(f"Error al leer el archivo Excel: {e}")

# 6. LEVANTAMIENTOS (SOLO ADMINISTRADORES)
elif menu == "Levantamientos" and st.session_state['autenticado']:
    render_banner("levantamientos", "Levantamientos", "Gestión de equipos recolectados.")
    guardia_cambios_externos("levantamientos", cargar_levantamientos(), COLUMNAS_LEVANTAMIENTOS)
    
    modo_levantamiento = st.radio(
        "Selecciona una acción:", 
        [
            "Registrar Levantamiento", 
            "Equipos Levantados"
        ], 
        horizontal=True
    )
    st.markdown("---")
    
    if modo_levantamiento == "Registrar Levantamiento":
        st.markdown("Registra los equipos levantados. Se agregarán automáticamente al Inventario General.")
        
        # Tras guardar, se limpian el CUC y el cliente y se muestran los mensajes del guardado anterior
        if st.session_state.pop("lev_limpiar", False):
            st.session_state["lev_cuc"] = ""
            st.session_state["lev_cliente"] = ""
            st.session_state["lev_cliente_auto"] = ""
        for _tipo_msg, _texto_msg in st.session_state.pop("lev_msgs", []):
            getattr(st, _tipo_msg)(_texto_msg)

        titulo_paso(1, "Cliente", "#D95F00")
        cl1, cl2 = st.columns(2)
        with cl1:
            cuc_lev = st.text_input("CUC:", key="lev_cuc", on_change=autocompletar_cliente, args=("lev_cuc", "lev_cliente", "lev_cliente_auto")).strip()
        with cl2:
            cliente = st.text_input("Cliente / Negocio:", key="lev_cliente").strip()
            pista_cliente("lev_cuc", "lev_cliente", "lev_cliente_auto")

        with st.form("form_levantamiento", clear_on_submit=True):
            col_l1, col_l2 = st.columns(2)
            with col_l1:
                titulo_paso(2, "Equipo levantado", "#B45309")
                fecha_lev = st.date_input("Fecha de Levantamiento", value=date.today())
                modelo = st.text_input("Modelo del Equipo:").strip()
                serie = st.text_input("Número de Serie:").strip()
                tipo = st.selectbox("Tipo de Equipo:", TIPOS_EQUIPO)
                imagen = st.selectbox("Imagen:", OPCIONES_IMAGEN)
            with col_l2:
                titulo_paso(3, "Estado y origen", "#4D7C0F")
                canal = st.selectbox("Canal:", [c for c in OPCIONES_CANALES_SOL if c != "Otro"])
                status_lev = st.selectbox("Estatus del Equipo:", ESTATUS)
                motivo = st.text_input("Motivo del Levantamiento:").strip()
                ubicacion = st.selectbox("Ubicación (ej. En patios):", UBICACIONES, index=3)
                ruta = selector_ruta("Ruta:", "ruta_levantamiento")
                jefe_venta = selector_jefe("Jefe de Venta:", "jefe_levantamiento")
                solicitado = st.selectbox("Solicitado vía:", ["Whatsapp", "Correo", "Solicitud"])
                
            submit_lev = st.form_submit_button("Guardar Levantamiento e Ingresar al Sistema")
            
            if submit_lev:
                if not serie or not modelo or not cliente or not cuc_lev:
                    st.error("Por favor, completa el CUC, la Serie, el Modelo y el Cliente.")
                else:
                    fecha_str = fecha_lev.strftime("%Y-%m-%d")
                    
                    df_lev = cargar_levantamientos()
                    nuevo_lev = pd.DataFrame([{
                        "Fecha": fecha_str, "CUC": cuc_lev, "Cliente": cliente, "Modelo": modelo,
                        "Serie": serie, "Tipo": tipo, "Imagen": imagen, "Canal": canal,
                        "Status": status_lev, "Motivo": motivo, "Ubicación": ubicacion,
                        "Ruta": ruta, "Jefe_de_Venta": resolver_jefe(jefe_venta, "levantamiento", bloquear=False)[0], "Solicitado": solicitado
                    }])
                    df_lev = pd.concat([df_lev, nuevo_lev], ignore_index=True)
                    guardar_levantamientos(df_lev)
                    
                    serie_limpia = str(serie).strip()
                    if not df_inv.empty and serie_en_inventario(df_inv, serie_limpia):
                        st.session_state["lev_msgs"] = [("warning", f"ALERTA: La serie '{serie_limpia}' ya se encuentra registrada en el Inventario General. Los datos no se duplicaron.")]
                        st.session_state["lev_limpiar"] = True
                        st.rerun()
                    else:
                        nueva_inv = pd.DataFrame([{
                            "Serie": serie_limpia, "Modelo": modelo, "Tipo": tipo, "Imagen": imagen,
                            "Canal": canal, "Ubicación": ubicacion, "Estatus": status_lev, "Ultimo_Movimiento": fecha_str
                        }])
                        df_inv = pd.concat([df_inv, nueva_inv], ignore_index=True)
                        guardar_datos(df_inv)
                        registrar_historial(serie_limpia, modelo, "LEVANTAMIENTO", f"Cliente: {cliente} | CUC: {cuc_lev} | Agregado automáticamente al Inventario General")
                        st.session_state["lev_msgs"] = [("success", f"¡Levantamiento registrado y serie {serie_limpia} agregada automáticamente al Inventario General!")]
                        st.session_state["lev_limpiar"] = True
                        st.rerun()

    elif modo_levantamiento == "Equipos Levantados":
        st.markdown("#### Historial de Equipos Levantados")
        
        filtro_cuc_lev = st.text_input("Filtrar por CUC:").strip()
        st.markdown("---")

        df_lev_historial = cargar_levantamientos()
        if not df_lev_historial.empty:
            if filtro_cuc_lev:
                df_lev_historial = df_lev_historial[df_lev_historial['CUC'].str.contains(filtro_cuc_lev, case=False, na=False)]
            
            total_lev = len(df_lev_historial)
            st.success(f"Se encontraron {total_lev} registros de equipos levantados.")
            
            df_mostrar_lev = df_lev_historial[['Fecha', 'CUC', 'Cliente', 'Modelo', 'Serie', 'Canal', 'Status', 'Ubicación', 'Ruta', 'Jefe_de_Venta']].copy()
            df_mostrar_lev = df_mostrar_lev.rename(columns={'Jefe_de_Venta': 'Jefe de Venta'})
            
            if not df_mostrar_lev.empty:
                mostrar_tabla(df_mostrar_lev, use_container_width=True, hide_index=True)
            else:
                st.warning("No se encontraron equipos levantados que coincidan con el CUC buscado.")
        else:
            estado_vacio("Aún no hay equipos levantados registrados en el sistema.")

# 7. REGISTRAR ENTRADA (SOLO ADMINISTRADORES)
elif menu == "Registrar Entrada" and st.session_state['autenticado']:
    render_banner("entrada", "Registrar Entrada", "Entrada de equipos al inventario.")
    
    modo_entrada = st.radio(
        "Selecciona el método de entrada:",
        [
            "Entrada Individual",
            "Carga Masiva (Excel)"
        ],
        horizontal=True
    )
    st.markdown("---")
    
    if modo_entrada == "Entrada Individual":
        multi_entrada = st.checkbox("Capturar varias series (mismo modelo y datos)", key="widget_multi_series_entrada")
        with st.form("form_entrada", clear_on_submit=True):
            titulo_paso(1, "Equipo", "#B45309")
            if multi_entrada:
                serie = st.text_area("Series (una por línea o separadas por coma):", height=140)
            else:
                serie = st.text_input("Número de Serie:").strip()
            col_r1, col_r2, col_r3 = st.columns(3)
            with col_r1:
                modelo = st.text_input("Modelo del Equipo:").strip()
            with col_r2:
                tipo = st.selectbox("Tipo de Equipo:", TIPOS_EQUIPO)
            with col_r3:
                imagen = st.selectbox("Imagen:", OPCIONES_IMAGEN)
            titulo_paso(2, "Ubicación y estado inicial", "#4D7C0F")
            col_u1, col_u2, col_u3, col_u4 = st.columns(4)
            with col_u1:
                canal = st.selectbox("Canal:", [c for c in OPCIONES_CANALES_SOL if c != "Otro"])
            with col_u2:
                ubicacion = st.selectbox("Ubicación inicial", UBICACIONES)
            with col_u3:
                estatus = st.selectbox("Estatus inicial", ESTATUS)
            with col_u4:
                fecha_entrada = st.date_input("Fecha de entrada / Último movimiento", value=date.today())
            
            submit = st.form_submit_button("Registrar Entrada en Sistema")
            
            if submit:
                series_lista = parsear_series(serie) if multi_entrada else ([str(serie).strip()] if str(serie).strip() else [])
                if not series_lista or not modelo:
                    st.error("Por favor, completa la serie y el modelo." if not multi_entrada else "Por favor, escribe al menos una serie y el modelo.")
                else:
                    fecha_str = fecha_entrada.strftime("%Y-%m-%d")
                    existentes = set(df_inv['Serie'].astype(str).str.strip().str.upper()) if not df_inv.empty else set()
                    duplicadas = [x for x in series_lista if x.upper() in existentes]
                    nuevas = [x for x in series_lista if x.upper() not in existentes]

                    if nuevas:
                        filas_nuevas = [{
                            "Serie": x, "Modelo": modelo, "Tipo": tipo, "Imagen": imagen, "Canal": canal,
                            "Ubicación": ubicacion, "Estatus": estatus, "Ultimo_Movimiento": fecha_str
                        } for x in nuevas]
                        df_inv = pd.concat([df_inv, pd.DataFrame(filas_nuevas)], ignore_index=True)
                        guardar_datos(df_inv)
                        registrar_historial_lote([(x, modelo, "ENTRADA", f"Tipo: {tipo} | Canal: {canal} | Ubicación: {ubicacion} | Estatus: {estatus}") for x in nuevas])

                    if len(series_lista) == 1:
                        if duplicadas:
                            st.warning(f"ALERTA: La serie '{duplicadas[0]}' ya se encuentra registrada en el Inventario General. No se permiten series duplicadas.")
                        else:
                            st.success(f"¡Entrada registrada correctamente! La serie {nuevas[0]} se agregó al Inventario General.")
                    else:
                        if nuevas:
                            st.success(f"¡Entrada registrada correctamente! Se agregaron {len(nuevas)} series al Inventario General: {', '.join(nuevas)}")
                        if duplicadas:
                            st.warning(f"ALERTA: Estas series ya estaban registradas en el Inventario General y se omitieron (no se permiten duplicadas): {', '.join(duplicadas)}")

    elif modo_entrada == "Carga Masiva (Excel)":
        st.markdown("Sube un archivo Excel (.xlsx o .xls) con múltiples equipos para darles entrada de forma masiva.")
        archivo_entrada_masiva = st.file_uploader("Selecciona tu archivo Excel de entradas", type=["xlsx", "xls"], key="uploader_entrada_masiva")
        
        if archivo_entrada_masiva is not None:
            try:
                df_subido_masivo = leer_excel_texto(archivo_entrada_masiva).fillna("")
                df_subido_masivo = limpiar_y_mapear_columnas(df_subido_masivo, ESQUEMA_COLUMNAS)
                
                st.markdown("##### Vista previa de los datos a cargar:")
                mostrar_tabla(df_subido_masivo.head(5), use_container_width=True)
                
                if st.button(":material/send: Confirmar e Importar Entradas Masivas"):
                    count_nuevos = 0
                    alertas_duplicadas = 0
                    series_existentes = set(df_inv['Serie'].astype(str).str.strip().str.upper()) if not df_inv.empty else set()
                    filas_nuevas = []
                    movimientos_hist = []
                    for _, row in df_subido_masivo.iterrows():
                        s_val = str(row.get('Serie', '')).strip()
                        m_val = str(row.get('Modelo', '')).strip()
                        if s_val and m_val:
                            if s_val.upper() in series_existentes:
                                alertas_duplicadas += 1
                                continue

                            t_val = str(row.get('Tipo', '')).strip() or 'Enfriador'
                            i_val = str(row.get('Imagen', 'Sin Imagen'))
                            c_val = str(row.get('Canal', 'Tradicional'))
                            u_val = str(row.get('Ubicación', 'En almacén de Comodatos'))
                            e_val = str(row.get('Estatus', 'Nuevo'))
                            f_val = str(row.get('Ultimo_Movimiento', datetime.now().strftime("%Y-%m-%d")))

                            filas_nuevas.append({
                                "Serie": s_val, "Modelo": m_val, "Tipo": t_val, "Imagen": i_val,
                                "Canal": c_val, "Ubicación": u_val, "Estatus": e_val, "Ultimo_Movimiento": f_val
                            })
                            series_existentes.add(s_val.upper())
                            count_nuevos += 1
                            movimientos_hist.append((s_val, m_val, "ENTRADA MASIVA", f"Carga masiva. Ubicación: {u_val} | Estatus: {e_val}"))

                    if filas_nuevas:
                        df_inv = pd.concat([df_inv, pd.DataFrame(filas_nuevas)], ignore_index=True)
                        registrar_historial_lote(movimientos_hist)
                    guardar_datos(df_inv)
                    st.toast("Operación completada")
                    st.success(f"¡Se procesaron e importaron exitosamente {count_nuevos} equipos al inventario general!")
                    if alertas_duplicadas > 0:
                        st.warning(f"Se omitieron {alertas_duplicadas} registros por tener series que ya existían en el Inventario General (evitando duplicados).")
            except Exception as e:
                st.error(f"Ocurrió un error al procesar el archivo Excel: {e}")

# 8. REGISTRAR SALIDA (SOLO ADMINISTRADORES)
elif menu == "Registrar Salida" and st.session_state['autenticado']:
    render_banner("salida", "Registrar Salida", "Salida de equipos del inventario.")
    
    serie_buscar = st.text_input("Escriba la serie del equipo para dar salida:").strip()
    
    if serie_buscar:
        equipo = df_inv[mascara_serie(df_inv, serie_buscar)]
        if equipo.empty:
            st.warning("No se encontró ningún equipo con esa serie en el inventario.")
        else:
            serie_buscar = str(equipo.iloc[0]['Serie'])
            modelo_actual_eq = str(equipo.iloc[0]['Modelo'])
            tipo_actual_eq = str(equipo.iloc[0]['Tipo']) if 'Tipo' in equipo.columns else 'Enfriador'
            imagen_actual_eq = str(equipo.iloc[0]['Imagen']) if 'Imagen' in equipo.columns else 'Sin Imagen'
            canal_actual_eq = str(equipo.iloc[0]['Canal'])
            ubicacion_actual_eq = str(equipo.iloc[0]['Ubicación'])
            estatus_actual_eq = str(equipo.iloc[0]['Estatus'])
            
            st.info(f"Equipo encontrado -> Tipo: **{tipo_actual_eq}** | Modelo: **{modelo_actual_eq}** | Imagen: **{imagen_actual_eq}** | Canal: **{canal_actual_eq}** | Ubicación: **{ubicacion_actual_eq}** | Estatus: **{estatus_actual_eq}**")
            
            with st.form("form_salida"):
                fecha_salida = st.date_input("Fecha de salida", value=date.today())
                ruta_salida = st.text_input("Ruta:")
                motivo_salida = st.text_input("Motivo de la salida / Destino:")
                
                btn_confirmar_salida = st.form_submit_button("Confirmar salida")
                
                if btn_confirmar_salida:
                    idx = df_inv[mascara_serie(df_inv, serie_buscar)].index[0]
                    fecha_str = fecha_salida.strftime("%Y-%m-%d")
                    
                    registrar_historial(
                        serie_buscar, 
                        modelo_actual_eq, 
                        "SALIDA", 
                        f"Tipo: {tipo_actual_eq} | Imagen: {imagen_actual_eq} | Canal: {canal_actual_eq} | Ubicación anterior: {ubicacion_actual_eq} | Estatus anterior: {estatus_actual_eq} | Fecha Salida: {fecha_str} | Ruta: {ruta_salida} | Motivo: {motivo_salida}"
                    )
                    
                    df_inv = df_inv.drop(idx).reset_index(drop=True)
                    guardar_datos(df_inv)
                    st.success(f"¡Salida confirmada! El equipo con serie {serie_buscar} ha sido eliminado del inventario general.")

# 9. EDITAR / ELIMINAR EQUIPO (SOLO ADMINISTRADORES)
elif menu == "Editar / Eliminar" and st.session_state['autenticado']:
    render_banner("editar", "Editar / Eliminar", "Corrección y depuración de equipos.")
    
    serie_edit = st.text_input("Ingrese la serie del equipo a editar o eliminar:").strip()
    
    if serie_edit:
        equipo = df_inv[mascara_serie(df_inv, serie_edit)]
        if equipo.empty:
            st.warning("No se encontró el equipo en la base de datos.")
        else:
            serie_edit = str(equipo.iloc[0]['Serie'])
            idx = df_inv[mascara_serie(df_inv, serie_edit)].index[0]
            
            with st.form("form_editar"):
                mod_modelo = st.text_input("Modelo", value=str(df_inv.loc[idx, 'Modelo']))
                
                tipo_actual = str(df_inv.loc[idx, 'Tipo']) if 'Tipo' in df_inv.columns else 'Enfriador'
                idx_tipo = TIPOS_EQUIPO.index(tipo_actual) if tipo_actual in TIPOS_EQUIPO else 0
                mod_tipo = st.selectbox("Tipo de Equipo", TIPOS_EQUIPO, index=idx_tipo)
                
                imagen_actual = str(df_inv.loc[idx, 'Imagen']) if 'Imagen' in df_inv.columns else 'Sin Imagen'
                idx_imagen = OPCIONES_IMAGEN.index(imagen_actual) if imagen_actual in OPCIONES_IMAGEN else 0
                mod_imagen = st.selectbox("Imagen", OPCIONES_IMAGEN, index=idx_imagen)
                
                canales_inv_opc = [c for c in OPCIONES_CANALES_SOL if c != "Otro"]
                canal_actual = str(df_inv.loc[idx, 'Canal'])
                idx_canal = canales_inv_opc.index(canal_actual) if canal_actual in canales_inv_opc else 0
                mod_canal = st.selectbox("Canal", canales_inv_opc, index=idx_canal)
                
                mod_ubicacion = st.selectbox("Ubicación", UBICACIONES, index=UBICACIONES.index(df_inv.loc[idx, 'Ubicación']) if df_inv.loc[idx, 'Ubicación'] in UBICACIONES else 0)
                mod_estatus = st.selectbox("Estatus", ESTATUS, index=ESTATUS.index(df_inv.loc[idx, 'Estatus']) if df_inv.loc[idx, 'Estatus'] in ESTATUS else 0)
                
                fecha_actual_reg = str(df_inv.loc[idx, 'Ultimo_Movimiento'])[:10]
                try:
                    dt_default = datetime.strptime(fecha_actual_reg, "%Y-%m-%d").date()
                except ValueError:
                    dt_default = date.today()
                
                mod_fecha = st.date_input("Fecha de Último Movimiento", value=dt_default)
                
                col1, col2 = st.columns(2)
                with col1:
                    btn_guardar = st.form_submit_button(":material/save: Guardar Cambios")
                with col2:
                    btn_eliminar = st.form_submit_button(":material/delete: Eliminar Equipo")
                
                if btn_guardar:
                    df_inv.loc[idx, 'Modelo'] = mod_modelo
                    df_inv.loc[idx, 'Tipo'] = mod_tipo
                    df_inv.loc[idx, 'Imagen'] = mod_imagen
                    df_inv.loc[idx, 'Canal'] = mod_canal
                    df_inv.loc[idx, 'Ubicación'] = mod_ubicacion
                    df_inv.loc[idx, 'Estatus'] = mod_estatus
                    df_inv.loc[idx, 'Ultimo_Movimiento'] = mod_fecha.strftime("%Y-%m-%d")
                        
                    guardar_datos(df_inv)
                    registrar_historial(serie_edit, mod_modelo, "EDICIÓN", f"Datos modificados. Tipo: {mod_tipo} | Imagen: {mod_imagen} | Canal: {mod_canal} | Fecha Movimiento: {mod_fecha.strftime('%Y-%m-%d')}")
                    st.success("¡Datos actualizados con éxito!")
                
                if btn_eliminar:
                    modelo_eliminado = df_inv.loc[idx, 'Modelo']
                    df_inv = df_inv.drop(idx).reset_index(drop=True)
                    guardar_datos(df_inv)
                    registrar_historial(serie_edit, modelo_eliminado, "ELIMINACIÓN", "Equipo eliminado del inventario.")
                    st.success("¡Equipo eliminado permanentemente del sistema!")

# 10. HISTORIAL DE MOVIMIENTOS (SOLO ADMINISTRADORES)
elif menu == "Historial de Movimientos" and st.session_state['autenticado']:
    render_banner("historial", "Historial de Movimientos", "Bitácora de entradas, salidas y cambios de ubicación.")
    df_h = cargar_historial()
    if df_h.empty:
        estado_vacio("Aún no hay movimientos registrados en la bitácora.")
    else:
        columnas_ordenadas = ["Fecha_Hora", "Usuario", "Serie", "Modelo", "Tipo_Movimiento", "Ruta", "Motivo", "Detalles"]
        df_h = df_h[[col for col in columnas_ordenadas if col in df_h.columns]]
        mostrar_tabla(df_h.sort_values(by="Fecha_Hora", ascending=False), use_container_width=True, hide_index=True)

# 11. EXPORTAR A EXCEL (SOLO ADMINISTRADORES)
elif menu == "Configuración" and st.session_state['autenticado']:
    render_banner("ajustes", "Configuración", "Parámetros de la app y revisión de la calidad de los datos.")
    sub_conf = st.radio("Selecciona una opción:", ["Parámetros", "Calidad de datos"], horizontal=True, key="sub_configuracion")
    st.markdown("---")

    if sub_conf == "Parámetros":
        titulo_paso(1, "Valores que usa la app", "#111827")
        st.caption("Los cambios se aplican en cuanto los guardas, para todos los usuarios.")
        with st.form("form_parametros"):
            pc1, pc2 = st.columns(2)
            p_lim = pc1.number_input("Límite de horas extras por catorcena", min_value=1, max_value=100, value=int(LIMITE_HORAS_EXTRAS), step=1,
                                     help="Se usa en Rendimiento de Choferes: barra roja y diagnóstico «Revisar».")
            p_umb = pc2.number_input("Días sin movimiento para rezago crítico", min_value=31, max_value=365, value=int(UMBRAL_ALERTA_DIAS), step=1,
                                     help="Se usa en el Dashboard, Estadía y los reportes. El ámbar empieza al 75 % de este valor.")
            p_bre = pc1.number_input("Diferencia en puntos para «Revisar» o «Eficiente»", min_value=5, max_value=50, value=int(BRECHA_DIAGNOSTICO), step=1,
                                     help="Compara el % de horas extras del chofer contra su % de servicios.")
            p_ver = pc2.number_input("Enfriadores en verde hasta (años)", min_value=1, max_value=15, value=int(EDAD_VERDE), step=1)
            p_ama = pc1.number_input("Enfriadores en amarillo hasta (años)", min_value=2, max_value=30, value=int(EDAD_AMARILLO), step=1,
                                     help="Más de este valor se pinta en rojo.")
            guardar_param = st.form_submit_button(":material/save: Guardar parámetros")
        if guardar_param:
            if p_ama <= p_ver:
                st.error("El límite de amarillo debe ser mayor que el de verde.")
            else:
                for _clave, _valor in (("limite_horas_extras", p_lim), ("umbral_rezago_dias", p_umb), ("brecha_diagnostico", p_bre),
                                       ("edad_verde", p_ver), ("edad_amarillo", p_ama)):
                    guardar_config(_clave, int(_valor))
                st.success("Parámetros guardados.")
                time.sleep(1.0)
                st.rerun()
        if st.button(":material/restart_alt: Restablecer valores originales", key="btn_param_reset"):
            for _clave, _valor in PARAMETROS_ORIGINALES.items():
                guardar_config(_clave, _valor)
            st.success("Se restablecieron los valores originales.")
            time.sleep(1.0)
            st.rerun()
        st.caption(f"Tiempo de sesión: administrador y gerente {SESION_MINUTOS['admin']} min, chofer {SESION_MINUTOS['chofer']} min de inactividad "
                   "(se cambia en Secrets con sesion_minutos_admin y sesion_minutos_chofer).")

    else:
        df_cal_sol, df_cal_lev, df_cal_inv = cargar_solicitudes(), cargar_levantamientos(), df_inv
        _vacio = lambda v: v.fillna("").astype(str).str.strip().replace("nan", "").eq("")
        _pend = df_cal_sol[df_cal_sol['Status'].astype(str).str.strip().str.lower() == 'pendiente'] if not df_cal_sol.empty else df_cal_sol

        # 1) series con más de una solicitud pendiente
        dup_ser = pd.DataFrame()
        if not _pend.empty:
            _p = _pend[~_vacio(_pend['Serie'])].copy()
            _p['_k'] = _p['Serie'].astype(str).str.strip().str.casefold()
            dup_ser = (_p.groupby('_k').agg(Serie=('Serie', 'first'), Solicitudes=('Serie', 'size'),
                                            CUC=('CUC', lambda x: ", ".join(sorted({str(v) for v in x}))),
                                            Clientes=('Cliente', lambda x: " / ".join(sorted({str(v) for v in x}))))
                         .reset_index(drop=True))
            dup_ser = dup_ser[dup_ser['Solicitudes'] > 1].sort_values('Solicitudes', ascending=False)
        # 2) pendientes atrasadas
        atrasadas_df = pd.DataFrame()
        if not _pend.empty:
            _f = _fechas_a_datetime(_pend['Fecha_Entregado'])
            _dias_atraso = (pd.Timestamp(date.today()) - _f).dt.days
            atrasadas_df = _pend[_dias_atraso > 0].assign(Días_de_atraso=_dias_atraso[_dias_atraso > 0].astype(int)).sort_values('Días_de_atraso', ascending=False)
        # 3) pendientes con datos faltantes
        faltantes_sol = pd.DataFrame()
        if not _pend.empty:
            _falta = _vacio(_pend['Jefe_de_Venta']) | _vacio(_pend['Canal']) | _vacio(_pend['Modelo'])
            faltantes_sol = _pend[_falta]
        # 4) CUC con más de un nombre de cliente
        _cli = pd.concat([df_cal_sol[['CUC', 'Cliente']], df_cal_lev[['CUC', 'Cliente']]]) if not df_cal_lev.empty else df_cal_sol[['CUC', 'Cliente']]
        _cli = _cli.fillna("").astype(str)
        _cli = _cli[(_cli['CUC'].str.strip() != "") & (_cli['Cliente'].str.strip() != "")].copy()
        _cli['_n'] = _cli['Cliente'].map(_norm_nombre)
        _g = _cli.groupby('CUC')['_n'].nunique()
        cuc_conflicto = _cli[_cli['CUC'].isin(_g[_g > 1].index)]
        # 5) equipos con datos incompletos
        inc_inv = pd.DataFrame()
        if not df_cal_inv.empty:
            _inc = pd.Series(False, index=df_cal_inv.index)
            for _c in ("Tipo", "Modelo", "Canal", "Ubicación", "Estatus"):
                _inc |= _vacio(df_cal_inv[_c])
            inc_inv = df_cal_inv[_inc]
        # 6) nombres parecidos
        n_parecidos = {}
        for _etq, _col in (("Jefe de Venta", "Jefe_de_Venta"), ("Supervisor", "Supervisor"), ("Ruta (chofer)", "Ruta")):
            _nom = [n for n in pd.concat([df_cal_sol[_col]] + ([df_cal_lev[_col]] if _col in df_cal_lev.columns else [])).fillna("").astype(str).str.strip().unique() if n and n.lower() != "nan"]
            _usados, _grupos = set(), 0
            for _n in _nom:
                if _n in _usados:
                    continue
                _par = [x for x in jefes_parecidos(_n, _nom) if x not in _usados]
                if _par:
                    _grupos += 1
                    _usados.update([_n] + _par)
            n_parecidos[_etq] = _grupos

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi("Series con solicitudes repetidas", len(dup_ser), "Más de una solicitud pendiente", "#DC2626" if len(dup_ser) else "#16A34A")
        with k2:
            render_kpi("Pendientes atrasadas", len(atrasadas_df), "Su fecha programada ya pasó", "#D95F00" if len(atrasadas_df) else "#16A34A")
        with k3:
            render_kpi("CUC con varios nombres", int(_g[_g > 1].shape[0]), "Un mismo cliente escrito distinto", "#D95F00" if len(cuc_conflicto) else "#16A34A")
        with k4:
            render_kpi("Equipos con datos incompletos", len(inc_inv), "Sin tipo, modelo, canal, ubicación o estatus", "#D95F00" if len(inc_inv) else "#16A34A")

        with st.expander(f"Series con más de una solicitud pendiente ({len(dup_ser)})", expanded=len(dup_ser) > 0):
            if dup_ser.empty:
                estado_vacio("No hay series con solicitudes pendientes repetidas.")
            else:
                mostrar_tabla(mayus(dup_ser), use_container_width=True, hide_index=True)
        with st.expander(f"Pendientes atrasadas ({len(atrasadas_df)})"):
            if atrasadas_df.empty:
                estado_vacio("No hay solicitudes pendientes con fecha vencida.")
            else:
                cols_at = [c for c in ['Fecha_Entregado', 'Cliente', 'Modelo', 'Canal', 'Jefe_de_Venta', 'Ruta', 'Días_de_atraso'] if c in atrasadas_df.columns]
                mostrar_tabla(mayus(atrasadas_df[cols_at]), use_container_width=True, hide_index=True)
        with st.expander(f"Pendientes sin jefe de venta, canal o modelo ({len(faltantes_sol)})"):
            if faltantes_sol.empty:
                estado_vacio("Todas las solicitudes pendientes tienen jefe de venta, canal y modelo.")
            else:
                mostrar_tabla(mayus(faltantes_sol[['Fecha_Recibido', 'Cliente', 'Modelo', 'Canal', 'Jefe_de_Venta']]), use_container_width=True, hide_index=True)
        with st.expander(f"Equipos del inventario con datos incompletos ({len(inc_inv)})"):
            if inc_inv.empty:
                estado_vacio("Todos los equipos tienen tipo, modelo, canal, ubicación y estatus.")
            else:
                mostrar_tabla(mayus(inc_inv[['Serie', 'Tipo', 'Modelo', 'Canal', 'Ubicación', 'Estatus']]), use_container_width=True, hide_index=True)
        with st.expander(f"Clientes: CUC con más de un nombre ({int(_g[_g > 1].shape[0])})", expanded=len(cuc_conflicto) > 0):
            if cuc_conflicto.empty:
                estado_vacio("Cada CUC tiene un solo nombre de cliente.")
            else:
                resumen_cuc = (cuc_conflicto.groupby('CUC').agg(Nombres=('Cliente', lambda x: " / ".join(sorted({v.strip() for v in x}))),
                                                              Registros=('Cliente', 'size')).reset_index())
                mostrar_tabla(mayus(resumen_cuc), use_container_width=True, hide_index=True)
                cuc_sel = st.selectbox("CUC a corregir:", list(resumen_cuc['CUC']), key="cal_cuc_sel", index=None, placeholder="Elige un CUC")
                if cuc_sel:
                    opciones_nom = sorted({v.strip() for v in cuc_conflicto[cuc_conflicto['CUC'] == cuc_sel]['Cliente']})
                    nombre_ok = st.selectbox("Nombre correcto:", opciones_nom, key="cal_cuc_nombre", index=None, accept_new_options=True,
                                             placeholder="Elige uno o escribe el nombre correcto")
                    if st.button(":material/merge: Unificar nombre de este CUC", key="btn_unif_cuc"):
                        nombre_ok = _limpiar_nombre(nombre_ok or "")
                        if not nombre_ok:
                            st.error("Elige o escribe el nombre correcto.")
                        else:
                            df_s2, df_l2 = cargar_solicitudes(), cargar_levantamientos()
                            for _df in (df_s2, df_l2):
                                if 'CUC' in _df.columns:
                                    _df.loc[_df['CUC'].astype(str).str.strip() == str(cuc_sel).strip(), 'Cliente'] = nombre_ok
                            ok_s = guardar_solicitudes_seguro(df_s2)
                            guardar_levantamientos(df_l2)
                            if ok_s is not False:
                                st.success(f"Listo: el CUC {cuc_sel} quedó como «{nombre_ok}».")
                                time.sleep(1.2)
                                st.rerun()
        with st.expander("Nombres parecidos (jefes de venta, supervisores y choferes)"):
            for _etq, _n in n_parecidos.items():
                st.markdown(f"- **{_etq}:** " + (f"{_n} posible(s) duplicado(s)" if _n else "sin nombres parecidos"))
            if any(n_parecidos.values()):
                st.caption("Corrígelos en Gestión y Movimientos › Solicitudes › Unificar Nombres.")

elif menu == "Exportar a Excel" and (st.session_state['autenticado'] or st.session_state['es_gerente']):
    render_banner("exportar", "Exportar a Excel",
                  "Reportes para descargar o imprimir, respaldo e importación de la base de datos." if st.session_state['autenticado']
                  else "Reportes para descargar o imprimir.")
    if not st.session_state['autenticado']:
        pass
    elif db_activa():
        try:
            _res_db = db_resumen()
            st.success("Base de datos conectada (PostgreSQL). Registros guardados: " +
                       " | ".join(f"{ {'imagenes_modelos': 'Imágenes', 'horas_extras': 'Horas extras', 'configuracion': 'Configuración'}.get(k, k.capitalize()) }: {v:,}" for k, v in _res_db.items()))
        except Exception as e_db:
            st.error(f"No se pudo consultar la base de datos: {type(e_db).__name__}")
    else:
        st.warning("Base de datos no configurada: la app está usando archivos temporales. Agrega DATABASE_URL en Secrets para que los datos queden guardados de forma permanente.")
    
    if st.session_state['autenticado']:
        sub_pestana = st.radio("Selecciona una opción:", ["Reportes para exportar o imprimir", "Exportar Base de Datos Completa (Excel)", "Respaldo completo (ZIP)", "Importar Base de Datos Completa"], horizontal=True)
    else:
        sub_pestana = "Reportes para exportar o imprimir"
    st.markdown("---")

    if sub_pestana == "Reportes para exportar o imprimir":
        _XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        # 1. Reporte maestro
        with st.container(border=True):
            st.markdown("### :material/inventory_2: Reporte Maestro de Inventario y Solicitudes (Excel)")
            st.caption("Incluye el inventario actual con días de estadía, las solicitudes y los levantamientos.")
            if st.button(":material/download: Preparar Excel", key="btn_exp_maestro"):
                buf_m = io.BytesIO()
                with pd.ExcelWriter(buf_m, engine="openpyxl") as writer:
                    calcular_dias_sin_movimiento(df_inv).to_excel(writer, sheet_name="Inventario", index=False)
                    cargar_solicitudes().to_excel(writer, sheet_name="Solicitudes", index=False)
                    cargar_levantamientos().to_excel(writer, sheet_name="Levantamientos", index=False)
                st.download_button(":material/download: Descargar Reporte Maestro", buf_m.getvalue(),
                                   file_name=f"Reporte_Maestro_Bepensa_{date.today():%Y%m%d}.xlsx", mime=_XLSX)

        # 2. Necesidades de taller
        with st.container(border=True):
            st.markdown("### :material/build: Necesidades de Taller (Excel)")
            st.caption("Entregas pendientes sin serie asignada, por modelo y año solicitado, con lo disponible y los equipos a reparar sugeridos.")
            _pend_all = pendientes_sin_asignar(cargar_solicitudes())
            _canales_exp = ["Todos"] + sorted({str(c).strip() for c in _pend_all['Canal'].dropna() if str(c).strip() and str(c).strip().lower() != 'nan'})
            canal_exp = st.selectbox("Canal:", _canales_exp, key="filtro_canal_exp_taller")
            _pend_exp = _pend_all if canal_exp == "Todos" else _pend_all[_pend_all['Canal'].astype(str).str.strip() == canal_exp]
            if _pend_exp.empty:
                estado_vacio("No hay solicitudes pendientes sin asignar con el canal seleccionado.")
            else:
                _nec_exp = calcular_necesidad_taller(_pend_exp, df_inv, canal_exp)[0]
                _buf_nt = io.BytesIO()
                with pd.ExcelWriter(_buf_nt, engine="openpyxl") as _w_nt:
                    _nec_exp.to_excel(_w_nt, index=False, sheet_name="Necesidades de Taller")
                st.download_button(":material/download: Descargar Necesidades de Taller", _buf_nt.getvalue(),
                                   file_name=f"necesidades_taller_{date.today():%Y%m%d}.xlsx", mime=_XLSX)

        # 3. Rendimiento de choferes (PDF)
        with st.container(border=True):
            st.markdown("### :material/local_shipping: Rendimiento de Choferes (PDF para imprimir)")
            st.caption(f"Ranking de la catorcena con horas extras contra el límite de {LIMITE_HORAS_EXTRAS} h, y hojas por chofer.")
            try:
                import reportlab  # noqa: F401
                _hay_pdf = True
            except ImportError:
                _hay_pdf = False
            _inicio_act = inicio_catorcena(date.today(), referencia_catorcena())
            ini_e = st.selectbox("Catorcena:", [_inicio_act - timedelta(days=14 * i) for i in range(0, 27)], key="exp_catorcena",
                                 format_func=lambda i: f"{i:%d/%m/%Y} al {i + timedelta(days=13):%d/%m/%Y}" + (" (actual)" if i == _inicio_act else ""))
            fin_e = ini_e + timedelta(days=13)
            if not _hay_pdf:
                st.warning("Para generar los PDF agrega la línea 'reportlab' al archivo requirements.txt del repositorio.")
            else:
                res_e, dia_e, _, _ = calcular_rendimiento(cargar_solicitudes(), ini_e, fin_e, list(CHOFERES_AUTORIZADOS.keys()), cargar_horas_extras())
                if res_e.empty or (int(res_e['Asignadas'].sum()) == 0 and float(res_e['Horas extras'].sum()) == 0):
                    estado_vacio("No hay datos para generar el reporte de esta catorcena.")
                else:
                    e1, e2, e3 = st.columns(3)
                    with e1:
                        st.download_button(":material/download: Reporte general (PDF)", generar_pdf_rendimiento(res_e, dia_e, ini_e, fin_e, "general"),
                                           file_name=f"rendimiento_choferes_{ini_e:%Y%m%d}.pdf", mime="application/pdf")
                    with e2:
                        st.download_button(":material/download: Hojas de todos los choferes (PDF)", generar_pdf_rendimiento(res_e, dia_e, ini_e, fin_e, "individual"),
                                           file_name=f"hojas_choferes_{ini_e:%Y%m%d}.pdf", mime="application/pdf")
                    with e3:
                        ch_e = st.selectbox("Hoja individual de:", list(res_e['Chofer']), key="exp_pdf_chofer", label_visibility="collapsed")
                        st.download_button(":material/download: Hoja individual (PDF)", generar_pdf_rendimiento(res_e, dia_e, ini_e, fin_e, "individual", [ch_e]),
                                           file_name=f"hoja_{str(ch_e).lower().replace(' ', '_')}_{ini_e:%Y%m%d}.pdf", mime="application/pdf")

        # 4. Catálogo de equipos
        with st.container(border=True):
            st.markdown("### :material/menu_book: Catálogo de Equipos (Excel)")
            st.caption("Todos los modelos con sus especificaciones y si tienen imagen.")
            _df_cat = cargar_especificaciones().copy()
            for _c in COLUMNAS_ESPECIFICACIONES:
                if _c not in _df_cat.columns:
                    _df_cat[_c] = ""
            _idx_img_e = indice_imagenes()
            _df_cat_out = _df_cat[COLUMNAS_ESPECIFICACIONES].copy()
            _df_cat_out.insert(1, 'Imagen', _df_cat['Modelo'].astype(str).str.strip().apply(lambda m: "Sí" if _clave_modelo(m) in _idx_img_e else "—"))
            _buf_cat = io.BytesIO()
            with pd.ExcelWriter(_buf_cat, engine="openpyxl") as _w_cat:
                _df_cat_out.to_excel(_w_cat, index=False, sheet_name="Catálogo de Equipos")
            st.download_button(":material/download: Descargar Catálogo de Equipos", _buf_cat.getvalue(),
                               file_name="catalogo_equipos.xlsx", mime=_XLSX)

    elif sub_pestana == "Exportar Base de Datos Completa (Excel)":
        st.markdown("### :material/database: Base de Datos Completa (Excel)")
        st.markdown("Genera un archivo completo con el inventario actual, levantamientos, solicitudes y la bitácora de movimientos en pestañas separadas.")
        if st.button(":material/download: Generar Archivo Excel"):
            output_file = "Reporte_Inventario_Capacidades_Bepensa.xlsx"
            df_export = calcular_dias_sin_movimiento(df_inv)
            
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                df_export.to_excel(writer, sheet_name='Inventario Actual', index=False)
                
                df_lev_exp = cargar_levantamientos()
                if not df_lev_exp.empty:
                    df_lev_exp.to_excel(writer, sheet_name='Levantamientos', index=False)
                    
                df_sol_exp = cargar_solicitudes()
                if not df_sol_exp.empty:
                    df_sol_exp.to_excel(writer, sheet_name='Solicitudes', index=False)
                    
                df_h = cargar_historial()
                if not df_h.empty:
                    columnas_excel = ["Fecha_Hora", "Usuario", "Serie", "Modelo", "Tipo_Movimiento", "Ruta", "Motivo", "Detalles"]
                    df_h = df_h[[col for col in columnas_excel if col in df_h.columns]]
                    df_h.to_excel(writer, sheet_name='Historial Movimientos', index=False)
                
            with open(output_file, "rb") as f:
                st.download_button(
                    label=":material/download: Click Aquí para Descargar el Archivo",
                    data=f,
                    file_name=output_file,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            st.success("¡Archivo Excel generado correctamente con todas las pestañas!")
            
    elif sub_pestana == "Respaldo completo (ZIP)":
        st.markdown("### :material/shield: Respaldo completo (ZIP)")
        st.markdown("Un archivo ZIP con un CSV por tabla (inventario, solicitudes, levantamientos, historial, especificaciones, horas extras y configuración) "
                    "y las imágenes de los modelos. Descárgalo antes de cambios grandes, como unificar nombres o importar archivos.")
        if not db_activa():
            st.info("El respaldo ZIP está disponible cuando la app trabaja con la base de datos de Neon.")
        elif st.button(":material/download: Preparar respaldo", key="btn_resp_zip"):
            with st.spinner("Preparando el respaldo..."):
                _zip_resp = generar_respaldo_zip()
            st.download_button(":material/download: Descargar respaldo (ZIP)", _zip_resp,
                               file_name=f"respaldo_comodatos_{datetime.now():%Y%m%d_%H%M}.zip", mime="application/zip")

    elif sub_pestana == "Importar Base de Datos Completa":
        st.markdown("Sube tu archivo Excel y **selecciona manualmente qué pestaña de tu archivo corresponde a cada apartado** de la aplicación.")
        
        archivo_completo = st.file_uploader("Selecciona tu archivo Excel con múltiples pestañas", type=["xlsx", "xls"])
        
        if archivo_completo is not None:
            try:
                xls = pd.ExcelFile(archivo_completo)
                nombres_hojas = xls.sheet_names
                
                st.markdown("---")
                st.markdown("### Mapeo Manual de Pestañas")
                
                opciones_hojas_vacio = ["(No importar esta sección)"] + nombres_hojas
                
                hoja_inventario = st.selectbox("Selecciona la pestaña de tu Excel que corresponde al **Inventario Actual**:", opciones_hojas_vacio)
                hoja_levantamientos = st.selectbox("Selecciona la pestaña de tu Excel que corresponde a **Levantamientos**:", opciones_hojas_vacio)
                hoja_solicitudes = st.selectbox("Selecciona la pestaña de tu Excel que corresponde a **Solicitudes**:", opciones_hojas_vacio)
                hoja_historial = st.selectbox("Selecciona la pestaña de tu Excel que corresponde al **Historial de Movimientos**:", opciones_hojas_vacio)
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                if st.button(":material/send: Ejecutar Importación Seleccionada"):
                    import_count = 0
                    
                    if hoja_inventario != "(No importar esta sección)":
                        df_temp = leer_excel_texto(archivo_completo, hoja_inventario).fillna("")
                        df_temp = limpiar_y_mapear_columnas(df_temp, ESQUEMA_COLUMNAS)
                        guardar_datos(df_temp)
                        import_count += 1
                        st.success(f"Inventario Actualizado: {len(df_temp)} registros importados desde la pestaña '{hoja_inventario}'.")
                        
                    if hoja_levantamientos != "(No importar esta sección)":
                        df_temp = leer_excel_texto(archivo_completo, hoja_levantamientos).fillna("")
                        df_temp = limpiar_y_mapear_columnas(df_temp, COLUMNAS_LEVANTAMIENTOS)
                        guardar_levantamientos(df_temp)
                        import_count += 1
                        st.success(f"Levantamientos Actualizados: {len(df_temp)} registros importados desde la pestaña '{hoja_levantamientos}'.")
                        
                    if hoja_solicitudes != "(No importar esta sección)":
                        df_temp = leer_excel_texto(archivo_completo, hoja_solicitudes).fillna("")
                        df_temp = limpiar_y_mapear_columnas(df_temp, COLUMNAS_SOLICITUDES)
                        guardar_solicitudes_seguro(df_temp)
                        import_count += 1
                        st.success(f"Solicitudes Actualizadas: {len(df_temp)} registros importados desde la pestaña '{hoja_solicitudes}'.")

                    if hoja_historial != "(No importar esta sección)":
                        df_temp = leer_excel_texto(archivo_completo, hoja_historial).fillna("")
                        df_temp = limpiar_y_mapear_columnas(df_temp, COLUMNAS_HISTORIAL)
                        guardar_historial(df_temp)
                        import_count += 1
                        st.success(f"Historial Actualizado: {len(df_temp)} registros importados desde la pestaña '{hoja_historial}'.")
                        
                    if import_count > 0:
                        st.toast("Operación completada")
                        st.success("¡Todas las pestañas seleccionadas se han importado y reflejado correctamente en el sistema!")
                        time.sleep(3)
                        st.rerun()
                    else:
                        st.warning("Debes seleccionar al menos una pestaña para importar.")
            except Exception as e:
                st.error(f"Error al leer el archivo Excel: {e}")