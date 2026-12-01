#!/usr/bin/env python3
"""Resumen diario por correo de entregas y levantamientos del canal Tradicional (app de Comodatos).

Lee la tabla de solicitudes de la base PostgreSQL (Neon), calcula el resumen del día y del mes con las mismas
reglas de la app y lo envía por correo. SOLO incluye datos del canal indicado (por defecto Tradicional).

Uso:
    python resumen_diario.py                    # resumen de hoy (hora de Cancún) y envío
    python resumen_diario.py --probar           # solo muestra el resumen y guarda resumen_preview.html
    python resumen_diario.py --fecha 2026-11-26 # resumen de otro día

Variables de entorno:
    DATABASE_URL        cadena de conexión de Neon
    EMAIL_DESTINOS      correos que reciben el resumen, separados por coma
    SMTP_HOST, SMTP_PORT (587), SMTP_USER, SMTP_PASSWORD, EMAIL_REMITENTE (por defecto SMTP_USER),
    SMTP_SEGURIDAD      starttls (puerto 587), ssl (puerto 465) o ninguna; si no se indica, se deduce del puerto
    CANAL               canal del resumen (por defecto Tradicional)
    SALTAR_SIN_SERVICIOS  true (por defecto): si ese día el canal no tuvo servicios programados, no se envía nada
"""
import argparse
import html as _html
import os
import re
import smtplib
import ssl
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta
from email.message import EmailMessage

import pandas as pd

# Mismas reglas que la app
STATUS_COMPLETADO = ["entregado", "transferido", "realizado", "levantado"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MAX_FILAS_TABLA = 15


# ---------------------------------------------------------------- utilidades de texto
def _clave(v):
    """Para comparar sin importar mayúsculas, acentos ni espacios de más."""
    t = unicodedata.normalize("NFKD", str(v))
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).casefold()
    return re.sub(r"\s+", " ", t).strip()


def _limpio(v):
    t = re.sub(r"\s+", " ", str(v)).strip()
    return "" if t.lower() in ("nan", "none", "nat") else t


def _unificar_nombres(serie):
    """Un solo nombre por persona aunque lo hayan escrito con otras mayúsculas, acentos o espacios."""
    vals = serie.fillna("").astype(str).map(_limpio)
    cont = {}
    for nombre, veces in vals[vals != ""].value_counts().items():
        cont.setdefault(_clave(nombre), Counter())[nombre] += int(veces)

    def orden(kv):
        nom, veces = kv
        mixto = nom != nom.upper() and nom != nom.lower()
        return (-mixto, -veces, -int(any(ord(ch) > 127 for ch in nom)), -len(nom), nom)
    mejor = {k: sorted(c.items(), key=orden)[0][0] for k, c in cont.items()}
    return vals.map(lambda v: mejor.get(_clave(v), v) if v else "")


def _fechas(serie):
    t = serie.astype(str).str.strip().str[:10]
    f = pd.to_datetime(t, errors="coerce", format="%Y-%m-%d")
    pend = f.isna() & t.ne("") & ~t.str.lower().isin(["nan", "nat", "none"])
    if pend.any():
        try:
            f.loc[pend] = pd.to_datetime(t[pend], errors="coerce", dayfirst=True, format="mixed")
        except Exception:
            pass
    return f


def _anio(v):
    t = _limpio(v)
    return t[:-2] if re.fullmatch(r"\d{4}\.0", t) else t


# ---------------------------------------------------------------- cálculo
def _clasificar(df):
    d = df.copy()
    d["_f"] = _fechas(d["Fecha_Entregado"])
    est = d["Status"].astype(str).str.strip().str.lower()
    d["_completada"] = est.isin(STATUS_COMPLETADO)
    d["_cancelada"] = est == "cancelado"
    d["_pendiente"] = est == "pendiente"
    mov = d["Movimiento"].astype(str).str.lower()
    doc = d["Proyecto"].astype(str).str.strip().str.lower() == "documental"
    d["_tipo"] = ["Documentales" if es_doc else ("Levantamientos" if "levant" in m else ("Reubicaciones" if "reubic" in m else "Entregas"))
                  for m, es_doc in zip(mov, doc)]
    return d


