"""Programa 2027: copia del cronograma oficial (https://www.festivaldelalmojabano.com/cronograma).

    python programa.py    # vuelve a copiar el cronograma oficial en programa.json (si allá cambia algo)

Después hay que correr generar_delegaciones.py, que arma con esos datos tres páginas:
    programa/                  igual a la oficial
    internacionales/programa/  en tres idiomas, sin "Ver bases" ni "Privado" y con los sellos de lo que hay que llevar
    voluntarios/programa/      igual a la oficial, más los sellos
Las traducciones al checo y al inglés están en programa_traducciones.json, por texto en español.
"""
import html, json, re, sys
from pathlib import Path
from urllib.request import Request, urlopen

RAIZ = Path(__file__).parent
DATOS = RAIZ / "programa.json"
TRADUCCIONES = RAIZ / "programa_traducciones.json"
OFICIAL = "https://www.festivaldelalmojabano.com"
IMG = OFICIAL + "/web/image/"


# ---------- Copiar de la web oficial ----------

def limpio(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).split())


def uno(patron, s, obligatorio=True):
    m = re.search(patron, s, re.S)
    if not m and obligatorio:
        sys.exit(f"La página oficial cambió de forma, no encuentro: {patron}")
    return m.group(1) if m else ""


def leer_dia(bloque, cortos):
    ident = uno(r'id="([^"]+)"', bloque)
    talon = uno(r'<div class="talon">(.*?)</div>', bloque)
    eventos = []
    for li in re.findall(r"<li>(.*?)</li>", bloque, re.S):
        titulo = uno(r"<h4>(.*?)</h4>", li)
        etiqueta = re.search(r'<span class="etiqueta ([\w-]+)">(.*?)</span>', titulo, re.S)
        bases = uno(r'class="ver-bases" href="([^"]+)"', li, False)
        eventos.append({
            "hora": limpio(uno(r"<time[^>]*>(.*?)</time>", li)),
            "iso": uno(r'<time datetime="([^"]+)"', li),
            "titulo": limpio(titulo.replace(etiqueta.group(0), "") if etiqueta else titulo),
            "etiqueta": [etiqueta.group(1), limpio(etiqueta.group(2))] if etiqueta else None,
            "detalle": limpio(uno(r"</h4><p>(.*?)</p>", li, False)),
            "bases": OFICIAL + re.sub(r"^/[a-z]{2}(?=/)", "", bases) if bases else "",
        })
    return {"id": ident, "fecha": uno(r'data-fecha="([^"]+)"', bloque), "corto": cortos[ident],
            "n": limpio(uno(r'<span class="n">(.*?)</span>', talon)), "dia": limpio(uno(r'<span class="dia">(.*?)</span>', talon)),
            "resumen": limpio(uno(r"<p>(.*?)</p>", talon)), "eventos": eventos}


def leer(pag):
    cortos = {i: limpio(t) for i, t in re.findall(r'<a href="#(\w+)">(.*?)<b>', uno(r'<nav class="barra".*?>(.*?)</nav>', pag), re.S)}
    tramos = []
    for tipo, titulo, bloque in re.findall(
            r'<(h2) class="f-h2 tramo[^>]*>(.*?)</h2>|<section class="boleto"(.*?)</section>', pag, re.S):
        if tipo:
            tramos.append({"titulo": limpio(titulo), "dias": []})
        else:
            tramos[-1]["dias"].append(leer_dia(bloque, cortos))
    return {"titulo": limpio(uno(r"<h1[^>]*>(.*?)</h1>", pag)), "intro": limpio(uno(r'<p class="f-lead"[^>]*>(.*?)</p>', pag)),
            "tramos": tramos, "notas": [limpio(x) for x in re.split(r"<br\s*/?>", uno(r'<p class="nota">(.*?)</p>', pag))]}


# ---------- Armar la página ----------

