#!/usr/bin/env python3
"""Prospección de pymes: convierte leads.json en lista-prospectos.html y lista-prospectos.csv.

  python3 build_list.py CARPETA
  python3 build_list.py CARPETA --crm CARPETA_CRM

Cada lead trae "fuente" (o "source"): plataforma, tipo, autor, autor_url, url,
publicado, texto. Cada cita se comprueba contra ese texto. Si una no coincide,
no se escribe nada.

Con --crm se escribe una nota Markdown por lead. Si el archivo ya existe, o si
otra nota de la carpeta ya tiene la misma URL del post en `fuente`, se salta y
se avisa. Nunca se sobrescribe una nota.
"""

import argparse
import csv
import datetime as dt
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

NOMBRES = {
    "facebook": "Facebook",
    "instagram": "Instagram",
    "tiktok": "TikTok",
    "youtube": "YouTube",
    "linkedin": "LinkedIn",
    "x": "X",
    "twitter": "X",
}
ORDEN = ["facebook", "linkedin", "instagram", "tiktok", "youtube", "x"]
CITAS = [("problema", "Problema"), ("deseo", "Lo que busca"), ("objecion", "Lo que le frena")]
PAQUETES = {"arranque": "Arranque", "operacion": "Operación", "crecimiento": "Crecimiento"}
INTENCIONES = {"alta": "Alta", "media": "Media", "baja": "Baja"}
TAMANOS = {"micro": "Micro", "pequena": "Pequeña", "mediana": "Mediana", "no_se_ve": "No se ve"}