def _lider(base):
    """Jefe(s) de venta con más servicios en `base`: ([nombres], cantidad) o None."""
    if base.empty:
        return None
    jefes = _unificar_nombres(base["Jefe_de_Venta"])
    cuenta = jefes[jefes != ""].value_counts()
    if cuenta.empty:
        return None
    mayor = int(cuenta.iloc[0])
    return sorted(cuenta[cuenta == mayor].index.tolist(), key=_clave), mayor


def calcular_resumen(df, fecha, canal="Tradicional"):
    d = df.copy()
    d = d[d["Canal"].map(_clave) == _clave(canal)]          # regla de oro: solo el canal indicado
    d = _clasificar(d)
    hoy = pd.Timestamp(fecha)
    dia = d[d["_f"] == hoy]

    def contar(base, tipo, col):
        return int(base[(base["_tipo"] == tipo) & base[col]].shape[0])

    r = {"fecha": fecha, "canal": canal, "programadas": int(len(dia))}
    for tipo, clave in (("Entregas", "ent"), ("Levantamientos", "lev")):
        r[f"{clave}_conc"] = contar(dia, tipo, "_completada")
        r[f"{clave}_canc"] = contar(dia, tipo, "_cancelada")
        r[f"{clave}_pend"] = contar(dia, tipo, "_pendiente")
    r["otros_conc"] = int(dia[dia["_tipo"].isin(["Reubicaciones", "Documentales"]) & dia["_completada"]].shape[0])
    r["conc"], r["canc"], r["pend"] = int(dia["_completada"].sum()), int(dia["_cancelada"].sum()), int(dia["_pendiente"].sum())
    r["base_cumpl"] = r["programadas"] - r["canc"]
    r["cumplimiento"] = round(r["conc"] / r["base_cumpl"] * 100) if r["base_cumpl"] > 0 else None
    # pendientes cuya fecha ya pasó, separadas por tipo
    atras = d[d["_pendiente"] & (d["_f"] < hoy)]
    r["atr_ent"] = int((atras["_tipo"] == "Entregas").sum())
    r["atr_lev"] = int((atras["_tipo"] == "Levantamientos").sum())
    # choferes del día
    ch = _unificar_nombres(dia["Ruta"]) if len(dia) else pd.Series(dtype=str)
    top = dia[dia["_completada"] & (ch != "")].assign(_ch=ch).groupby("_ch").size().sort_values(ascending=False) if len(dia) else pd.Series(dtype=int)
    r["top_choferes"] = [(n, int(v)) for n, v in top.head(3).items()]
    # acumulado del mes actual (del día 1 a la fecha del resumen)
    mes = d[(d["_f"] >= pd.Timestamp(date(fecha.year, fecha.month, 1))) & (d["_f"] <= hoy)]
    mes_ent = mes[(mes["_tipo"] == "Entregas") & mes["_completada"]]
    mes_lev = mes[(mes["_tipo"] == "Levantamientos") & mes["_completada"]]
    r["mes_nombre"] = f"{MESES[fecha.month - 1]} {fecha.year}"
    r["mes_ent_total"], r["mes_lev_total"] = int(len(mes_ent)), int(len(mes_lev))
    r["lider_ent"], r["lider_lev"] = _lider(mes_ent), _lider(mes_lev)
    # equipos entregados en el mes por modelo y año del equipo
    filas = []
    if not mes_ent.empty:
        t = pd.DataFrame({"Modelo": mes_ent["Modelo"].map(_limpio).replace("", "Sin modelo"), "Año": mes_ent["Año"].map(_anio)})
        t["_k"] = t["Modelo"].map(_clave)
        nombre_modelo = {k: g["Modelo"].value_counts().index[0] for k, g in t.groupby("_k")}
        g = t.groupby(["_k", "Año"]).size().reset_index(name="Equipos")
        g["Modelo"] = g["_k"].map(nombre_modelo)
        g = g.sort_values(["Equipos", "Modelo", "Año"], ascending=[False, True, True])
        filas = [(row.Modelo, row.Año, int(row.Equipos)) for row in g.itertuples()]
    if len(filas) > MAX_FILAS_TABLA:
        resto = sum(f[2] for f in filas[MAX_FILAS_TABLA:])
        filas = filas[:MAX_FILAS_TABLA] + [("Otros modelos", "", resto)]
    r["tabla_modelos"] = filas
    return r


# ---------------------------------------------------------------- mensaje
def _fecha_larga(f):
    return f"{DIAS[f.weekday()]} {f:%d/%m/%Y}"


