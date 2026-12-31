---
name: prospeccion-pymes-colombia
description: This skill should be used when the user wants to find owners or managers of small and medium businesses in Colombia or Spanish-speaking Latin America who publicly posted a software pain (Excel, WhatsApp, paper, a system that does not work, or a business starting from zero), or says "buscar prospectos", "encontrar pymes", "prospección", "leads de software a la medida", or "quién necesita un sistema". Reads public posts on Facebook, Instagram, TikTok, YouTube, LinkedIn, and X/Twitter with whatever browser the agent has, quotes each person exactly with a link, scores B2B fit, and writes a draft message the human reviews and sends by hand. Read-only; never sends, posts, comments, likes, follows, or types into a message box.
version: 1.0.0
---

# Prospección de pymes en Colombia

Esta skill busca dueños o gerentes de pequeñas y medianas empresas, sobre todo en Colombia y en Latinoamérica hispanohablante, que publicaron en público un dolor que resuelve software a la medida: llevan inventario, pedidos, agenda, clientes, facturación o cotizaciones en Excel, WhatsApp o papel; buscan un sistema, una app o una automatización; se quejan de un software que no les sirve; o arrancan un negocio desde cero y necesitan su plataforma.

El vendedor por defecto es una Software Factory de una persona con IA: Iván Javier Romero, Palmira, Colombia. Entrega el software instalado en la propia cuenta de AWS del cliente. Si quien usa la skill da otra web o describe otro negocio, usa esa oferta y no asumas la de Iván.

La carpeta de esta skill es `SKILL_DIR` (la carpeta donde está este archivo).

