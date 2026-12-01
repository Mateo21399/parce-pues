# Parce Pues 🤠 — página automática de humor paisa

Este programa crea y publica solo, en Instagram y Facebook:

- **Frases** cortas de humor paisa (vida diaria, familia, amor, diciembre, el Metro, las lomas).
- **Curiosidades**, **leyendas de Antioquia**, **historias de barrios** de Medellín y **pueblos** antioqueños.
- **El clima del día** con humor (datos reales de Open-Meteo, gratis).
- **Noticias ligeras** del día con un comentario gracioso (solo si se activa la IA; nunca tragedias, violencia ni política).

Nunca repite: todo lo publicado queda anotado en `historial.json`.

**Horario:** 6 publicaciones al día, a las 7 a. m., 10 a. m., 1 p. m., 4 p. m., 7 p. m. y 9 p. m. (hora Colombia). Cada publicación sale también como **historia** en Instagram y Facebook.

**Diciembre:** el programa sabe qué fecha es. En diciembre saca más frases decembrinas, y en las fechas especiales usa frases de esa fecha: velitas (5 al 8), novenas (16 al 24), Nochebuena y Navidad (23 al 25), Día de los Inocentes (28) y fin de año (29 al 1 de enero). En el turno de la 1 p. m. salen curiosidades de diciembre (la novena, los aguinaldos, las doce uvas...).

**Lo único que usted hace:** borrar desde la app lo que no le guste, y escribir ideas en `ideas.txt`. El programa las usa primero.

---

## Puesta en marcha (una sola vez)

### 1. Instagram y Facebook
1. Cree la **página de Facebook** "Parce Pues" y la cuenta de **Instagram** @parcepues (logo y portada en la carpeta `marca/`).
2. En Instagram: **Configuración → Tipo de cuenta y herramientas → Cambiar a cuenta profesional** (elija *Creador* o *Empresa*).
3. Vincule Instagram a la página: en Facebook, entre a la página → **Configuración → Cuentas vinculadas → Instagram → Conectar**.

### 2. Permiso para publicar (token de Meta)
1. Entre a **developers.facebook.com** con su Facebook y regístrese como desarrollador (es gratis).
2. **Mis apps → Crear app**. Póngale de nombre "Parce Pues Bot". Si le pregunta el tipo, elija **Empresa** (o el caso de uso para administrar páginas / Instagram).
3. Abra **Herramientas → Explorador de la API Graph**. Arriba a la derecha elija su app y pulse **Generar token de acceso**. Marque estos permisos:
   `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `business_management`.
4. Copie ese token y péguelo en **Herramientas → Depurador de tokens de acceso** → **Depurar** → botón **Extender token de acceso** (abajo). Copie el token largo que aparece.
5. Vuelva al Explorador, pegue el token largo y consulte: `me/accounts`. En la respuesta copie:
   - `access_token` de la página Parce Pues → este es **META_TOKEN** (no se vence).
   - `id` de la página → este es **FB_PAGE_ID**.
6. Consulte `SU_FB_PAGE_ID?fields=instagram_business_account` y copie el `id` → este es **IG_USER_ID**.

### 3. GitHub (donde corre el programa gratis)
1. Cree una cuenta en **github.com** y un repositorio **público** llamado `parce-pues` con estos archivos.
2. En el repositorio: **Settings → Secrets and variables → Actions → New repository secret**. Cree:
   - `META_TOKEN`
   - `FB_PAGE_ID`
   - `IG_USER_ID`
   - `ANTHROPIC_API_KEY` *(opcional: activa frases nuevas inventadas por IA y las noticias con humor. Se saca en console.anthropic.com; cuesta aprox. 1 a 3 dólares al mes con 6 publicaciones diarias.)*
3. Pestaña **Actions** → si pregunta, pulse **Enable workflows**.
4. Para probar: **Actions → Publicar en Parce Pues → Run workflow**, escriba `frase` y pulse el botón verde. En un minuto debe aparecer en Instagram y Facebook.

Desde ahí, GitHub revisa cada hora y publica solo cuando toca. Es gratis para repositorios públicos.

---

## Para el día a día

Todos los cambios se hacen en GitHub, desde el celular o el PC: abra el archivo, toque el lápiz ✏️, cambie y toque **Commit changes** (botón verde). Si no toca ese botón, el cambio no queda guardado.

| Quiero... | Haga esto |
|---|---|
| Borrar una publicación | Bórrela en Instagram/Facebook. No se vuelve a publicar. |
| Sugerir una frase | En `ideas.txt`, escriba la frase en una línea nueva. Sale en el próximo turno de frase. |
| Fijar una frase a una hora (cualquier día) | `@10 su frase` → sale a las 10 a. m. |
| Fijar una frase a un día y hora exactos | `@2026-12-24 19 su frase` → sale el 24 de diciembre a las 7 p. m. Si ese día pasa, se borra sola. |
| Ponerle hashtags propios | Al final de la línea: `su frase \|\| #Tag1 #Tag2` |
| Publicar más o menos veces todos los días | En `config.json`, en `horarios`, agregue o quite horas. |
| Agregar o quitar una hora **solo un día** | En `config.json`, en `extras_por_fecha`: `"2026-12-24": {"agregar": {"23": ["frase"]}, "quitar": ["10"]}`. Al día siguiente vuelve solo el horario normal. |
| Publicar algo ya mismo | Actions → **Publicar en Parce Pues** → Run workflow → escriba el tipo (frase, curiosidad, leyenda...). |
| Pausar la página | Actions → **Reloj de Parce Pues** → `...` → **Disable workflow**, y lo mismo en **Publicar en Parce Pues**. Para volver: **Enable workflow** en los dos y luego Run workflow en el Reloj. |