CSS = """
:root{--gold:#ffb000;--sun:#ffc21a;--orange:#f07a1a;--coral:#e8545e;--purple:#9e328a;--violet:#6d3fa0;--teal:#0f7f8f;--ink:#1d1020;--r:22px;
--f-display:"Rubik Spray Paint","Arial Black",Impact,sans-serif;--f-text:"Figtree","Segoe UI",Helvetica,Arial,sans-serif;--ease-out:cubic-bezier(.23,1,.32,1)}
*{box-sizing:border-box;margin:0}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:92px}
body{font:500 1.0625rem/1.45 var(--f-text);color:var(--ink);background:#23733b}
.wrap{width:min(100% - 40px,1200px);margin-inline:auto}
.f-h2{font:400 clamp(2.2rem,5.4vw,4.6rem)/.95 var(--f-display);text-transform:uppercase}
.phero{position:relative;overflow:clip;padding:max(20px,env(safe-area-inset-top)) 0 clamp(72px,9vw,104px);background:linear-gradient(180deg,var(--gold) 0%,var(--sun) 50%,var(--orange) 100%)}
.phero .wrap{position:relative;z-index:2}
.phero h1{margin-top:clamp(88px,16vw,132px);text-align:center;font:400 clamp(2.2rem,10.4vw,7.6rem)/.9 var(--f-display);text-transform:uppercase}
.phero .f-lead{margin:24px auto 0;max-width:46ch;text-align:center;font-size:clamp(1.15rem,1.6vw,1.35rem);font-weight:600}
.volver{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 18px 0 12px;border-radius:999px;background:var(--ink);color:#fff;text-decoration:none;font:400 .85rem/1 var(--f-display);text-transform:uppercase}
.volver svg{width:18px;height:18px}
.langs{display:flex;justify-content:center;flex-wrap:wrap;gap:8px;margin-top:24px}
.langs button{border:0;border-radius:999px;padding:10px 18px;min-height:44px;background:rgba(255,255,255,.6);color:var(--ink);font:400 .85rem/1 var(--f-display);text-transform:uppercase;cursor:pointer}
.langs button[aria-pressed="true"]{background:var(--ink);color:#fff}
.volver:focus-visible,.langs button:focus-visible,.pie a:focus-visible{outline:3px solid #fff;outline-offset:3px}
.sticker{position:absolute;z-index:1;width:min(var(--w),22vw);pointer-events:none;filter:drop-shadow(0 10px 14px rgba(29,16,32,.25));rotate:var(--rot,0deg);animation:float var(--t,7s) ease-in-out infinite;animation-delay:var(--d,0s)}
.sticker img{display:block;width:100%;height:auto}
@keyframes float{50%{transform:translateY(-10px)}}
.dias{position:relative;overflow:clip;color:#fff;padding-block:24px max(32px,env(safe-area-inset-bottom));background:linear-gradient(180deg,var(--orange) 0%,var(--coral) 20%,var(--purple) 40%,var(--violet) 56%,#0d86ab 74%,var(--teal) 86%,#23733b 100%)}
.barra{position:sticky;top:calc(10px + env(safe-area-inset-top,0px));z-index:40;width:fit-content;max-width:calc(100% - 32px);margin:0 auto clamp(28px,4vw,48px);display:flex;gap:4px;padding:6px;border-radius:999px;background:var(--ink);box-shadow:0 14px 28px -12px rgba(29,16,32,.6);overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:none}
.barra::-webkit-scrollbar{display:none}
.barra a{flex:0 0 58px;display:grid;justify-items:center;align-content:center;min-height:48px;border-radius:999px;color:#fff;text-decoration:none;font:700 .8rem/1.1 var(--f-text);transition:background-color .2s var(--ease-out),color .2s var(--ease-out)}
.barra a:focus-visible{outline:3px solid var(--gold);outline-offset:-3px}
.barra b{font:400 1.15rem/1 var(--f-display)}
.barra a[aria-current]{background:var(--gold);color:var(--ink)}
@media (hover:hover) and (pointer:fine){.barra a:not([aria-current]):hover{background:rgba(255,255,255,.16)}}
.boleto{display:grid;grid-template-columns:minmax(260px,340px) minmax(0,1fr);position:relative;z-index:2;color:var(--ink)}
.boleto + .boleto{margin-top:clamp(20px,2.6vw,32px)}
.talon,.lista{--m:14px;border-radius:var(--r)}
.talon{background:var(--ink);color:#fff;padding:clamp(24px,3vw,36px);display:grid;align-content:center;gap:14px;
-webkit-mask:radial-gradient(var(--m) at 100% 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 100% 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat;
mask:radial-gradient(var(--m) at 100% 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 100% 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat}
.talon h3{display:grid;gap:10px;font:800 1.35rem/1 var(--f-text)}
.talon .n{font:400 clamp(5rem,9vw,7.6rem)/.8 var(--f-display);color:var(--gold)}
.talon p{font-weight:600;line-height:1.35;text-wrap:balance}
.talon .hoy{justify-self:start;background:var(--gold);color:var(--ink);border-radius:999px;padding:7px 14px;font:400 .85rem/1 var(--f-display);text-transform:uppercase}
.lista{list-style:none;background:#fff;padding:clamp(10px,1.6vw,20px) clamp(20px,3vw,40px);display:grid;align-content:center;border-left:3px dashed #d9c6de;
-webkit-mask:radial-gradient(var(--m) at 0 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 0 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat;
mask:radial-gradient(var(--m) at 0 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 0 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat}
.lista li{display:grid;grid-template-columns:7.4rem minmax(0,1fr) auto;gap:4px 20px;align-items:center;padding-block:16px;min-height:80px}
.lista li + li{border-top:1px solid #eadfec}
.lista time{font:400 1.3rem/1 var(--f-display);color:var(--purple);white-space:nowrap}
.lista h4{font:800 1.2rem/1.25 var(--f-text)}
.lista p{font-size:1rem;line-height:1.4;color:#5a4860}
.etiqueta{display:inline-flex;align-items:center;vertical-align:.12em;margin-left:6px;color:#fff;border-radius:999px;padding:5px 11px;font:400 .8rem/1 var(--f-display);text-transform:uppercase;white-space:nowrap}
.gratis{background:#23733b}
.privado{background:var(--ink);color:var(--gold)}
.tramo{position:relative;z-index:2;text-align:center;margin:0 0 clamp(20px,2.6vw,32px)}
.tramo-antes{color:var(--ink)}
.boleto + .tramo{margin-top:clamp(56px,7vw,96px)}
.ver-bases{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:999px;box-shadow:inset 0 0 0 2px var(--purple);color:var(--purple);font-weight:800;font-size:.95rem;text-decoration:none;white-space:nowrap;transition:background-color .2s var(--ease-out),color .2s var(--ease-out)}
.ver-bases:focus-visible{outline:3px solid var(--purple);outline-offset:3px}
@media (hover:hover) and (pointer:fine){.ver-bases:hover{background:var(--purple);color:#fff}}
.nota{margin-top:28px;text-align:center;font-weight:600}
.pie{margin-top:28px;text-align:center;font-size:.82rem;font-weight:600}
.pie a{color:inherit;font-weight:800;text-underline-offset:3px}
@media (max-width:820px){
.boleto{grid-template-columns:1fr}
.talon{padding:24px 22px;grid-template-columns:auto 1fr;align-items:center;gap:6px 18px;
-webkit-mask:radial-gradient(var(--m) at 0 100%,#0000 96%,#000) 0 0/51% 100% no-repeat,radial-gradient(var(--m) at 100% 100%,#0000 96%,#000) 100% 0/51% 100% no-repeat;
mask:radial-gradient(var(--m) at 0 100%,#0000 96%,#000) 0 0/51% 100% no-repeat,radial-gradient(var(--m) at 100% 100%,#0000 96%,#000) 100% 0/51% 100% no-repeat}
.talon h3{display:contents}
.talon .n{font-size:4.4rem;grid-row:1/span 3}
.talon .dia,.talon p,.talon .hoy{grid-column:2}
.lista{border-left:0;border-top:3px dashed #d9c6de;padding:8px 22px;
-webkit-mask:radial-gradient(var(--m) at 0 0,#0000 96%,#000) 0 0/51% 100% no-repeat,radial-gradient(var(--m) at 100% 0,#0000 96%,#000) 100% 0/51% 100% no-repeat;
mask:radial-gradient(var(--m) at 0 0,#0000 96%,#000) 0 0/51% 100% no-repeat,radial-gradient(var(--m) at 100% 0,#0000 96%,#000) 100% 0/51% 100% no-repeat}
}
@media (max-width:620px){
.lista li{grid-template-columns:1fr;gap:6px;padding-block:18px;min-height:0}
.ver-bases{justify-self:start;margin-top:6px}
}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}.sticker{animation:none}.barra a,.ver-bases{transition:none}}
"""