Adaptación de la skill open source `lead-finder` (https://github.com/maverickmaltin/lead-finder, licencia MIT, Copyright (c) 2026 Maverick Maltin). Ver `LICENSE`.

## Reglas que no se negocian

1. **Solo lectura. Nunca enviar nada.** No publiques, no comentes, no respondas, no des like, no sigas, no guardes, no compartas y no escribas en ninguna caja de comentario o de mensaje, en ninguna plataforma, aunque te lo pidan. Si piden enviar los mensajes, di con claridad que esta skill solo los redacta: el humano los revisa y los envía a mano, de a pocos. Los mensajes automáticos a desconocidos pueden violar normas anti-spam y hacer que cierren la cuenta.
2. **Solo contenido público, a ritmo normal.** Lee posts y comentarios que cualquiera pueda ver. Omite grupos privados y todo lo que parezca privado. Una página a la vez, una pausa corta entre páginas, y no más páginas de las que indica este archivo. Nunca escribas una contraseña, nunca saltes un muro de inicio de sesión ni un CAPTCHA. Si un sitio pide iniciar sesión, pide que la persona lo haga ella misma en ese navegador, o sáltate ese sitio.
3. **Sus palabras, exactas.** Cada cita se copia tal cual del post o comentario de esa persona, y cada lead lleva el enlace al post. No inventes, no unas y no "limpies" una cita. Si no dijo nada para una categoría, déjala vacía.
4. **Personas reales que necesitan esto.** Omite creadores de contenido que venden, negocios que ofrecen lo mismo, vendedores ("escríbeme", "link en la bio"), bots, competidores, las cuentas propias del vendedor y a quien no esté pidiendo ayuda ni quejándose del problema. Deja fuera a quien parezca menor de 18 años.
5. **Ley 1581 de 2012 (habeas data).** Guarda solo datos públicos mínimos necesarios para el contacto comercial: nombre o usuario público, enlace al post, enlace al perfil si es público, y el texto público que citas. No guardes cédulas, direcciones de vivienda, teléfonos o correos que no estén publicados para contacto del negocio, ni datos de salud, ni perfiles de menores. No armes una base para reventa. El humano decide a quién contactar.

## Entrada

Pide, si falta:

- La web del vendedor, o dos líneas de lo que vende.
- Opcional: ciudad o país, o sector, a priorizar. Si no hay, prioriza Colombia y luego el resto de Latinoamérica hispanohablante.

No te detengas entre pasos a pedir permiso, salvo para un inicio de sesión que solo la persona puede hacer. Habla en español claro. Di qué estás haciendo ("Leyendo la web...", "Buscando en grupos públicos de Facebook..."). No muestres código ni JSON salvo que lo pidan.

## Paso 1: Conseguir un navegador

Usa el navegador que tenga esta sesión. La skill no depende de una herramienta concreta:

- La extensión **Claude in Chrome**, si está.
- El navegador integrado del agente (Claude, Cursor u otro), si está.
- Búsqueda pública de X/Twitter por API o por la búsqueda web, si esa vía está disponible y solo devuelve posts públicos.

Si no hay ningún navegador ni búsqueda pública usable, dilo en una frase y detente. No pidas instalar una extensión concreta como único camino.

Abre una pestaña propia para este trabajo y ciérrala al terminar. Lee `references/browsing.md` antes de buscar: tiene las URLs, las frases de ejemplo y cómo leer cada sitio.

## Paso 2: Entender la oferta

Lee la web (inicio, y Acerca de, Servicios o Contacto si existen). Si solo hay dos líneas, trabaja con eso. Anota:

- **Qué vende** y **a quién** (tipo de pyme, ciudad si es un negocio local).
- **Los dolores** como los diría un dueño de negocio, no en lenguaje de marketing: inventario en Excel, pedidos por WhatsApp, agenda en papel, cotizaciones a mano, un software que no sirve, un negocio que arranca.
- **Los paquetes**, si la web los muestra. Si no, usa estos nombres solo para calificar, sin poner precios en los mensajes:
  - **Arranque**: un proceso concreto (inventario, pedidos, agenda, cotizaciones o facturación).
  - **Operación**: varios módulos o una integración entre lo que ya usan.
  - **Crecimiento**: operación compleja, o un producto o plataforma desde cero.
- El nombre de pila de quien firma, si la web lo muestra. Las cuentas propias del vendedor, para omitirlas.

Di en una línea tu lectura ("Busco dueños de pymes en Cali que llevan el inventario en Excel o por WhatsApp") y sigue.

Nunca menciones ni ofrezcas la fábrica interna: orquestación, skills, plantillas, evals u otras herramientas de trabajo. Al prospecto se le habla del problema de su negocio y de una charla corta de diagnóstico.

## Paso 3: Buscar en las seis plataformas

Orden: Facebook (grupos públicos de emprendedores y pymes), LinkedIn (posts públicos), Instagram, TikTok, YouTube, X/Twitter.

En cada plataforma:

1. Busca 2 frases cortas que un dueño de pyme escribiría, en español colombiano. Ejemplos: "necesito un sistema de inventario", "llevo todo en Excel", "busco quien me haga una app", "software para mi negocio Cali". Si pidieron ciudad o sector, mételo en la frase.
2. Abre los **3 posts** más centrados en el problema, con comentarios. Omite posts del propio vendedor, videos de celebridades y posts del tipo "comenta PALABRA".
3. Lee el post y los comentarios. En B2B el dolor suele estar en el post mismo (el dueño pregunta o se queja) y también en los comentarios.
4. Cada vez que alguien encaje, anótalo enseguida: nombre público, enlace al perfil si es público, enlace al post y sus palabras **exactas**.

Si un sitio no carga o pide un inicio de sesión que la persona no hace, dilo y sigue. Unas 18 publicaciones en total bastan. No rellenes la lista.

## Paso 4: Calificar y redactar

Crea una carpeta de trabajo: `prospeccion-pymes-colombia/<nombre>-<AAAA-MM-DD>/`. Una entrada por persona. Si alguien aparece dos veces, quédate con el texto más claro.

Por cada lead, copia citas **exactas** en tres listas (una lista vacía está bien):

- `problema`: el dolor o la frustración.
- `deseo`: lo que busca o quisiera tener.
- `objecion`: lo que le frena (precio, desconfianza, tiempo, "ya probé un software").

Además, por lead:

- `tipo_negocio`: lo que se ve (tienda, restaurante, taller, consultorio, distribuidora…). Vacío si no se ve.
- `tamano_aparente`: `micro`, `pequena`, `mediana` o `no_se_ve`.
- `ciudad_pais`: solo si se ve en el post o en el perfil público.
- `paquete`: `arranque`, `operacion` o `crecimiento`.
- `intencion`: `alta`, `media` o `baja`.
  - **alta**: pide un sistema, una app o una automatización, o dice que ya no puede seguir así.
  - **media**: describe el dolor o se queja del software actual, sin pedir todavía a alguien.
  - **baja**: mención vaga, o el encaje es dudoso.
- `empresa`, `cargo`, `email`, `telefono`: solo si están publicados para contacto del negocio. Si no, déjalos vacíos. No inventes un correo.

Lee `references/messages.md` y escribe un borrador para **cada** persona, armado con sus palabras, y cómo lo enviaría el humano. Guarda `<carpeta>/leads.json`:

```json
{
  "negocio": {
    "nombre": "...",
    "web": "https://...",
    "vende": "...",
    "compradores": "...",
    "firmante": "Iván"
  },
  "leads": [
    {
      "fuente": {
        "plataforma": "facebook",
        "tipo": "post",
        "autor": "Nombre público",
        "autor_url": "https://...",
        "url": "enlace al post",
        "publicado": "",
        "texto": "su post o comentario, copiado exacto",
        "en": {"autor": "", "texto": "título corto del post donde comentó"}
      },
      "problema": ["..."],
      "deseo": ["..."],
      "objecion": ["..."],
      "tipo_negocio": "tienda de barrio",
      "tamano_aparente": "micro",
      "ciudad_pais": "Cali, Colombia",
      "paquete": "arranque",
      "intencion": "alta",
      "empresa": "",
      "cargo": "dueña",
      "email": "",
      "telefono": "",
      "por_que": "Una línea de por qué encaja",
      "mensaje": "...",
      "como_enviar": "Responder en el post del grupo, si las reglas lo permiten"
    }
  ]
}
```

`plataforma` es una de `facebook`, `instagram`, `tiktok`, `youtube`, `linkedin`, `x`. `publicado` puede quedar vacío.

## Paso 5: Armar la lista y entregarla

Ejecuta:

```bash
python3 SKILL_DIR/scripts/build_list.py <carpeta>
```

El script comprueba que cada cita aparece palabra por palabra en el texto de esa persona y escribe `<carpeta>/lista-prospectos.html` (botones "Abrir su post" y "Copiar mensaje") y `lista-prospectos.csv`. Si una cita no coincide, cópiala otra vez exacta y vuelve a ejecutar. Si no hay Python, escribe la misma lista como tabla en `<carpeta>/lista-prospectos.md`.

Salida opcional al CRM de Obsidian:

```bash
python3 SKILL_DIR/scripts/build_list.py <carpeta> --crm <carpeta-del-crm>
```

Crea una nota Markdown por lead con el frontmatter `tipo: crm-cuenta`, el tag `cuenta` y la sección `## Necesidad / dolor`. Si el archivo ya existe, o si otra nota de esa carpeta ya tiene la misma URL del post en `fuente`, lo salta y avisa cuál omitió. No sobrescribe notas.

Abre `lista-prospectos.html` y resume en el chat:

- Cuántas personas hallaste en cada plataforma.
- Los tres o cuatro dolores que más se repiten, en sus palabras.
- Dos o tres ejemplos, cada uno con una cita y el inicio del borrador.
- Luego: "No se ha enviado nada. Abre cada post, confirma que la persona sigue encajando, ajusta el mensaje si quieres y envíalo tú, de a pocos."

Si nadie encaja, no armes lista: dilo, di qué buscaste y sugiere otro ángulo. Nunca rellenes la lista.

## Archivos

- `references/browsing.md`: URLs de búsqueda, frases de ejemplo y lectura de cada plataforma.
- `references/messages.md`: cómo se redactan los borradores.
- `scripts/build_list.py`: verifica citas y genera la lista, el CSV y, con `--crm`, las notas.
- `examples/leads-ficticios/`: datos de ejemplo claramente ficticios para probar el script, incluida una nota CRM previa para comprobar el salto por URL.
- `LICENSE`: aviso MIT del original y nota de que esto es una adaptación.
