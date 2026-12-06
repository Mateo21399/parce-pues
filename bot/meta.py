"""Publica en Instagram y en la página de Facebook con la API oficial de Meta (Graph API)."""
import json
import os
import time

import requests


def _url(config, ruta):
    return f"https://graph.facebook.com/{config.get('graph_version', 'v23.0')}/{ruta}"


def _post(config, ruta, datos):
    r = requests.post(_url(config, ruta), data=datos, timeout=60)
    j = r.json()
    if r.status_code != 200 or "error" in j:
        raise RuntimeError(f"Meta respondió con error en {ruta}: {j}")
    return j


def credenciales():
    return {
        "token": os.environ.get("META_TOKEN", ""),
        "pagina": os.environ.get("FB_PAGE_ID", ""),
        "instagram": os.environ.get("IG_USER_ID", ""),
    }


def configurado():
    c = credenciales()
    return bool(c["token"] and (c["pagina"] or c["instagram"]))


def instagram(config, url_imagen, texto):
    c = credenciales()
    contenedor = _post(config, f"{c['instagram']}/media",
                       {"image_url": url_imagen, "caption": texto, "access_token": c["token"]})["id"]
    for _ in range(20):  # esperar a que Instagram termine de procesar la imagen
        estado = requests.get(_url(config, contenedor),
                              params={"fields": "status_code", "access_token": c["token"]}, timeout=30).json()
        if estado.get("status_code") == "FINISHED":
            break
        if estado.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram no pudo procesar la imagen: {estado}")
        time.sleep(5)
    return _post(config, f"{c['instagram']}/media_publish",
                 {"creation_id": contenedor, "access_token": c["token"]})["id"]


def instagram_carrusel(config, urls, texto):
    """Varias imágenes en una sola publicación de Instagram."""
    c = credenciales()
    hijos = []
    for url in urls:
        hijo = _post(config, f"{c['instagram']}/media",
                     {"image_url": url, "is_carousel_item": "true", "access_token": c["token"]})["id"]
        _esperar_instagram(config, hijo, c["token"], intentos=30)
        hijos.append(hijo)
    contenedor = _post(config, f"{c['instagram']}/media", {
        "media_type": "CAROUSEL", "children": ",".join(hijos), "caption": texto,
        "access_token": c["token"]})["id"]
    _esperar_instagram(config, contenedor, c["token"], intentos=30)
    return _post(config, f"{c['instagram']}/media_publish",
                 {"creation_id": contenedor, "access_token": c["token"]})["id"]


def facebook_varias(config, urls, texto):
    """Varias fotos en una sola publicación de la página de Facebook."""
    c = credenciales()
    datos = {"message": texto, "access_token": c["token"]}
    for i, url in enumerate(urls):
        foto = _post(config, f"{c['pagina']}/photos",
                     {"url": url, "published": "false", "access_token": c["token"]})["id"]
        datos[f"attached_media[{i}]"] = json.dumps({"media_fbid": foto})
    return _post(config, f"{c['pagina']}/feed", datos)["id"]


def facebook(config, url_imagen, texto):
    c = credenciales()
    return _post(config, f"{c['pagina']}/photos",
                 {"url": url_imagen, "message": texto, "access_token": c["token"]})["id"]


def instagram_historia(config, url_imagen):
    c = credenciales()
    contenedor = _post(config, f"{c['instagram']}/media",
                       {"image_url": url_imagen, "media_type": "STORIES", "access_token": c["token"]})["id"]
    for _ in range(20):
        estado = requests.get(_url(config, contenedor),
                              params={"fields": "status_code", "access_token": c["token"]}, timeout=30).json()
        if estado.get("status_code") == "FINISHED":
            break
        if estado.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram no pudo procesar la historia: {estado}")
        time.sleep(5)
    return _post(config, f"{c['instagram']}/media_publish",
                 {"creation_id": contenedor, "access_token": c["token"]})["id"]


def facebook_historia(config, url_imagen):
    c = credenciales()
    foto = _post(config, f"{c['pagina']}/photos",
                 {"url": url_imagen, "published": "false", "access_token": c["token"]})["id"]
    r = _post(config, f"{c['pagina']}/photo_stories", {"photo_id": foto, "access_token": c["token"]})
    return r.get("post_id") or r.get("id") or str(r)


def _esperar_instagram(config, contenedor, token, intentos=60):
    for _ in range(intentos):  # los videos se demoran más en procesar
        estado = requests.get(_url(config, contenedor),
                              params={"fields": "status_code,status", "access_token": token}, timeout=30).json()
        if estado.get("status_code") == "FINISHED":
            return
        if estado.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram no pudo procesar el video: {estado}")
        time.sleep(8)
    raise RuntimeError("Instagram se demoró demasiado procesando el video")


def _subir_bytes(url, token, ruta):
    datos = open(ruta, "rb").read()
    r = requests.post(url, data=datos, timeout=300, headers={
        "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(datos))})
    j = r.json()
    if r.status_code != 200 or "error" in j or j.get("success") is False:
        raise RuntimeError(f"No se pudo subir el video: {j}")
    return j


def instagram_reel(config, ruta_mp4, texto):
    """Sube el video directo a Instagram (sin necesitar una dirección pública) y lo publica como Reel."""
    c = credenciales()
    j = _post(config, f"{c['instagram']}/media", {
        "media_type": "REELS", "upload_type": "resumable", "caption": texto,
        "share_to_feed": "true", "access_token": c["token"]})
    contenedor = j["id"]
    url = j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{config.get('graph_version', 'v23.0')}/{contenedor}"
    _subir_bytes(url, c["token"], ruta_mp4)
    _esperar_instagram(config, contenedor, c["token"])
    return _post(config, f"{c['instagram']}/media_publish",
                 {"creation_id": contenedor, "access_token": c["token"]})["id"]


def facebook_reel(config, ruta_mp4, texto):
    c = credenciales()
    inicio = _post(config, f"{c['pagina']}/video_reels", {"upload_phase": "start", "access_token": c["token"]})
    video = inicio["video_id"]
    url = inicio.get("upload_url") or f"https://rupload.facebook.com/video-upload/{config.get('graph_version', 'v23.0')}/{video}"
    _subir_bytes(url, c["token"], ruta_mp4)
    _post(config, f"{c['pagina']}/video_reels", {
        "upload_phase": "finish", "video_id": video, "video_state": "PUBLISHED",
        "description": texto, "access_token": c["token"]})
    return video
