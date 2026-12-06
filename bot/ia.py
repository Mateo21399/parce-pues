"""Textos nuevos con Claude (opcional: solo si existe ANTHROPIC_API_KEY)."""
import os

ESTILO = """Escribes para "Parce Pues", una página de Instagram y Facebook de humor paisa (Medellín, Antioquia, Colombia).
Voz: joven, cálida, de barrio, con expresiones paisas naturales (parce, mijo, ome, pues, qué más pues, berraco, jartera, tinto, arepa, loma), sin exagerar.
Temas: vida diaria, familia, mamá y abuela, amor y tusa, trabajo, el Metro, las lomas, la comida, las temporadas (diciembre, enero, ferias).
Reglas obligatorias:
- 100% original; nunca copies frases de otras páginas ni chistes conocidos.
- Corto: máximo 150 caracteres.
- Nunca digas la temperatura, los grados ni el pronóstico del día.
- Nada de muletillas gastadas como "mucho visaje", "del barrio pa'l mundo" o "así o más paisa".
- Nada sexual, ni violencia, drogas, alcohol en exceso, odio, groserías fuertes, política, religión de forma burlona ni burlas a grupos de personas.
- Nada que se burle de tragedias, víctimas, enfermedades o desgracias.
- Responde solo con el texto final, sin comillas, sin explicaciones y sin emojis."""


def disponible(config):
    return bool(config.get("usar_ia")) and bool(os.environ.get("ANTHROPIC_API_KEY"))


def _pedir(config, instruccion):
    import anthropic

    client = anthropic.Anthropic()
    params = dict(
        model=config.get("modelo_ia", "claude-opus-5-5"),
        max_tokens=2000,
        system=ESTILO,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": instruccion}],
    )
    try:
        # si el modelo rechaza la petición, la API la reintenta con otro modelo
        r = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **params)
    except (TypeError, anthropic.BadRequestError):
        r = client.messages.create(**params)
    if r.stop_reason == "refusal":
        return None
    texto = "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()
    texto = texto.strip('"“”').strip()
    if not texto or texto.upper().startswith("SALTAR") or len(texto) > 220:
        return None
    return texto


def frase(config, tema, evitar):
    ejemplos = "\n".join(f"- {e}" for e in evitar[-25:])
    return _pedir(config, (
        f"Escribe UNA frase nueva y graciosa sobre: {tema}.\n"
        f"Debe ser distinta en idea y en palabras a estas que ya publicamos:\n{ejemplos}"
    ))


def desde_idea(config, idea):
    return _pedir(config, (
        f"Nuestro dueño sugirió esta idea para una publicación: \"{idea}\".\n"
        "Conviértela en UNA frase corta y graciosa con el estilo de la página. "
        "Si la idea rompe alguna regla, responde exactamente SALTAR."
    ))


def clima(config, datos, ciudad):
    return _pedir(config, (
        f"Datos del clima de hoy en {ciudad}: temperatura ahora {datos['actual']}°C, "
        f"mínima {datos['min']}°C, máxima {datos['max']}°C, probabilidad de lluvia {datos['prob']}%. "
        "Escribe UNA frase graciosa para la mañana sobre el clima de hoy, que use alguno de estos datos."
    ))


def noticia(config, titular):
    return _pedir(config, (
        f"Titular de noticia de hoy: \"{titular}\".\n"
        "Escribe UN comentario corto, gracioso y respetuoso al respecto, como lo diría un paisa. "
        "No inventes datos que no estén en el titular. Si la noticia es triste, polémica, de política, "
        "de violencia, salud o involucra víctimas, responde exactamente SALTAR."
    ))