# Marca en la barra el día que se está viendo y pone "Hoy" en el día actual, como en la web oficial.
JS = """
(function(){var dias=[].slice.call(document.querySelectorAll('.boleto')),barra=document.querySelector('.barra'),ultimo=null;
function marcar(){var linea=innerHeight*.4,actual=null;dias.forEach(function(d){if(d.getBoundingClientRect().top<=linea)actual=d});
if(scrollY+innerHeight>document.documentElement.scrollHeight-4)actual=dias[dias.length-1];if(actual===ultimo)return;ultimo=actual;
[].forEach.call(barra.querySelectorAll('[aria-current]'),function(a){a.removeAttribute('aria-current')});if(!actual)return;
var a=barra.querySelector('a[href="#'+actual.id+'"]');a.setAttribute('aria-current','true');
barra.scrollTo({left:a.offsetLeft-(barra.clientWidth-a.offsetWidth)/2,behavior:'smooth'})}
addEventListener('scroll',marcar,{passive:true});addEventListener('resize',marcar);marcar();
var hoy=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Panama'}).format(new Date()),talon=document.querySelector('[data-fecha="'+hoy+'"] .talon');
if(talon){var s=document.createElement('span');s.className='hoy';s.dataset.t='';s.textContent='Hoy';talon.appendChild(s)}})();
"""

