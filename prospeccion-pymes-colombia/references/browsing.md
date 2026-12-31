# Buscar y leer cada plataforma

Solo lectura. Una pestaña. Una pausa de un par de segundos después de cada carga. Nunca pulses Me gusta, Seguir, Responder, Compartir, Guardar, Mensaje ni nada que envíe, y nunca escribas en una caja de comentario o de mensaje. Pulsar el contador de comentarios o la pestaña Comentarios para abrirlos sí está permitido.

Esta guía no depende de un navegador concreto. Sirve Claude in Chrome, el navegador del agente, o la búsqueda pública de X si la sesión la tiene. Los fragmentos de JavaScript solo leen la página. Los sitios cambian el diseño: si un fragmento no devuelve nada, lee el texto visible de la página.

Frases de ejemplo, en español colombiano. Elige 2 por plataforma y añade ciudad o sector si los pidieron:

- "necesito un sistema de inventario"
- "llevo todo en Excel"
- "busco quien me haga una app"
- "software para mi negocio Cali"
- "pedidos por WhatsApp"
- "agenda en papel"
- "el programa no me sirve"
- "necesito una plataforma para mi negocio"

Codifica espacios como `%20` en la URL.

## Facebook

Los grupos públicos de emprendedores y pymes son el mejor sitio: ahí el dueño pregunta con sus palabras.

- **Buscar grupos:** `https://www.facebook.com/search/groups?q=emprendedores%20Cali`
- **Buscar posts:** `https://www.facebook.com/search/posts?q=necesito%20un%20sistema%20de%20inventario`
- **Buscar videos:** `https://www.facebook.com/search/videos?q=llevo%20todo%20en%20Excel`

Suele pedir que la persona haya iniciado sesión en ese navegador. Usa solo posts públicos o de grupos marcados como **públicos**. Omite grupos privados. En un grupo público, recorre el muro y abre posts que sean preguntas o quejas. El enlace de la lista es la dirección del post (`/groups/.../posts/NUMERO/` o la de la barra de direcciones).

Para abrir comentarios, pulsa el contador. Si el orden dice "Más relevantes", cámbialo a "Todos los comentarios" solo para leer. No escribas.

```js
const box = document.querySelector('[role="dialog"]') || document;
[...box.querySelectorAll('[role="article"]')].map(a => {
  const link = a.querySelector('a[href*="facebook.com/"]');
  return {text: a.innerText.replace(/\s+/g, ' ').trim(), profile: link ? link.href.split('?')[0] : ''};
})
```

Cada bloque se lee como "Nombre · 3 sem · texto Responder". El nombre va antes del primer "·". "Responder" es el botón, no parte del texto. Cierra el cuadro con Escape al terminar.

## LinkedIn

Solo posts y perfiles públicos. No abras mensajes ni InMail. No pulses Conectar ni Seguir.

- **Buscar posts:** `https://www.linkedin.com/search/results/content/?keywords=necesito%20un%20sistema%20de%20inventario&origin=GLOBAL_SEARCH_HEADER`
- **Buscar con ciudad:** añade la ciudad a las palabras clave, por ejemplo `software%20para%20mi%20negocio%20Cali`.

LinkedIn a menudo pide sesión. Si la pide y la persona no inicia sesión, sáltate LinkedIn. Lee el texto del post y los comentarios visibles. El enlace de la lista es la URL del post (`/feed/update/...` o `/posts/...`). El perfil público es `https://www.linkedin.com/in/...` solo si el enlace es público.

Omite posts de agencias, freelancers y software factories que estén vendiendo. Busca al dueño o gerente que describe el problema de su empresa.

## Instagram

- **Buscar:** `https://www.instagram.com/explore/search/keyword/?q=llevo%20todo%20en%20Excel`

Suele pedir sesión. Lista posts:

```js
[...new Set([...document.querySelectorAll('a[href*="/p/"], a[href*="/reel/"]')].map(a => a.href))].slice(0, 15)
```

Abre el post y lee el texto: primero el pie de foto, luego cada comentario. El enlace de la lista es la URL del post. El perfil es `https://www.instagram.com/usuario/`.

En Instagram el dueño a veces publica la queja en el pie de foto de su negocio. Ese post cuenta si es público y describe el dolor.

## TikTok

- **Buscar:** `https://www.tiktok.com/search?q=busco%20quien%20me%20haga%20una%20app`

```js
[...new Set([...document.querySelectorAll('a[href*="/video/"]')].map(a => a.href))].slice(0, 15)
```

Abre el video, abre Comentarios si hace falta y desplaza la lista 2 o 3 veces.

```js
[...document.querySelectorAll('[data-e2e="comment-level-1"]')].map(t => {
  let c = t; for (let i = 0; i < 8 && c && !c.querySelector('[data-e2e="comment-username-1"]'); i++) c = c.parentElement;
  const u = c && c.querySelector('[data-e2e="comment-username-1"]');
  const a = u && (u.closest('a') || u.querySelector('a'));
  return {name: u ? u.innerText : '', profile: a ? a.href : '', text: t.innerText};
})
```

Enlace de la lista: la URL del video. Perfil: `https://www.tiktok.com/@usuario`.

También cuenta el texto del propio video si quien habla es el dueño del negocio y describe el dolor. Copia esa frase exacta desde los subtítulos o la descripción visibles, no desde un resumen.

## YouTube

- **Buscar:** `https://www.youtube.com/results?search_query=necesito+un+sistema+de+inventario`

```js
[...document.querySelectorAll('a#video-title')].slice(0, 12).map(a => ({id: new URL(a.href).searchParams.get('v'), title: a.title}))
```

Abre `https://www.youtube.com/watch?v=ID`, pausa el video y baja unas 10 veces para cargar comentarios.

```js
document.querySelector('video')?.pause();
[...document.querySelectorAll('ytd-comment-thread-renderer')].map(t => {
  const a = t.querySelector('#author-text'), c = t.querySelector('#content-text'), p = t.querySelector('#published-time-text a');
  let lc = ''; try { lc = new URL(p.href).searchParams.get('lc') || ''; } catch (e) {}
  return {name: a ? a.innerText.trim() : '', channel: a ? a.getAttribute('href') : '', comment_id: lc, when: p ? p.innerText : '', text: c ? c.innerText : ''};
})
```

Enlace al comentario: `https://www.youtube.com/watch?v=ID&lc=ID_COMENTARIO`. Perfil: `https://www.youtube.com` más la ruta del canal.

## X / Twitter

Búsqueda pública. Si la sesión tiene una API de búsqueda de X, úsala solo para leer posts públicos. Si no, usa el navegador:

- **Buscar recientes:** `https://x.com/search?q=necesito%20un%20sistema%20de%20inventario&src=typed_query&f=live`
- **Buscar top:** `https://x.com/search?q=llevo%20todo%20en%20Excel&src=typed_query`

Lee el texto del post y las respuestas visibles. El enlace es la URL del post (`https://x.com/usuario/status/ID`). Omite cuentas que venden software, bots y respuestas automáticas.

Si X pide sesión y no hay búsqueda pública usable, sáltate X y dilo.

## Lo que no se hace

- No entres a grupos privados, chats, bandejas ni perfiles cerrados.
- No uses atajos para saltar un login o un CAPTCHA.
- No copies la lista de miembros de un grupo.
- Reddit y foros cerrados no forman parte de esta búsqueda salvo que el post sea público y el navegador pueda leerlo sin saltarse un bloqueo. Si un sitio bloquea las herramientas, dilo y sigue con los demás.