## Cómo se mantiene en hora (el "Reloj")
GitHub tiene un horario automático, pero a veces se retrasa o no arranca. Por eso hay un **Reloj** (pestaña Actions → *Reloj de Parce Pues*) que espera hasta la próxima hora de publicación, dispara la publicación y se vuelve a lanzar solo. Siempre debe haber un Reloj en amarillo (corriendo). Además, el horario de GitHub revisa cada hora y revive el Reloj cada 6 horas por si se cae. Nunca sale una publicación repetida: si un turno ya salió, el programa no lo vuelve a sacar.

**Si un día no salen publicaciones:** Actions → *Reloj de Parce Pues* → **Run workflow**. Con eso arranca de nuevo.

## Cosas que solo usted puede hacer
- **No cambiar la contraseña de Facebook sin avisar** ni quitar la app "Parce pues bot" de su cuenta: eso invalida el permiso para publicar (el secreto `META_TOKEN`). Si pasa, hay que sacar un token nuevo con el paso 2 de arriba y pegarlo en GitHub → Settings → Secrets → `META_TOKEN`.
- **Música en los Reels:** la música famosa de Instagram solo se puede poner desde la app. Los Reels se los preparamos sin música y usted los sube.
- **Frases infinitas (opcional):** si crea la clave `ANTHROPIC_API_KEY` (paso 3), el programa inventa frases nuevas y comenta noticias. Sin la clave usa el banco de frases, que alcanza para todo diciembre y enero.
- Revisar de vez en cuando el correo de GitHub por si avisa de algún error.

## Reglas de contenido (para no tener problemas con Instagram)
Nada sexual, violento, de drogas, odio, política ni burlas a víctimas o tragedias. Las noticias pasan por un filtro de palabras prohibidas y la IA tiene orden de saltar cualquier noticia triste o polémica.

## Archivos
- `bot/` el programa · `contenido/` bancos de frases, historias y clima · `marca/` logo y portada
- `publicadas/` las imágenes ya publicadas · `historial.json` registro para no repetir
- Fuente tipográfica: Fredoka (licencia libre SIL OFL).