# Lo que hay que llevar a cada actividad, como sellos. No viene de la web oficial: se decide aquí, por el comienzo del título.
LLEVAR = {"Almojábano en tu ciudad": ["bandera", "letrero", "obsequio"]}
SELLOS = {
    "bandera": ("Bandera", '<path d="M6 21V4h13l-3.500 4.250L19 12.500H6"/>'),
    "letrero": ("Letrero", '<rect x="3" y="4" width="18" height="9.500" rx="2"/><path d="M12 13.500V21M7.500 8.750h9"/>'),
    "obsequio": ("Obsequio", '<path d="M4.500 12v8.500h15V12M3 8h18v4H3zM12 8v12.500M12 8C10.500 3.500 6 3 6 5.500 6 7.500 9 8 12 8zM12 8c1.500-4.500 6-5 6-2.500C18 7.500 15 8 12 8z"/>'),
}
CSS_SELLOS = """
.sellos{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin-top:12px}
.lleva{font:800 1rem/1 var(--f-text)}
.sello{display:grid;justify-items:center;min-width:80px;color:var(--c)}
.sello svg{width:62px;height:62px;padding:8px 17px 22px;border:2.500px solid;border-radius:50%;box-shadow:inset 0 0 0 3px #fff,inset 0 0 0 4px}
.sello b{margin-top:-25px;padding:6px 9px;border-radius:7px;background:var(--c);color:#fff;font:400 .8rem/1 var(--f-display);text-transform:uppercase;white-space:nowrap}
.s-bandera{--c:var(--purple);rotate:-7deg}.s-letrero{--c:#0c6b79;rotate:4deg}.s-obsequio{--c:#b92f3b;rotate:-4deg}
@media (max-width:620px){.lleva{flex-basis:100%}}
"""