def _servicios(n):
    return f"{n} servicio" + ("" if n == 1 else "s")


def _cumplimiento(r):
    return f"{r['cumplimiento']}% ({r['conc']} de {r['base_cumpl']} programadas)" if r["cumplimiento"] is not None else "sin servicios programados"


def _lider_texto(lid):
    if not lid:
        return "sin datos"
    nombres, n = lid
    return f"{' / '.join(nombres)} ({n})"


def asunto_correo(r):
    return f"Resumen diario de Comodatos · Canal {r['canal']} · {_fecha_larga(r['fecha'])}"


def texto_correo(r):
    L = [f"Resumen diario de Comodatos · Canal {r['canal']}", _fecha_larga(r["fecha"]), "",
         "ENTREGAS DEL DÍA", f"  Concretadas: {r['ent_conc']}", f"  Canceladas: {r['ent_canc']}", f"  Pendientes: {r['ent_pend']}", "",
         "LEVANTAMIENTOS DEL DÍA", f"  Concretados: {r['lev_conc']}", f"  Cancelados: {r['lev_canc']}", f"  Pendientes: {r['lev_pend']}", ""]
    if r["otros_conc"]:
        L += [f"Reubicaciones y documentales concretados: {r['otros_conc']}", ""]
    L += [f"Cumplimiento del día: {_cumplimiento(r)}",
          f"Pendientes atrasadas: {r['atr_ent']} por entregar · {r['atr_lev']} por levantar", "",
          f"ACUMULADO DE {r['mes_nombre'].upper()}",
          f"  Jefe de venta con más entregas: {_lider_texto(r['lider_ent'])}",
          f"  Jefe de venta con más levantamientos: {_lider_texto(r['lider_lev'])}",
          f"  Equipos entregados en el mes: {r['mes_ent_total']}   |   Equipos levantados en el mes: {r['mes_lev_total']}", ""]
    if r["tabla_modelos"]:
        ancho = max(len(f[0]) for f in r["tabla_modelos"] + [("Modelo", "", 0)])
        L += ["  Entregas del mes por modelo y año del equipo:", f"  {'Modelo'.ljust(ancho)}  {'Año'.ljust(6)}  Equipos"]
        L += [f"  {m.ljust(ancho)}  {a.ljust(6)}  {n}" for m, a, n in r["tabla_modelos"]]
        L += [f"  {'TOTAL'.ljust(ancho)}  {''.ljust(6)}  {r['mes_ent_total']}", ""]
    if r["top_choferes"]:
        L += ["Choferes del día"] + [f"  {i}. {n}: {_servicios(c)}" for i, (n, c) in enumerate(r["top_choferes"], 1)] + [""]
    L += [f"Solo incluye datos del canal {r['canal']}. Mensaje automático de la app de Comodatos."]
    return "\n".join(L)


