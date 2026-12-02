"""Lee las estadísticas de Instagram y Facebook (solo lectura). Nunca imprime el token."""
import datetime as dt
import json
import os

import requests

V = "v23.0"
TOKEN = os.environ["META_TOKEN"]
print(f"::add-mask::{TOKEN}")
PAGINA = os.environ.get("FB_PAGE_ID", "")
IG = os.environ.get("IG_USER_ID", "")
salida = {}


def get(ruta, token=None, **params):
    params["access_token"] = token or TOKEN
    try:
        j = requests.get(f"https://graph.facebook.com/{V}/{ruta}", params=params, timeout=60).json()
    except Exception as e:  # noqa
        return {"error": str(e)}
    if "error" in j:
        e = j["error"]
        return {"error": {k: e.get(k) for k in ("message", "code", "error_subcode", "type")}}
    j.pop("paging", None)  # trae el token dentro de los links: nunca mostrarlo
    return j


def guardar(nombre, valor):
    salida[nombre] = valor
    print(f"\n=== {nombre} ===")
    print(json.dumps(valor, ensure_ascii=False, indent=1)[:4000])


hoy = dt.datetime.utcnow()
desde = int((hoy - dt.timedelta(days=7)).timestamp())
hasta = int(hoy.timestamp())

# Qué tipo de token es y qué permisos tiene
dbg = get("debug_token", input_token=TOKEN)
d = dbg.get("data", {})
guardar("token", {"tipo": d.get("type"), "valido": d.get("is_valid"), "permisos": d.get("scopes"),
                  "vence": d.get("expires_at"), "error": dbg.get("error")})

# Token de página (si el token es de usuario)
token_pagina = TOKEN
if PAGINA:
    p = get(PAGINA, fields="access_token,name,followers_count,fan_count")
    if p.get("access_token"):
        token_pagina = p.pop("access_token")
        print(f"::add-mask::{token_pagina}")
    guardar("facebook_pagina", p)

# ---------- Instagram ----------
if IG:
    guardar("ig_cuenta", get(IG, fields="username,followers_count,follows_count,media_count"))
    for m in ["reach", "views", "profile_views", "accounts_engaged", "total_interactions",
              "likes", "comments", "shares", "saves", "follows_and_unfollows", "website_clicks"]:
        guardar(f"ig_7dias_{m}", get(f"{IG}/insights", metric=m, period="day",
                                     metric_type="total_value", since=desde, until=hasta))
    guardar("ig_seguidores_por_dia", get(f"{IG}/insights", metric="follower_count", period="day",
                                         since=desde, until=hasta))
    medios = get(f"{IG}/media", fields="id,caption,timestamp,media_type,media_product_type,like_count,comments_count,permalink", limit=60)
    lista = []
    for m in medios.get("data", []):
        tipo = m.get("media_product_type")
        mets = "reach,views,likes,comments,shares,saved,total_interactions"
        ins = get(f"{m['id']}/insights", metric=mets)
        if "error" in ins:
            ins = get(f"{m['id']}/insights", metric="reach,likes,comments,shares,saved")
        valores = {x["name"]: (x.get("values") or [{}])[0].get("value") for x in ins.get("data", [])}
        lista.append({"fecha": m.get("timestamp"), "tipo": tipo, "texto": (m.get("caption") or "")[:70],
                      "likes": m.get("like_count"), "comentarios": m.get("comments_count"),
                      "link": m.get("permalink"), **valores, "error": ins.get("error")})
    if "error" in medios:
        lista = medios
    guardar("ig_publicaciones", lista)

# ---------- Facebook ----------
if PAGINA:
    for m in ["page_impressions_unique", "page_media_view", "page_post_engagements",
              "page_views_total", "page_follows", "page_daily_follows_unique", "page_fan_adds_unique"]:
        guardar(f"fb_7dias_{m}", get(f"{PAGINA}/insights", token=token_pagina, metric=m, period="day",
                                     since=desde, until=hasta))
    posts = get(f"{PAGINA}/posts", token=token_pagina, limit=40,
                fields="id,message,created_time,permalink_url,shares,reactions.summary(true).limit(0),comments.summary(true).limit(0)")
    lista = []
    for p in posts.get("data", []):
        valores, ins = {}, {}
        for met in ("post_media_view", "post_impressions_unique", "post_clicks"):
            r = get(f"{p['id']}/insights", token=token_pagina, metric=met)
            for x in r.get("data", []):
                valores[x["name"]] = (x.get("values") or [{}])[0].get("value")
        lista.append({"fecha": p.get("created_time"), "texto": (p.get("message") or "")[:70],
                      "reacciones": p.get("reactions", {}).get("summary", {}).get("total_count"),
                      "comentarios": p.get("comments", {}).get("summary", {}).get("total_count"),
                      "compartidos": (p.get("shares") or {}).get("count"), **valores,
                      "error": ins.get("error")})
    if "error" in posts:
        lista = posts
    guardar("fb_publicaciones", lista)

os.makedirs("salida", exist_ok=True)
json.dump(salida, open("salida/estadisticas.json", "w"), ensure_ascii=False, indent=1)