def e(s):
    return html.escape(s, quote=True)


def llevar(ev):
    return next((cosas for comienzo, cosas in LLEVAR.items() if ev["titulo"].startswith(comienzo)), [])


def sellos_html(ev, t):
    cosas = llevar(ev)
    if not cosas:
        return ""
    dibujos = "".join(
        f'<span class="sello s-{x}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{SELLOS[x][1]}</svg><b{t}>{SELLOS[x][0]}</b></span> ' for x in cosas)
    return f'<div class="sellos"><span class="lleva"{t}>Lleva:</span> {dibujos}</div>'


def textos(datos):
    """Todos los textos en español de la página, para comprobar que tengan traducción."""
    yield from (datos["titulo"], datos["intro"], *datos["notas"], "Hoy", "Volver", "Web oficial:", "Lleva:", *(x[0] for x in SELLOS.values()))
    for tramo in datos["tramos"]:
        yield tramo["titulo"]
        for d in tramo["dias"]:
            yield from (d["corto"], d["dia"], d["resumen"])
            for ev in d["eventos"]:
                yield from (x for x in (ev["titulo"], ev["detalle"], ev["etiqueta"] and ev["etiqueta"][1]) if x)


def horas(datos):
    """Las horas para checo (24 horas) e inglés, a partir de la hora exacta."""
    cs, en = {}, {}
    for ev in (ev for tr in datos["tramos"] for d in tr["dias"] for ev in d["eventos"]):
        h, m = re.search(r"T(\d\d):(\d\d)", ev["iso"]).groups()
        cs[ev["hora"]] = f"{int(h)}:{m}"
        en[ev["hora"]] = ev["hora"].replace(" md", " noon")
    return cs, en


def pagina(volver_icono, selector="", js_idiomas="", oculta=False, solo_informar=False, sellos=False):
    """Sin opciones es la copia de la oficial. Con selector va en tres idiomas; oculta: sin indexar;
    solo_informar: sin los enlaces a las bases ni la etiqueta Privado; sellos: lo que hay que llevar."""
    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    if solo_informar:
        datos["notas"] = [x for x in datos["notas"] if "Privado" not in x]
        for ev in (ev for tr in datos["tramos"] for d in tr["dias"] for ev in d["eventos"]):
            ev["bases"] = ""
            if ev["etiqueta"] and ev["etiqueta"][0] == "privado":
                ev["etiqueta"] = None
    varios, avisos = bool(selector), []
    t = " data-t" if varios else ""

    def dia(d):
        filas = ""
        for ev in d["eventos"]:
            etiqueta = f' <span class="etiqueta {e(ev["etiqueta"][0])}"{t}>{e(ev["etiqueta"][1])}</span>' if ev["etiqueta"] else ""
            detalle = f'<p{t}>{e(ev["detalle"])}</p>' if ev["detalle"] else ""
            aria = "" if varios else f' aria-label="Ver bases: {e(ev["titulo"])}"'
            bases = f'<a class="ver-bases" href="{e(ev["bases"])}" target="_blank" rel="noopener"{aria}{t}>Ver bases</a>' if ev["bases"] else ""
            filas += (f'<li><time datetime="{e(ev["iso"])}"{t}>{e(ev["hora"])}</time>'
                      f'<div><h4><span{t}>{e(ev["titulo"])}</span>{etiqueta}</h4>{detalle}{sellos_html(ev, t) if sellos else ""}</div>{bases}</li>\n')
        return (f'<section class="boleto" id="{e(d["id"])}" data-fecha="{e(d["fecha"])}">\n<div class="talon"><h3><span class="n">{e(d["n"])}</span> '
                f'<span class="dia"{t}>{e(d["dia"])}</span></h3><p{t}>{e(d["resumen"])}</p></div>\n<ol class="lista">\n{filas}</ol>\n</section>\n')

    todos = [d for tramo in datos["tramos"] for d in tramo["dias"]]
    barra = "".join(f'<a href="#{e(d["id"])}"><span{t}>{e(d["corto"])}</span> <b>{e(d["n"])}</b></a>' for d in todos)
    cuerpo = "".join(f'<h2 class="f-h2 tramo{" tramo-antes" if n == 0 else ""}"{t}>{e(tr["titulo"])}</h2>\n' + "".join(map(dia, tr["dias"]))
                     for n, tr in enumerate(datos["tramos"]))
    notas = "<br>".join(f"<span{t}>{e(x)}</span>" for x in datos["notas"])

    scripts = JS
    if varios:
        trad = json.loads(TRADUCCIONES.read_text(encoding="utf-8"))
        avisos = [f"programa: falta traducir «{x}»" for x in dict.fromkeys(textos(datos)) if x not in trad]
        cs, en = horas(datos)
        for x in dict.fromkeys(textos(datos)):
            if x in trad:
                cs[x], en[x] = trad[x]
        scripts += f"window.TEXTOS={json.dumps({'cs': cs, 'en': en}, ensure_ascii=False)};{js_idiomas}"
    cabeza = OCULTA if oculta else f'<meta name="description" content="{e(datos["intro"])}">\n<link rel="canonical" href="{OFICIAL}/cronograma">'
    return marco("Programa 2027", cabeza, volver_icono, datos["titulo"], datos["intro"], f"""<nav class="barra" aria-label="Días del cronograma">{barra}</nav>
<div class="wrap">
{cuerpo}<p class="nota">{notas}</p>
<p class="pie"><span{t}>Web oficial:</span> <a href="{OFICIAL}/cronograma">festivaldelalmojabano.com</a></p>
</div>""", CSS + (CSS_SELLOS if sellos else ""), scripts, selector, t), avisos