def html_correo(r):
    e = _html.escape

    def tarjeta(titulo, conc, canc, pend, color):
        return (f'<td width="50%" valign="top" style="padding:6px;">'
                f'<table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #E5E7EB;border-radius:10px;border-top:4px solid {color};">'
                f'<tr><td style="padding:12px 14px;font-weight:700;color:#111827;font-size:15px;">{e(titulo)}</td></tr>'
                f'<tr><td style="padding:0 14px 12px 14px;font-size:14px;color:#374151;line-height:1.9;">'
                f'<span style="color:#15803D;">✅ Concretadas:</span> <b style="font-size:18px;color:#111827;">{conc}</b><br>'
                f'<span style="color:#B91C1C;">❌ Canceladas:</span> <b style="font-size:18px;color:#111827;">{canc}</b><br>'
                f'<span style="color:#B45309;">⏳ Pendientes:</span> <b style="font-size:18px;color:#111827;">{pend}</b>'
                f'</td></tr></table></td>')

    def fila(etiqueta, valor):
        return (f'<tr><td style="padding:8px 14px;border-bottom:1px solid #F3F4F6;color:#6B7280;font-size:13px;">{e(etiqueta)}</td>'
                f'<td style="padding:8px 14px;border-bottom:1px solid #F3F4F6;color:#111827;font-size:14px;font-weight:600;" align="right">{e(str(valor))}</td></tr>')

    otros = (f'<p style="margin:10px 6px 0 6px;color:#374151;font-size:13px;">🔁 Reubicaciones y documentales concretados: <b>{r["otros_conc"]}</b></p>' if r["otros_conc"] else "")
    celda = 'style="padding:7px 12px;border-bottom:1px solid #F3F4F6;font-size:13px;color:#111827;"'
    cabeza = 'style="padding:8px 12px;background:#FFF1E6;color:#9A3412;font-size:12px;text-align:{a};"'
    if r["tabla_modelos"]:
        filas = "".join(f'<tr><td {celda}>{e(m)}</td><td {celda}>{e(a) if a else "&nbsp;"}</td><td {celda} align="right"><b>{n}</b></td></tr>' for m, a, n in r["tabla_modelos"])
        tabla = (f'<table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #E5E7EB;border-radius:10px;margin-top:8px;">'
                 f'<tr><td {cabeza.format(a="left")}>Modelo</td><td {cabeza.format(a="left")}>Año del equipo</td><td {cabeza.format(a="right")}>Equipos</td></tr>{filas}'
                 f'<tr><td {celda}><b>Total</b></td><td {celda}>&nbsp;</td><td {celda} align="right"><b>{r["mes_ent_total"]}</b></td></tr></table>')
    else:
        tabla = '<p style="margin:8px 0 0 0;color:#6B7280;font-size:13px;">Todavía no hay entregas concretadas en el mes.</p>'
    choferes = "".join(f"<li>{e(n)}: {e(_servicios(c))}</li>" for n, c in r["top_choferes"])
    return f"""<!DOCTYPE html><html><body style="margin:0;padding:0;background:#F3F4F6;font-family:Segoe UI,Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:16px;">
<table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;background:#FFFFFF;border-radius:12px;overflow:hidden;">
<tr><td style="background:#D95F00;padding:18px 20px;color:#FFFFFF;">
<div style="font-size:20px;font-weight:700;">📊 Resumen diario de Comodatos</div>
<div style="font-size:14px;opacity:.95;margin-top:4px;">Canal {e(r["canal"])} · 📅 {e(_fecha_larga(r["fecha"]))}</div></td></tr>
<tr><td style="padding:14px 10px 4px 10px;"><table width="100%" cellpadding="0" cellspacing="0"><tr>
{tarjeta("📦 Entregas del día", r["ent_conc"], r["ent_canc"], r["ent_pend"], "#D95F00")}
{tarjeta("🔄 Levantamientos del día", r["lev_conc"], r["lev_canc"], r["lev_pend"], "#2563EB")}
</tr></table>{otros}</td></tr>
<tr><td style="padding:10px 10px 4px 10px;"><table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #E5E7EB;border-radius:10px;">
{fila("📈 Cumplimiento del día", _cumplimiento(r))}{fila("⚠️ Pendientes atrasadas", f"{r['atr_ent']} por entregar · {r['atr_lev']} por levantar")}
</table></td></tr>
<tr><td style="padding:14px 16px 4px 16px;"><div style="font-weight:700;color:#111827;font-size:15px;">🗓️ Acumulado de {e(r["mes_nombre"])}</div></td></tr>
<tr><td style="padding:6px 10px 4px 10px;"><table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #E5E7EB;border-radius:10px;">
{fila("🥇 Jefe de venta con más entregas", _lider_texto(r["lider_ent"]))}{fila("🥇 Jefe de venta con más levantamientos", _lider_texto(r["lider_lev"]))}
{fila("📦 Equipos entregados en el mes", r["mes_ent_total"])}{fila("🔄 Equipos levantados en el mes", r["mes_lev_total"])}
</table></td></tr>
<tr><td style="padding:8px 16px 4px 16px;"><div style="font-weight:700;color:#111827;font-size:14px;">Entregas del mes por modelo y año del equipo</div>{tabla}</td></tr>
{f'<tr><td style="padding:14px 20px 0 20px;"><div style="font-weight:700;color:#111827;font-size:14px;">🏆 Choferes del día</div><ul style="margin:6px 0 0 18px;padding:0;color:#374151;font-size:14px;line-height:1.7;">{choferes}</ul></td></tr>' if choferes else ""}
<tr><td style="padding:16px 20px;color:#9CA3AF;font-size:12px;">Solo incluye datos del canal {e(r["canal"])}. Cumplimiento = concretadas ÷ (programadas − canceladas). Mensaje automático de la app de Comodatos.</td></tr>
</table></td></tr></table></body></html>"""


