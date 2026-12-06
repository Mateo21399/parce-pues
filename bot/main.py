"""Parce Pues: crea y publica una publicación cuando toca según config.json.

Uso:
  python bot/main.py                 -> publica si a esta hora toca (lo que corre GitHub cada hora)
  python bot/main.py --revisar       -> solo dice si toca publicar ahora (si/no)
  python bot/main.py --tipo leyenda  -> publica ya mismo una publicación de ese tipo
  python bot/main.py --prueba        -> crea la imagen en vista_previa/ sin publicar ni registrar
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import historial as H  # noqa: E402

RAIZ = H.RAIZ
TIPOS = ["frase", "clima", "noticia", "curiosidad", "leyenda", "barrio", "pueblo"]
COMENTARIOS = [
    "Lo leí y me sentí atacado 🫠",
    "Esto me pasó ayer, no pregunten 😂",
    "Tan real que dolió 😮‍💨",
    "Basado en hechos reales 🎬",
    "El que se ofendió es porque es así 😏",
    "Esto no es indirecta... bueno, sí 😏",
    "Breve pero real 💯",
    "Ni la cucha me conoce tan bien 😂",
    "Me dolió en el alma y en la billetera 💸",
    "Nadie lo dice, pero todos lo vivimos 🤭",
    "Hoy amanecimos sin filtro 😌",
    "Diga si no 👀",
    "Uno ahí, sobreviviendo 🫡",
]
LLAMADOS = [
    "Etiquete al parcero que es así 👇",
    "Mándeselo al del parche 📲",
    "Etiquete al que siempre hace esto 👇",
    "Compártalo en el grupo del parche 😂",
    "Pa'l que la necesitaba hoy 👇",
    "Comente si le ha pasado 😅",
    "Mándeselo a su crush, a ver qué dice 👀",
    "Etiquete al sapo del parche 🐸",
]


def leer_json(nombre):
    return json.loads((RAIZ / nombre).read_text(encoding="utf-8"))


def ahora(config):
    return datetime.now(ZoneInfo(config["zona_horaria"]))


def horarios_del_dia(config, fecha):
    """Horario normal + cambios solo para ese día (config.json -> "extras_por_fecha")."""
    horarios = dict(config["horarios"])
    extra = config.get("extras_por_fecha", {}).get(fecha, {})
    for hora in extra.get("quitar", []):
        horarios.pop(str(hora), None)
    for hora, tipos in extra.get("agregar", {}).items():
        horarios[str(hora)] = tipos
    return horarios


def turno_pendiente(config, hist, momento):
    """Devuelve la hora del turno que toca (o None). Acepta hasta 1 hora de retraso de GitHub."""
    fecha = momento.strftime("%Y-%m-%d")
    for hora in sorted(horarios_del_dia(config, fecha), key=int, reverse=True):
        h = int(hora)
        if h <= momento.hour <= h + 1 and not H.turno_publicado(hist, fecha, hora):
            return hora
    return None


# ---------------------------------------------------------------- contenido

TEMPORADA = ("diciembre", "enero", "velitas", "novena", "nochebuena", "inocentes", "fin_de_ano")


def temas_de_temporada(momento):
    """Temas de frases según la fecha. Las fechas especiales pesan más (velitas, novenas, 24, 28, 31)."""
    temas = ["general", "general", "actitud", "actitud", "familia", "amor", "trabajo", "ciudad"]
    m, d = momento.month, momento.day
    if m == 12 or (m == 1 and d <= 6):
        temas += ["diciembre"] * (8 if m == 12 else 4)
    if m == 12 and 5 <= d <= 8:
        temas += ["velitas"] * 8
    if m == 12 and 16 <= d <= 24:
        temas += ["novena"] * 6
    if m == 12 and 23 <= d <= 25:
        temas += ["nochebuena"] * 8
    if m == 12 and d == 28:
        temas += ["inocentes"] * 8
    if (m == 12 and d >= 29) or (m == 1 and d == 1):
        temas += ["fin_de_ano"] * 8
    if m == 1:
        temas += ["enero"] * 3
    return temas


FECHA_IDEA = re.compile(r"^@(\d{4}-\d{2}-\d{2}) (\d{1,2}) ")
HORA_IDEA = re.compile(r"^@(\d{1,2}) ")


def _leer_ideas():
    archivo = RAIZ / "ideas.txt"
    if not archivo.exists():
        return []
    return [l.strip() for l in archivo.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.strip().startswith("#")]


def idea_fija(linea, turno, fecha):
    """True si la idea está fijada a esta hora ("@10 frase") o a esta fecha y hora ("@2026-12-24 19 frase")."""
    m = FECHA_IDEA.match(linea)
    if m:
        return m.group(1) == fecha and m.group(2) == str(turno)
    m = HORA_IDEA.match(linea)
    return bool(m) and m.group(1) == str(turno)


def cuerpo_idea(linea):
    m = FECHA_IDEA.match(linea) or HORA_IDEA.match(linea)
    return linea[m.end():] if m else linea


def limpiar_ideas_vencidas(hoy):
    """Borra las ideas con fecha que ya pasó (así no salen tarde, por ejemplo un "feliz 1 de diciembre" el día 2)."""
    archivo = RAIZ / "ideas.txt"
    if not archivo.exists():
        return
    lineas = archivo.read_text(encoding="utf-8").splitlines()
    quedan = [l for l in lineas if not ((m := FECHA_IDEA.match(l.strip())) and m.group(1) < hoy)]
    if quedan != lineas:
        archivo.write_text("\n".join(quedan) + "\n", encoding="utf-8")


def tomar_idea(config, hist):
    if os.environ.get("PARCE_PRUEBA") or not (RAIZ / "ideas.txt").exists():  # en prueba no se gastan las ideas
        return None
    turno = os.environ.get("PARCE_TURNO", "")
    fecha = os.environ.get("PARCE_FECHA", "")
    candidatas = _leer_ideas()
    # primero las fijadas a esta hora, luego las libres; las fijadas a otra hora o fecha esperan
    fijas = [l for l in candidatas if idea_fija(l, turno, fecha)]
    libres = [l for l in candidatas if not l.startswith("@")]
    for idea in fijas + libres:
        texto, _, tags = cuerpo_idea(idea).partition("||")  # opcional: "frase || #tag1 #tag2"
        texto, tags = texto.strip(), tags.split()
        if "##" in texto:  # carrusel: "frase 1 ## frase 2" = varias fotos en una sola publicación
            textos = [t.strip() for t in texto.split("##") if t.strip()]
            if textos and not H.ya_usada(" ".join(textos), hist):
                return {"tipo": "frase", "texto": " ".join(textos), "textos": textos,
                        "origen": "idea de Mateo", "idea": idea, "hashtags": tags}
            quitar_idea(idea)
            return None
        import ia
        if ia.disponible(config):
            texto = ia.desde_idea(config, texto) or ""
        if texto and not H.ya_usada(texto, hist):
            return {"tipo": "frase", "texto": texto, "origen": "idea de Mateo", "idea": idea, "hashtags": tags}
        quitar_idea(idea)  # repetida o no se pudo usar
        return None
    return None


def hay_idea_fija(turno, fecha):
    return any(idea_fija(l, turno, fecha) for l in _leer_ideas())


def quitar_idea(idea):
    archivo = RAIZ / "ideas.txt"
    lineas = archivo.read_text(encoding="utf-8").splitlines()
    if idea in lineas:
        lineas.remove(idea)
        archivo.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def hacer_frase(config, hist, momento):
    idea = tomar_idea(config, hist)
    if idea:
        return idea
    banco = leer_json("contenido/frases.json")
    temas = temas_de_temporada(momento)
    import ia
    if ia.disponible(config) and random.random() < config.get("probabilidad_frase_ia", 0.5):
        tema = random.choice(temas)
        recientes = [h["texto"] for h in hist if h["tipo"] == "frase"] + banco.get(tema, [])[:10]
        for _ in range(3):
            texto = ia.frase(config, tema, recientes)
            if texto and not H.ya_usada(texto, hist):
                return {"tipo": "frase", "texto": texto, "origen": "ia", "tema": tema}
    usadas = H.usadas(hist)
    random.shuffle(temas)
    for tema in temas + list(banco):
        if tema in TEMPORADA and tema not in temas:
            continue
        libres = [f for f in banco.get(tema, []) if H.normalizar(f) not in usadas]
        if libres:
            return {"tipo": "frase", "texto": random.choice(libres), "origen": "banco", "tema": tema}
    return None


def hacer_historia(tipo, hist, titulo=None):
    usadas = H.usadas(hist)
    mes = datetime.now(ZoneInfo("America/Bogota")).month
    libres = [x for x in leer_json("contenido/historias.json").get(tipo, [])
              if H.normalizar(x["texto"]) not in usadas and (titulo is None or x["titulo"] == titulo)
              and (titulo is not None or not x.get("meses") or mes in x["meses"])]
    if not libres:
        return None
    de_temporada = [x for x in libres if x.get("meses")]
    x = random.choice(de_temporada if de_temporada and random.random() < 0.6 else libres)
    return {"tipo": tipo, "titulo": x["titulo"], "texto": x["texto"], "detalle": x.get("detalle", ""),
            "origen": "banco"}


def hacer_clima(config, hist, plantilla_fija=None):
    import clima
    import ia
    c = config["ciudad"]
    datos = clima.obtener(c["lat"], c["lon"], config["zona_horaria"])
    sub = f"{c['nombre']} · mín {datos['min']}° · máx {datos['max']}° · lluvia {datos['prob']}%"
    if plantilla_fija:
        return {"tipo": "clima", "texto": plantilla_fija.format(**datos), "subtitulo": sub, "datos": datos,
                "plantilla": plantilla_fija, "origen": "programada"}
    if ia.disponible(config):
        texto = ia.clima(config, datos, c["nombre"])
        if texto and not H.ya_usada(texto, hist):
            return {"tipo": "clima", "texto": texto, "subtitulo": sub, "datos": datos, "origen": "ia"}
    plantillas = leer_json("contenido/clima.json").get(datos["categoria"], [])
    usadas = H.usadas(hist)
    reservadas = {v.get("plantilla") for v in config.get("programadas", {}).values()}
    libres = [p for p in plantillas if H.normalizar(p.format(**datos)) not in usadas
              and not any(h.get("plantilla") == p for h in hist) and p not in reservadas]
    if not libres:
        return None
    p = random.choice(libres)
    return {"tipo": "clima", "texto": p.format(**datos), "subtitulo": sub, "datos": datos,
            "plantilla": p, "origen": "banco"}


def hacer_noticia(config, hist):
    import ia
    import noticias
    if not ia.disponible(config):
        return None  # sin IA no hay comentario gracioso seguro: se publica otra cosa
    titulares_usados = {h.get("titular") for h in hist}
    for n in noticias.buscar():
        if n["titulo"] in titulares_usados:
            continue
        texto = ia.noticia(config, n["titulo"])
        if texto and not H.ya_usada(texto, hist):
            return {"tipo": "noticia", "texto": texto, "subtitulo": n["titulo"], "titular": n["titulo"],
                    "fuente": n["fuente"], "origen": "ia"}
    return None


def crear_contenido(tipo, config, hist, momento):
    try:
        if tipo == "frase":
            return hacer_frase(config, hist, momento)
        if tipo == "clima":
            return hacer_clima(config, hist)
        if tipo == "noticia":
            return hacer_noticia(config, hist)
        return hacer_historia(tipo, hist)
    except Exception as e:  # si falla el clima o las noticias, se publica otra cosa
        print(f"[aviso] no se pudo crear '{tipo}': {e}")
        return None


def elegir_contenido(opciones, config, hist, momento):
    opciones = list(opciones)
    random.shuffle(opciones)
    respaldo = ["frase"]  # solo humor y sin temperatura (Mateo, 2 y 5 de diciembre)
    for tipo in opciones + [t for t in respaldo if t not in opciones]:
        pub = crear_contenido(tipo, config, hist, momento)
        if pub:
            return pub
    return None


def texto_publicacion(pub, config):
    """Texto que acompaña la imagen. No repite lo que ya dice la imagen: agrega un comentario y una pregunta."""
    tipo = pub["tipo"]
    if pub.get("hashtags"):
        tags = pub["hashtags"]
    else:
        del_tipo = config["hashtags_tipo"].get(tipo, [])
        variados = config.get("hashtags_variados", [])
        tags = (config.get("hashtags_fijos", []) + random.sample(del_tipo, min(3, len(del_tipo)))
                + random.sample(variados, min(config.get("cantidad_hashtags_variados", 5), len(variados))))
    if tipo == "frase":
        cuerpo = f"{random.choice(COMENTARIOS)}\n\n{random.choice(LLAMADOS)}"
    elif tipo == "clima":
        d = pub["datos"]
        cuerpo = (f"🌡️ Hoy en {config['ciudad']['nombre']}: mínima {d['min']}°, máxima {d['max']}°, "
                  f"probabilidad de lluvia {d['prob']}%.\n\n¿Cómo está el clima por su barrio? 👇")
    elif tipo == "noticia":
        cuerpo = f"📰 {pub['titular']}" + (f" (Fuente: {pub['fuente']})" if pub.get("fuente") else "")
        cuerpo += "\n\n¿Usted qué opina? 👇"
    else:
        emoji = {"curiosidad": "🤓", "leyenda": "👻", "barrio": "🏘️", "pueblo": "⛰️"}.get(tipo, "")
        cuerpo = f"{emoji} {pub['titulo']}"
        if pub.get("detalle"):
            cuerpo += f"\n\n{pub['detalle']}"
        if tipo == "leyenda":
            cuerpo += "\n\nCada abuelo la cuenta a su manera. ¿Cómo se la contaron a usted? 👇"
        elif tipo in ("barrio", "pueblo"):
            cuerpo += "\n\n¿Conoce o vive por allá? Cuéntenos 👇"
        else:
            cuerpo += "\n\n¿Lo sabía? Cuéntenos en los comentarios 👇"
    return f"{cuerpo}\n\n{' '.join(tags)}"


# ---------------------------------------------------------------- publicar

def git(*args):
    subprocess.run(["git", *args], cwd=RAIZ, check=True)


def subir_a_github(rutas, mensaje):
    git("add", *[str(r) for r in rutas])
    git("commit", "-m", mensaje)
    for intento in range(4):
        try:
            git("pull", "--rebase", "--autostash", "--quiet")
            git("push", "--quiet")
            return
        except subprocess.CalledProcessError:
            time.sleep(5 * (intento + 1))
    raise RuntimeError("No se pudo subir la imagen a GitHub")


def url_publica(ruta):
    import requests
    repo = os.environ["GITHUB_REPOSITORY"]
    rama = os.environ.get("GITHUB_REF_NAME", "main")
    url = f"https://raw.githubusercontent.com/{repo}/{rama}/{ruta.relative_to(RAIZ).as_posix()}"
    for _ in range(12):
        if requests.head(url, timeout=20).status_code == 200:
            return url
        time.sleep(5)
    raise RuntimeError(f"La imagen no quedó pública: {url}")


PALABRAS_DICIEMBRE = ["diciembre", "navidad", "novena", "natilla", "bunuelo", "pesebre", "alumbrado",
                      "aguinaldo", "polvora", "arbolito", "parranda", "regalo", "aguardiente",
                      "el 7", "velitas", "24", "31", "ano nuevo", "fin de ano"]


def va_con_musica(pub, config):
    """Frases de diciembre salen como Reel con música (si está activado en config.json)."""
    if not config.get("reels_diciembre") or pub["tipo"] != "frase":
        return False
    if pub.get("tema") == "diciembre":
        return True
    t = " " + H.normalizar(pub["texto"]) + " "
    return any(f" {p} " in t or (len(p) > 4 and p in t) for p in PALABRAS_DICIEMBRE)


def publicar_reel(config, pub, ruta_post, caption):
    """Crea el video con música decembrina y lo publica como Reel. Devuelve los ids (vacío si falla)."""
    import meta
    from video import crear_reel
    ids = {}
    try:
        ruta_mp4 = Path(tempfile.gettempdir()) / (ruta_post.stem + ".mp4")
        crear_reel(ruta_post, config, ruta_mp4)
    except Exception as e:
        print(f"[error] no se pudo hacer el video: {e}")
        return ids
    for red, funcion, activa in (("instagram", meta.instagram_reel, meta.credenciales()["instagram"]),
                                 ("facebook", meta.facebook_reel, meta.credenciales()["pagina"])):
        if activa and config["publicar_en"].get(red):
            try:
                ids[red] = funcion(config, ruta_mp4, caption)
            except Exception as e:
                print(f"[error] reel en {red}: {e}")
    return ids


def publicar_historia(config, ruta_post):
    """Sube la versión en historia de una publicación. Si falla, no afecta la publicación normal."""
    import meta
    from imagen import crear_historia
    ruta = ruta_post.with_name(ruta_post.stem + "_historia.jpg")
    crear_historia(ruta_post, config, ruta)
    subir_a_github([ruta], f"Historia {ruta_post.stem}")
    url = url_publica(ruta)
    ids = {}
    for red, funcion, activa in (("instagram", meta.instagram_historia, meta.credenciales()["instagram"]),
                                 ("facebook", meta.facebook_historia, meta.credenciales()["pagina"])):
        if activa and config["publicar_en"].get(red):
            try:
                ids[red] = funcion(config, url)
            except Exception as e:
                print(f"[error] historia en {red}: {e}")
    print("Historia publicada:", ids)
    return ids


def rutas_carrusel(pub, ruta):
    if not pub.get("textos"):
        return [ruta]
    return [ruta.with_name(f"{ruta.stem}_{i + 1}.jpg") for i in range(len(pub["textos"]))]


def publicar_carrusel(config, pub, momento, turno, caption, hist):
    """Varias fotos en una sola publicación (carrusel en Instagram, varias fotos en Facebook)."""
    import meta
    from imagen import crear_imagen
    base = RAIZ / "publicadas" / f"{momento:%Y-%m}" / f"{momento:%Y%m%d_%H%M%S}_carrusel.jpg"
    rutas = rutas_carrusel(pub, base)
    for texto, r in zip(pub["textos"], rutas):
        crear_imagen({**pub, "texto": texto}, config, r)
    subir_a_github(rutas, f"Imágenes carrusel {momento:%Y-%m-%d %H:%M}")
    urls = [url_publica(r) for r in rutas]

    ids, errores = {}, []
    if config["publicar_en"].get("instagram") and meta.credenciales()["instagram"]:
        try:
            ids["instagram"] = meta.instagram_carrusel(config, urls, caption)
        except Exception as e:
            errores.append(f"Instagram: {e}")
    if config["publicar_en"].get("facebook") and meta.credenciales()["pagina"]:
        try:
            ids["facebook"] = meta.facebook_varias(config, urls, caption)
        except Exception as e:
            errores.append(f"Facebook: {e}")

    if ids:
        registro = dict(pub, clave=H.normalizar(pub["texto"]), fecha=momento.strftime("%Y-%m-%d"),
                        hora=momento.strftime("%H:%M"), turno=turno, imagen=str(rutas[0].relative_to(RAIZ)),
                        imagenes=[str(r.relative_to(RAIZ)) for r in rutas], ids=ids)
        hist.append(registro)
        H.guardar(hist)
        print("Carrusel publicado:", ids)
        if pub.get("idea"):
            quitar_idea(pub["idea"])
        if config.get("publicar_historias", True):
            registro["historia"] = []
            for r in rutas:
                try:
                    registro["historia"].append(publicar_historia(config, r))
                except Exception as e:
                    print(f"[error] historia: {e}")
            H.guardar(hist)
    for e in errores:
        print("[error]", e)
    if errores and not ids:
        raise SystemExit("No se pudo publicar en ninguna red.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--revisar", action="store_true")
    ap.add_argument("--tipo", choices=TIPOS + ["historia"])
    ap.add_argument("--prueba", action="store_true")
    args = ap.parse_args()

    config = leer_json("config.json")
    hist = H.cargar()
    momento = ahora(config)
    turno = turno_pendiente(config, hist, momento)

    if args.revisar:
        toca = "si" if (turno or args.tipo) else "no"
        print(toca)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"toca={toca}\n")
        return

    if args.tipo == "historia":  # solo la historia de la última publicación
        import meta  # noqa: F811
        ultima = next((h for h in reversed(hist) if h.get("imagen")), None)
        if ultima and meta.configurado():
            ids = publicar_historia(config, RAIZ / ultima["imagen"])
            ultima["historia"] = ids
            H.guardar(hist)
        return

    if args.tipo:
        opciones, turno = [args.tipo], turno or f"manual-{momento:%H%M}"
    elif turno:
        opciones = horarios_del_dia(config, momento.strftime("%Y-%m-%d"))[turno]
        if hay_idea_fija(turno, momento.strftime("%Y-%m-%d")):
            opciones = ["frase"]
    elif args.prueba:
        opciones, turno = TIPOS, "prueba"
    else:
        print(f"{momento:%Y-%m-%d %H:%M}: no toca publicar ahora.")
        return

    import meta
    if args.prueba or not meta.configurado():
        os.environ["PARCE_PRUEBA"] = "1"
    os.environ["PARCE_TURNO"] = str(turno)
    os.environ["PARCE_FECHA"] = momento.strftime("%Y-%m-%d")
    if not os.environ.get("PARCE_PRUEBA"):
        limpiar_ideas_vencidas(momento.strftime("%Y-%m-%d"))

    programada = config.get("programadas", {}).get(f"{momento:%Y-%m-%d} {turno}")
    pub = None
    if programada:  # contenido escogido para un día y hora exactos
        try:
            if programada["tipo"] == "clima":
                pub = hacer_clima(config, hist, programada.get("plantilla"))
            elif programada["tipo"] == "frase":
                opciones = ["frase"]
            else:
                pub = hacer_historia(programada["tipo"], hist, programada.get("titulo"))
        except Exception as e:
            print(f"[aviso] no se pudo hacer la programada: {e}")
    pub = pub or elegir_contenido(opciones, config, hist, momento)
    if not pub:
        raise SystemExit("Se acabó el contenido sin repetir. Agregue frases o active la IA.")
    caption = texto_publicacion(pub, config)
    print(f"--- {pub['tipo']} ({pub['origen']}) ---\n{caption}\n")

    from imagen import crear_imagen

    if args.prueba or not meta.configurado():
        ruta = RAIZ / "vista_previa" / f"{momento:%Y%m%d_%H%M%S}_{pub['tipo']}.jpg"
        for i, r in enumerate(rutas_carrusel(pub, ruta)):
            crear_imagen({**pub, "texto": pub["textos"][i]} if pub.get("textos") else pub, config, r)
            print(f"Vista previa (no se publicó): {r}")
        return

    if pub.get("textos"):
        publicar_carrusel(config, pub, momento, turno, caption, hist)
        return

    ruta = RAIZ / "publicadas" / f"{momento:%Y-%m}" / f"{momento:%Y%m%d_%H%M%S}_{pub['tipo']}.jpg"
    crear_imagen(pub, config, ruta)
    subir_a_github([ruta], f"Imagen {pub['tipo']} {momento:%Y-%m-%d %H:%M}")
    url = url_publica(ruta)

    ids, errores = {}, []
    if va_con_musica(pub, config):
        ids = publicar_reel(config, pub, ruta, caption)
        if ids:
            pub["reel"] = True
    if "instagram" not in ids and config["publicar_en"].get("instagram") and meta.credenciales()["instagram"]:
        try:
            ids["instagram"] = meta.instagram(config, url, caption)
        except Exception as e:
            errores.append(f"Instagram: {e}")
    if "facebook" not in ids and config["publicar_en"].get("facebook") and meta.credenciales()["pagina"]:
        try:
            ids["facebook"] = meta.facebook(config, url, caption)
        except Exception as e:
            errores.append(f"Facebook: {e}")

    if ids:
        registro = {k: v for k, v in pub.items() if k not in ("detalle",)}
        registro.update(clave=H.normalizar(pub["texto"]), fecha=momento.strftime("%Y-%m-%d"),
                        hora=momento.strftime("%H:%M"), turno=turno, imagen=str(ruta.relative_to(RAIZ)), ids=ids)
        hist.append(registro)
        H.guardar(hist)
        print("Publicado:", ids)
        if pub.get("idea"):
            quitar_idea(pub["idea"])
        if config.get("publicar_historias", True):
            try:
                registro["historia"] = publicar_historia(config, ruta)
                H.guardar(hist)
            except Exception as e:
                print(f"[error] historia: {e}")
    for e in errores:
        print("[error]", e)
    if errores and not ids:
        raise SystemExit("No se pudo publicar en ninguna red.")


if __name__ == "__main__":
    main()