def morir(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(2)


def cargar(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        morir("%s no es JSON válido: %s" % (path, e))


def sin_tildes(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c))


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("…", "...").replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def clave(s):
    return re.sub(r"[^a-z0-9]+", "", sin_tildes(s or "").lower().replace("_", ""))


def limpiar_cita(q):
    q = (q or "").strip()
    q = re.sub(r'^["\'“‘]+|["\'”’]+$', "", q).strip()
    q = re.sub(r"^(\.\.\.|…)\s*|\s*(\.\.\.|…)$", "", q).strip()
    return q


def como_lista(v):
    if v is None:
        return []
    if isinstance(v, str):
        return [v] if v.strip() else []
    return [x for x in v if isinstance(x, str) and x.strip()]


def texto(v):
    return (v or "").strip() if isinstance(v, str) else ""


def plataforma_de(src):
    p = (src.get("plataforma") or src.get("platform") or "").lower().strip()
    if p == "twitter":
        return "x"
    return p


def fuente_de(lead):
    src = lead.get("fuente") or lead.get("source") or {}
    on = src.get("en") or src.get("on") or {}
    return {
        "plataforma": plataforma_de(src),
        "tipo": src.get("tipo") or src.get("kind") or "post",
        "autor": src.get("autor") or src.get("author") or "",
        "autor_url": src.get("autor_url") or src.get("author_url") or "",
        "url": src.get("url") or "",
        "publicado": src.get("publicado") or src.get("posted") or "",
        "texto": src.get("texto") or src.get("text") or "",
        "en_autor": on.get("autor") or on.get("author") or "",
        "en_texto": on.get("texto") or on.get("text") or "",
    }


def citas_de(lead, canon, alias):
    vals = como_lista(lead.get(canon))
    if not vals:
        vals = como_lista(lead.get(alias))
    return vals


def negocio_de(data):
    biz = data.get("negocio") or data.get("business") or {}
    return {
        "nombre": biz.get("nombre") or biz.get("name") or "",
        "web": biz.get("web") or biz.get("website") or "",
        "vende": biz.get("vende") or biz.get("sells") or "",
        "compradores": biz.get("compradores") or biz.get("buyers") or "",
        "firmante": biz.get("firmante") or "",
        "ejemplo": bool(biz.get("ejemplo") or data.get("ejemplo")),
    }


def yaml_escalar(valor):
    if valor is None:
        return '""'
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return str(valor)
    s = str(valor)
    if s == "":
        return '""'
    if re.search(r'[:#\[\]{},&*?|<>=!%@`"\'\n]', s) or s.strip() != s or s.lower() in {"true", "false", "null", "yes", "no"}:
        return json.dumps(s, ensure_ascii=False)
    return s


def slug(texto_base, respaldo):
    base = sin_tildes(texto_base or "").lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    base = re.sub(r"-{2,}", "-", base)
    if not base:
        base = respaldo
    return base[:60].strip("-") or respaldo


def parse_args(argv):
    p = argparse.ArgumentParser(
        description="Arma la lista de prospectos a partir de leads.json."
    )
    p.add_argument("carpeta", help="Carpeta que contiene leads.json")
    p.add_argument("--crm", metavar="CARPETA", help="Carpeta donde escribir una nota Markdown por lead")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    folder = Path(args.carpeta)
    data = cargar(folder / "leads.json")
    if not data:
        morir("No encuentro %s" % (folder / "leads.json"))
    biz = negocio_de(data)

    problemas, filas, vistos = [], [], {}
    for i, lead in enumerate(data.get("leads") or [], 1):
        tag = "lead %d" % i
        src = fuente_de(lead)
        if not src["texto"] or not src["url"]:
            problemas.append("%s: falta la fuente con texto y url" % tag)
            continue
        plataforma = src["plataforma"]
        if plataforma not in ORDEN:
            problemas.append("%s: plataforma desconocida %r" % (tag, plataforma))
            continue
        quien = (plataforma, (src["autor"] or "").lower())
        if quien[1] and quien in vistos:
            print("nota: %s %s aparece dos veces (%s y %s); se deja el primero" % (
                NOMBRES[plataforma], src["autor"], vistos[quien], tag))
            continue
        vistos[quien] = tag

        ntexto = norm(src["texto"])
        citas = {}
        for canon, alias in (("problema", "problem"), ("deseo", "wish"), ("objecion", "objection")):
            citas[canon] = []
            for q in citas_de(lead, canon, alias):
                cq = limpiar_cita(q)
                if not cq:
                    continue
                if norm(cq) not in ntexto:
                    problemas.append('%s: esta cita de %s no está palabra por palabra en su texto: "%s"' % (
                        tag, canon, cq[:120]))
                else:
                    citas[canon].append(cq)
        if not any(citas.values()):
            problemas.append("%s: necesita al menos una cita en problema, deseo u objecion" % tag)

        paquete = clave(lead.get("paquete") or lead.get("package_fit") or "")
        if paquete == "operacion":
            pass
        elif paquete not in PAQUETES:
            problemas.append("%s: paquete debe ser arranque, operacion o crecimiento" % tag)
            paquete = ""
        intencion = clave(lead.get("intencion") or lead.get("intent") or "")
        if intencion not in INTENCIONES:
            problemas.append("%s: intencion debe ser alta, media o baja" % tag)
            intencion = ""
        tamano = clave(lead.get("tamano_aparente") or lead.get("apparent_size") or "no_se_ve")
        if tamano in {"pequena", "pequeña"}:
            tamano = "pequena"
        if tamano not in TAMANOS:
            tamano = "no_se_ve"

        filas.append({
            "plataforma": plataforma,
            "tipo": src["tipo"],
            "autor": src["autor"] or "(nombre oculto)",
            "autor_url": src["autor_url"],
            "url": src["url"],
            "publicado": src["publicado"],
            "texto": src["texto"],
            "en_autor": src["en_autor"],
            "en_texto": src["en_texto"],
            "tipo_negocio": texto(lead.get("tipo_negocio") or lead.get("business_type")),
            "tamano": tamano,
            "ciudad_pais": texto(lead.get("ciudad_pais") or lead.get("location")),
            "paquete": paquete,
            "intencion": intencion,
            "empresa": texto(lead.get("empresa") or lead.get("company")),
            "cargo": texto(lead.get("cargo") or lead.get("contact_role")),
            "email": texto(lead.get("email")),
            "telefono": texto(lead.get("telefono") or lead.get("phone")),
            "por_que": texto(lead.get("por_que") or lead.get("why")),
            "mensaje": texto(lead.get("mensaje") or lead.get("message")),
            "como_enviar": texto(lead.get("como_enviar") or lead.get("send_how")),
            "ejemplo": bool(lead.get("ejemplo") or biz["ejemplo"]),
            **citas,
        })

    if problemas:
        print("Corrige esto y vuelve a ejecutar (no se escribió nada):", file=sys.stderr)
        for p in problemas:
            print("  - " + p, file=sys.stderr)
        sys.exit(2)
    if not filas:
        morir("No hay personas en leads.json, así que no hay lista. Di que nadie encajó y qué probar después.")

    orden_intencion = {"alta": 0, "media": 1, "baja": 2}
    filas.sort(key=lambda r: (orden_intencion.get(r["intencion"], 9), ORDEN.index(r["plataforma"]), r["autor"].lower()))
    hoy = dt.date.today().isoformat()
    escribir_csv(folder / "lista-prospectos.csv", filas)
    escribir_html(folder / "lista-prospectos.html", filas, biz, hoy)

    por = {p: sum(1 for r in filas if r["plataforma"] == p) for p in ORDEN}
    con_msg = sum(1 for r in filas if r["mensaje"])
    print("Lista: %d personas (%s)" % (
        len(filas), ", ".join("%s %d" % (NOMBRES[p], por[p]) for p in ORDEN)))
    print("Borradores: %d de %d" % (con_msg, len(filas)))
    print("Abrir: %s" % (folder / "lista-prospectos.html"))
    print("Hoja de cálculo: %s" % (folder / "lista-prospectos.csv"))

    if args.crm:
        escribir_crm(Path(args.crm), filas, hoy)


def escribir_csv(path, filas):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([
            "Nombre", "Plataforma", "Enlace al post", "Enlace al perfil", "Publicado",
            "Tipo de negocio", "Tamaño aparente", "Ciudad o país", "Paquete", "Intención",
            "Problema", "Lo que busca", "Lo que le frena", "Por qué encaja",
            "Mensaje borrador", "Cómo enviarlo", "Texto completo",
        ])
        for r in filas:
            w.writerow([
                r["autor"], NOMBRES[r["plataforma"]], r["url"], r["autor_url"], r["publicado"],
                r["tipo_negocio"], TAMANOS.get(r["tamano"], r["tamano"]), r["ciudad_pais"],
                PAQUETES.get(r["paquete"], r["paquete"]), INTENCIONES.get(r["intencion"], r["intencion"]),
                " | ".join(r["problema"]), " | ".join(r["deseo"]), " | ".join(r["objecion"]),
                r["por_que"], r["mensaje"], r["como_enviar"], r["texto"],
            ])


CSS = """
:root{--bg:#f6f7fb;--card:#fff;--ink:#14161f;--muted:#5b6070;--line:#e3e6ee;--accent:#1f5eff;--good:#11845b}
@media (prefers-color-scheme:dark){:root{--bg:#0f1117;--card:#181b24;--ink:#eef0f6;--muted:#a3a9b8;--line:#2a2f3c;--accent:#7aa2ff;--good:#4fd39c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:860px;margin:0 auto;padding:28px 16px 60px}
h1{font-size:30px;line-height:1.2;margin:0 0 6px}.sub{color:var(--muted);margin:0 0 18px}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px}.stat{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:6px 14px;font-size:16px}
.note{background:var(--card);border:1px solid var(--line);border-left:5px solid var(--good);border-radius:12px;padding:12px 16px;margin:0 0 18px;font-size:16px}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 18px}.filters button{font:inherit;font-size:15px;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;cursor:pointer}
.filters button.on{background:var(--ink);color:var(--bg)}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 18px 16px;margin:0 0 16px}
.card.sent{opacity:.55}.top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin-bottom:8px}
.badge{font-size:13px;font-weight:700;letter-spacing:.02em;color:#fff;border-radius:6px;padding:3px 8px}
.facebook{background:#1877f2}.instagram{background:#c13584}.tiktok{background:#111}.youtube{background:#e00}.linkedin{background:#0a66c2}.x{background:#111}
.alta{background:#11845b}.media{background:#b58105}.baja{background:#5b6070}
@media (prefers-color-scheme:dark){.tiktok,.x{background:#444}}
.who{font-weight:700;font-size:19px}.who a{color:inherit}.when{color:var(--muted);font-size:15px}
.meta,.ctx{color:var(--muted);font-size:15px;margin:0 0 10px}
.q{margin:10px 0 0}.q h3{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 0 4px}
.q blockquote{margin:0 0 6px;padding:2px 0 2px 12px;border-left:3px solid var(--line);font-size:17px}
.why{font-size:15px;color:var(--muted);margin:10px 0 0}
.msg{margin:14px 0 0;background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:12px 14px;white-space:pre-wrap}
.how{font-size:15px;color:var(--muted);margin:6px 0 0}
.btns{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 0;align-items:center}
.btn{font:inherit;font-size:16px;font-weight:600;border-radius:10px;padding:9px 16px;cursor:pointer;text-decoration:none;border:1px solid var(--accent);background:var(--accent);color:#fff}
.btn.ghost{background:transparent;color:var(--accent)}label.sentbox{font-size:15px;color:var(--muted);display:flex;gap:6px;align-items:center;cursor:pointer}
details{margin:10px 0 0;font-size:15px;color:var(--muted)}details p{white-space:pre-wrap;margin:6px 0 0}
footer{color:var(--muted);font-size:14px;margin-top:28px}
"""

JS = """
const KEY='prospeccion-enviados:'+location.pathname;let sent={};try{sent=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(sent))}catch(e){}}
document.querySelectorAll('.card').forEach(c=>{const id=c.dataset.id,box=c.querySelector('input.sent');if(sent[id]){box.checked=true;c.classList.add('sent')}
box&&box.addEventListener('change',()=>{sent[id]=box.checked;c.classList.toggle('sent',box.checked);save()})});
document.querySelectorAll('button.copy').forEach(b=>b.addEventListener('click',async()=>{const t=b.closest('.card').querySelector('.msg').innerText;
try{await navigator.clipboard.writeText(t)}catch(e){const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove()}
const o=b.textContent;b.textContent='Copiado';setTimeout(()=>b.textContent=o,1400)}));
document.querySelectorAll('.filters button').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('.filters button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
const p=b.dataset.p;document.querySelectorAll('.card').forEach(c=>c.style.display=(p==='all'||c.dataset.p===p)?'':'none')}));
"""


def e(s):
    return html.escape(s or "", quote=True)


def escribir_html(path, filas, biz, hoy):
    por = {p: sum(1 for r in filas if r["plataforma"] == p) for p in ORDEN}
    nombre = biz.get("nombre") or biz.get("web") or "el negocio"
    out = [
        "<!doctype html><html lang='es'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
        "<title>Lista de prospectos: %s</title><style>%s</style></head><body><main>" % (e(nombre), CSS),
        "<h1>%d pymes que publicaron un dolor de software</h1>" % len(filas),
        "<p class='sub'>%s%s &middot; %s</p>" % (
            e(nombre), (" &middot; " + e(biz.get("vende"))) if biz.get("vende") else "", e(hoy)),
        "<div class='stats'>" + "".join(
            "<span class='stat'>%s: <b>%d</b></span>" % (NOMBRES[p], por[p]) for p in ORDEN if por[p]
        ) + "</div>",
        "<div class='note'><b>No se ha enviado nada.</b> Abre cada post, confirma que la persona sigue encajando, "
        "ajusta el mensaje si quieres y envíalo tú, de a pocos. En grupos, revisa primero las reglas.</div>",
    ]
    out.append("<div class='filters'><button class='on' data-p='all'>Todas (%d)</button>%s</div>" % (
        len(filas), "".join("<button data-p='%s'>%s (%d)</button>" % (p, NOMBRES[p], por[p]) for p in ORDEN if por[p])))
    for r in filas:
        quien = "<a href='%s' target='_blank' rel='noopener'>%s</a>" % (e(r["autor_url"]), e(r["autor"])) if r["autor_url"] else e(r["autor"])
        tipo = "comentario" if r["tipo"] in {"comment", "comentario"} else "post"
        ctx = ""
        if tipo == "comentario" and (r["en_autor"] or r["en_texto"]):
            ctx = "<p class='ctx'>Comentó en %s%s</p>" % (
                ("el post de " + e(r["en_autor"])) if r["en_autor"] else "un post",
                (": &ldquo;" + e(r["en_texto"]) + "&rdquo;") if r["en_texto"] else "")
        meta_bits = []
        if r["tipo_negocio"]:
            meta_bits.append(r["tipo_negocio"])
        if r["tamano"]:
            meta_bits.append(TAMANOS.get(r["tamano"], r["tamano"]))
        if r["ciudad_pais"]:
            meta_bits.append(r["ciudad_pais"])
        if r["paquete"]:
            meta_bits.append("Paquete " + PAQUETES.get(r["paquete"], r["paquete"]))
        meta = "<p class='meta'>%s</p>" % e(" · ".join(meta_bits)) if meta_bits else ""
        out.append(
            "<article class='card' data-id='%s' data-p='%s'><div class='top'>"
            "<span class='badge %s'>%s</span><span class='badge %s'>Intención %s</span>"
            "<span class='who'>%s</span><span class='when'>%s %s</span></div>%s%s" % (
                e(r["url"]), r["plataforma"], r["plataforma"], NOMBRES[r["plataforma"]].upper(),
                e(r["intencion"]), e(INTENCIONES.get(r["intencion"], r["intencion"])),
                quien, tipo, ("&middot; " + e(r["publicado"])) if r["publicado"] else "", ctx, meta))
        for canon, label in CITAS:
            if r[canon]:
                out.append("<div class='q'><h3>%s</h3>%s</div>" % (
                    label, "".join("<blockquote>&ldquo;%s&rdquo;</blockquote>" % e(q) for q in r[canon])))
        if r["por_que"]:
            out.append("<p class='why'>Por qué encaja: %s</p>" % e(r["por_que"]))
        if r["mensaje"]:
            out.append("<div class='msg'>%s</div>" % e(r["mensaje"]))
            if r["como_enviar"]:
                out.append("<p class='how'>Cómo enviarlo: %s</p>" % e(r["como_enviar"]))
        out.append("<details><summary>Su %s completo</summary><p>%s</p></details>" % (tipo, e(r["texto"])))
        out.append(
            "<div class='btns'><a class='btn' href='%s' target='_blank' rel='noopener'>Abrir su %s</a>%s"
            "<label class='sentbox'><input type='checkbox' class='sent'> Ya lo envié</label></div></article>" % (
                e(r["url"]), tipo, "<button class='btn ghost copy'>Copiar mensaje</button>" if r["mensaje"] else ""))
    out.append(
        "<footer>Hecho con la skill prospeccion-pymes-colombia, adaptación de lead-finder (MIT, Maverick Maltin). "
        "Se leyó contenido público. No se dio like, no se siguió a nadie y no se envió nada.</footer>")
    out.append("<script>%s</script></main></body></html>" % JS)
    Path(path).write_text("\n".join(out), encoding="utf-8")


def pais_de(ciudad_pais):
    if not ciudad_pais:
        return ""
    partes = [p.strip() for p in ciudad_pais.split(",") if p.strip()]
    return partes[-1] if partes else ciudad_pais


def necesidad_de(r):
    trozos = r["problema"] or r["deseo"] or r["objecion"]
    return trozos[0] if trozos else r["por_que"]


def nota_crm(r, hoy):
    empresa = r["empresa"] or r["tipo_negocio"] or r["autor"]
    fuente = "%s %s" % (NOMBRES[r["plataforma"]], r["url"])
    tags = ["cuenta", "crm", "prospecto", "prospeccion-pymes", r["plataforma"]]
    if r["intencion"]:
        tags.append("intencion-" + r["intencion"])
    if r["paquete"]:
        tags.append("paquete-" + r["paquete"])
    if r["ejemplo"]:
        tags.append("ejemplo")
    lineas = [
        "---",
        "tipo: crm-cuenta",
        "ejemplo: %s" % ("true" if r["ejemplo"] else "false"),
        "empresa: %s" % yaml_escalar(empresa),
        "contacto: %s" % yaml_escalar(r["autor"]),
        "cargo_contacto: %s" % yaml_escalar(r["cargo"]),
        "email_contacto: %s" % yaml_escalar(r["email"]),
        "telefono_contacto: %s" % yaml_escalar(r["telefono"]),
        "pais: %s" % yaml_escalar(pais_de(r["ciudad_pais"])),
        "fuente: %s" % yaml_escalar(fuente),
        "necesidad: %s" % yaml_escalar(necesidad_de(r)),
        "etapa: prospecto",
        "valor_estimado: 0",
        "moneda: COP",
        "proximo_paso: %s" % yaml_escalar("Revisar y enviar mensaje borrador"),
        "fecha_seguimiento: %s" % hoy,
        "creado: %s" % hoy,
        "actualizado: %s" % hoy,
        "tags:",
    ]
    for t in tags:
        lineas.append("  - %s" % t)
    lineas.append("---")
    lineas.append("")
    lineas.append("# %s" % empresa)
    lineas.append("")
    lineas.append("## Resumen")
    lineas.append("")
    resumen = r["por_que"] or "Prospecto hallado en un post público."
    if r["ciudad_pais"]:
        resumen += " Ubicación visible: %s." % r["ciudad_pais"]
    if r["paquete"]:
        resumen += " Encaje sugerido: %s." % PAQUETES.get(r["paquete"], r["paquete"])
    if r["intencion"]:
        resumen += " Intención: %s." % INTENCIONES.get(r["intencion"], r["intencion"])
    lineas.append(resumen)
    lineas.append("")
    lineas.append("## Necesidad / dolor")
    lineas.append("")
    for canon, label in CITAS:
        if r[canon]:
            lineas.append("**%s**" % label)
            lineas.append("")
            for q in r[canon]:
                lineas.append("> %s" % q)
            lineas.append("")
    lineas.append("Fuente: [%s](%s)" % (NOMBRES[r["plataforma"]], r["url"]))
    lineas.append("")
    lineas.append("## Mensaje borrador")
    lineas.append("")
    lineas.append(r["mensaje"] or "_Sin borrador._")
    lineas.append("")
    if r["como_enviar"]:
        lineas.append("Cómo enviarlo, a mano: %s" % r["como_enviar"])
        lineas.append("")
    lineas.append("## Interacciones")
    lineas.append("")
    return "\n".join(lineas)


URL_RE = re.compile(r"https?://[^\s\"'<>]+")


def urls_en(texto_fuente):
    urls = []
    for raw in URL_RE.findall(texto_fuente or ""):
        urls.append(raw.rstrip(").,;]}>"))
    return urls


def fuente_de_nota(path):
    try:
        texto_nota = Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""
    if not texto_nota.startswith("---"):
        return ""
    fin = texto_nota.find("\n---", 3)
    if fin == -1:
        return ""
    bloque = texto_nota[3:fin]
    for linea in bloque.splitlines():
        if linea.startswith("fuente:"):
            valor = linea.split(":", 1)[1].strip()
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                try:
                    valor = json.loads(valor) if valor[0] == '"' else valor[1:-1]
                except json.JSONDecodeError:
                    valor = valor[1:-1]
            return valor
    return ""


def urls_existentes(carpeta):
    encontradas = {}
    if not carpeta.exists():
        return encontradas
    for nota in sorted(carpeta.glob("*.md")):
        for url in urls_en(fuente_de_nota(nota)):
            encontradas.setdefault(url, nota.name)
    return encontradas


def escribir_crm(carpeta, filas, hoy):
    carpeta.mkdir(parents=True, exist_ok=True)
    escritos, saltados = 0, 0
    usados = set()
    por_url = urls_existentes(carpeta)
    for i, r in enumerate(filas, 1):
        base = slug(r["empresa"] or r["autor"], "lead-%d" % i)
        nombre = base
        n = 2
        while nombre in usados:
            nombre = "%s-%d" % (base, n)
            n += 1
        usados.add(nombre)
        destino = carpeta / ("%s.md" % nombre)
        etiqueta = r["empresa"] or r["autor"]
        if destino.exists():
            print("CRM: se omite %s (%s) porque ya existe %s" % (etiqueta, r["url"], destino.name))
            saltados += 1
            continue
        previa = por_url.get(r["url"])
        if previa:
            print("CRM: se omite %s (%s) porque esa URL ya está en %s" % (etiqueta, r["url"], previa))
            saltados += 1
            continue
        destino.write_text(nota_crm(r, hoy), encoding="utf-8")
        por_url[r["url"]] = destino.name
        escritos += 1
    print("CRM: %d notas nuevas, %d omitidas, en %s" % (escritos, saltados, carpeta))


if __name__ == "__main__":
    main()