# ---------------------------------------------------------------- destinatarios y correo
def enmascarar_correo(c):
    """ana.perez@empresa.com -> a***@empresa.com (para no mostrar direcciones completas en los registros)."""
    usuario, _, dominio = str(c).partition("@")
    return (usuario[:1] + "***@" + dominio) if dominio else str(c)[:1] + "***"


def lista_valores(texto):
    """Separa por coma, punto y coma o salto de línea y quita repetidos."""
    vistos, res = set(), []
    for v in re.split(r"[,;\n]+", str(texto or "")):
        v = v.strip()
        if v and v.lower() not in vistos:
            vistos.add(v.lower())
            res.append(v)
    return res


def construir_correo(r, remitente, destinatario):
    msg = EmailMessage()
    msg["Subject"] = asunto_correo(r)
    msg["From"] = remitente
    msg["To"] = destinatario
    msg.set_content(texto_correo(r))
    msg.add_alternative(html_correo(r), subtype="html")
    return msg


def limpiar_clave(clave):
    """Quita espacios y saltos de línea pegados por error; las contraseñas de aplicación de Google se muestran como «abcd efgh ijkl mnop»."""
    c = str(clave or "").strip()
    return c.replace(" ", "") if re.fullmatch(r"[A-Za-z]{4}( [A-Za-z]{4}){3}", c) else c


def modo_seguridad(puerto, texto=""):
    """starttls (puerto 587), ssl (puerto 465) o ninguna. Si no se indica, se deduce del puerto."""
    t = str(texto or "").strip().lower()
    if t in ("starttls", "ssl", "ninguna"):
        return t
    return "ssl" if int(puerto) == 465 else "starttls"


class _ErrorSMTP(Exception):
    def __init__(self, etapa, original, extra=""):
        super().__init__(f"{etapa}: {type(original).__name__}: {str(original)[:150]}{extra}")
        self.etapa, self.original = etapa, original


def _conectar_smtp(host, puerto, modo, usuario, clave):
    etapa = "conectando con el servidor"
    srv = None
    try:
        srv = smtplib.SMTP_SSL(host, puerto, timeout=30, context=ssl.create_default_context()) if modo == "ssl" else smtplib.SMTP(host, puerto, timeout=30)
        if modo == "starttls":
            etapa = "activando el cifrado (STARTTLS)"
            srv.starttls(context=ssl.create_default_context())
        if usuario:
            etapa = "iniciando sesión (usuario y contraseña)"
            srv.ehlo_or_helo_if_needed()
            srv.login(usuario, clave)
        return srv
    except Exception as e:
        extra = ""
        if etapa.startswith("iniciando sesión"):
            anuncia = (getattr(srv, "esmtp_features", {}) or {}).get("auth", "ninguna") if srv is not None else "?"
            extra = (f" [diagnóstico: el servidor anuncia autenticación «{anuncia}»; usuario con @: {'sí' if '@' in usuario else 'NO'}; "
                     f"dominio del usuario: {usuario.split('@')[-1] if '@' in usuario else '-'}; contraseña de {len(clave)} caracteres"
                     f"{' con espacios' if ' ' in clave else ''}]")
        if srv is not None:
            try:
                srv.close()
            except Exception:
                pass
        raise _ErrorSMTP(etapa, e, extra)


def enviar_correos(r, destinos, config=None):
    """Un correo por destinatario (nadie ve las direcciones de los demás). Devuelve la lista de errores.
    Si el cifrado configurado no funciona (p. ej. STARTTLS en el puerto 465), prueba el otro modo."""
    c = config or os.environ
    host = c.get("SMTP_HOST", "").strip()
    puerto = int(str(c.get("SMTP_PORT", "587") or "587").strip())
    usuario, clave = c.get("SMTP_USER", "").strip(), limpiar_clave(c.get("SMTP_PASSWORD", ""))
    remitente = c.get("EMAIL_REMITENTE", "").strip() or usuario
    modo = modo_seguridad(puerto, c.get("SMTP_SEGURIDAD", ""))
    if not host or not remitente:
        return ["Correo: faltan SMTP_HOST y SMTP_USER (o EMAIL_REMITENTE)."]
    intentos = [modo] + ([m for m in ("ssl", "starttls") if m != modo] if modo != "ninguna" else [])
    srv, fallos = None, []
    for m in intentos:
        try:
            srv = _conectar_smtp(host, puerto, m, usuario, clave)
            if fallos:
                print(f"Se conectó usando el modo «{m}» (el modo «{intentos[0]}» no funcionó).")
            break
        except _ErrorSMTP as e:
            fallos.append(f"modo {m}: {e}")
            if isinstance(e.original, smtplib.SMTPAuthenticationError):
                break   # usuario o contraseña incorrectos: otro modo no lo arregla
    if srv is None:
        return [f"Correo (conexión a {host}:{puerto}): " + " | ".join(fallos)]
    errores = []
    try:
        for dest in destinos:
            try:
                srv.send_message(construir_correo(r, remitente, dest))
                print(f"Correo a {enmascarar_correo(dest)}: enviado")
            except Exception as e:
                errores.append(f"Correo a {enmascarar_correo(dest)} (enviando): {type(e).__name__}: {str(e)[:150]}")
    finally:
        try:
            srv.quit()
        except Exception:
            pass
    return errores