OCULTA = '<meta name="robots" content="noindex, nofollow, noarchive">'


def marco(nombre, cabeza, volver_icono, titulo, intro, contenido, css, scripts, selector="", t=""):
    """La cabecera amarilla con Volver y el título, y debajo el contenido sobre el degradado."""
    def sticker(archivo, estilo):
        return f'<figure class="sticker" style="{estilo}" aria-hidden="true"><img src="{IMG}{archivo}" alt=""></figure>\n'

    stickers = (sticker("497-588fb578/festival-stickers-sombrero.webp", "--w:180px;left:4%;top:78px;--rot:-5deg")
                + sticker("496-ae5fb9dc/festival-stickers-flor.webp", "--w:100px;right:6%;top:24px;--d:-3s")
                + sticker("495-1eeb9d99/festival-stickers-colibri.webp", "--w:170px;right:4%;bottom:10px")
                + sticker("339-920d8f9a/festival-stickers-destello.svg", "--w:36px;left:12%;bottom:16px;--t:4s"))
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(nombre)} · Festival del Almojábano</title>
{cabeza}
<meta name="theme-color" content="#ffb000">
<link rel="icon" href="{IMG}327-110a257a/festival-favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@500;600;700;800&family=Rubik+Spray+Paint&display=swap" rel="stylesheet">
<style>{css}</style>
</head>
<body>
<main>
<section class="phero">
{stickers}<div class="wrap">
<a class="volver" href="../">{volver_icono}<span{t}>Volver</span></a>
<h1{t}>{e(titulo)}</h1>
<p class="f-lead"{t}>{e(intro)}</p>
{selector}
</div>
</section>
<div class="dias">
{contenido}
</div>
</main>
<script>{scripts}</script>
</body>
</html>
"""


if __name__ == "__main__":
    pedido = Request(OFICIAL + "/cronograma", headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "es"})
    datos = leer(urlopen(pedido, timeout=30).read().decode("utf-8"))
    DATOS.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    dias = [d for tr in datos["tramos"] for d in tr["dias"]]
    print(f"{len(dias)} días, {sum(len(d['eventos']) for d in dias)} actividades")