# ---------------------------------------------------------------- base de datos
def validar_url_bd(url):
    """Quita comillas y espacios y avisa con claridad si no es una cadena de conexión de base de datos."""
    u = str(url).strip().strip("\"'").strip()
    if not u.startswith(("postgresql://", "postgres://", "postgresql+psycopg2://", "sqlite:")):
        inicio = u.split("://")[0] + "://" if "://" in u else "(sin «://»)"
        sys.exit("ERROR: DATABASE_URL no es una cadena de conexión de Neon: empieza con " + inicio + " y debe empezar con postgresql://\n"
                 "En Neon abre tu proyecto, presiona el botón Connect, elige tu base y copia la cadena completa "
                 "(también la puedes copiar de los Secrets de tu app en Streamlit Cloud).")
    return u


def leer_datos(url):
    from sqlalchemy import create_engine, text
    u = validar_url_bd(url)
    for pref in ("postgresql://", "postgres://"):
        if u.startswith(pref):
            u = "postgresql+psycopg2://" + u[len(pref):]
            break
    eng = create_engine(u, pool_pre_ping=True)
    cols = ", ".join(f'"{c}"' for c in ("Fecha_Entregado", "Status", "Proyecto", "Movimiento", "Ruta", "Canal", "Jefe_de_Venta", "Modelo", "Año"))
    with eng.connect() as con:
        return pd.read_sql(text(f"SELECT {cols} FROM solicitudes"), con)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", help="AAAA-MM-DD (por defecto hoy, hora de Cancún)")
    ap.add_argument("--probar", action="store_true", help="solo muestra el resumen")
    args = ap.parse_args()
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        sys.exit("ERROR: falta el secreto DATABASE_URL (o está vacío).")
    if args.fecha:
        fecha = datetime.strptime(args.fecha, "%Y-%m-%d").date()
    else:
        from datetime import timezone
        fecha = (datetime.now(timezone.utc) - timedelta(hours=5)).date()   # hora de Cancún (UTC-5, sin horario de verano)
    canal = os.environ.get("CANAL", "").strip() or "Tradicional"
    r = calcular_resumen(leer_datos(url), fecha, canal)
    print(texto_correo(r))
    destinos = lista_valores(os.environ.get("EMAIL_DESTINOS", ""))
    if args.probar:
        print(f"\nAsunto del correo: {asunto_correo(r)}")
        with open("resumen_preview.html", "w", encoding="utf-8") as f:
            f.write(html_correo(r))
        print("Vista previa del correo guardada en resumen_preview.html")
        print(f"Destinos de correo configurados: {len(destinos)}" + (": " + ", ".join(enmascarar_correo(c) for c in destinos) if destinos else " (el secreto EMAIL_DESTINOS está vacío o no existe)"))
        if r["programadas"] == 0:
            print("Ese día el canal no tuvo servicios programados: en un envío real no se mandaría nada.")
        print("\n(Modo prueba: no se envió nada.)")
        return
    if r["programadas"] == 0 and os.environ.get("SALTAR_SIN_SERVICIOS", "true").lower() != "false":
        print("\nNo hubo servicios programados ese día en el canal: no se envía correo.")
        return
    if not destinos:
        sys.exit("ERROR: no hay destinatarios. Configura el secreto EMAIL_DESTINOS.")
    errores = enviar_correos(r, destinos)
    if errores:
        sys.exit("ATENCIÓN, hubo errores:\n- " + "\n- ".join(errores))


if __name__ == "__main__":
    main()