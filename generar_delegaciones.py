"""Genera las páginas de ayuda por delegación (para bailarines perdidos) y sus códigos QR.

Uso:
    python generar_delegaciones.py            # lee delegaciones.json y crea d/<pais>-<clave>/index.html
    python generar_delegaciones.py --demo DIR # misma cosa con datos de ejemplo, escrita en DIR (para probar el diseño)

También crea la parte de delegaciones internacionales:
    internacionales/index.html           copia de la portada (index.html) sin el conteo y con el botón "¿Te perdiste?"
    internacionales/perdidos/index.html  los guías de todos los países, el 911 y los mapas
    internacionales/programa/index.html  el programa en tres idiomas, sin concursos y con los sellos de lo que hay que llevar
La de voluntarios (ver voluntarios.py):
    voluntarios/index.html           copia de la portada sin el conteo y con el botón "Cronograma de suéteres"
    voluntarios/programa/index.html  el programa con los sellos
    voluntarios/sueteres/index.html  el suéter de cada día (sueteres.json)
Y programa/index.html, la copia del programa oficial para la portada (los datos salen de programa.py).
Las de internacionales y voluntarios no se enlazan desde la principal ni se nombran en robots.txt (nombrarlas ahí las delataría).
Si cambia index.html, hay que volver a correr este programa para que la copia quede igual.

Las páginas no llevan nombres ni documentos de las personas: solo hotel, teléfonos y emergencias.
La carpeta de cada país lleva una clave aleatoria para que el link no se pueda adivinar.
"""
import html, json, re, secrets, shutil, sys
from pathlib import Path
from urllib.parse import quote

import segno

import programa
import voluntarios

RAIZ = Path(__file__).parent
DATOS = RAIZ / "delegaciones.json"

# Textos por idioma. El "es" habla con quien encuentra a la persona; "cs" y "en" hablan con el bailarín.
T = {
    "es": {
        "nombre": "Español",
        "etiqueta": "Delegación · {pais}",
        "titulo": "¿Alguien se perdió?",
        "texto": "Esta persona forma parte de la delegación de {pais} del Festival Folclórico Internacional del Almojábano, "
                 "en Dolega, Chiriquí. Por favor, ayúdala a llamar a los organizadores o llévala a su hotel. ¡Gracias!",
        "llamar_comite": "Llamar al comité organizador",
        "llamar_jefe": "Llamar al jefe de la delegación",
        "hotel": "Hotel de la delegación",
        "taxi": "Muestra esta dirección al taxista",
        "mapa": "Abrir en el mapa",
        "sede": "Recinto del Almojábano",
        "sede_nota": "Sede del festival · Dolega, Chiriquí",
        "emergencia": "Emergencias en Panamá",
        "llamar_911": "Llamar al 911",
        "fechas": "Festival del 20 al 24 de enero de 2027",
        "intl_texto": "Esta persona viene con una delegación internacional del Festival Folclórico Internacional del Almojábano. "
                      "Busca su país y llama a uno de sus guías. ¡Gracias!",
        "guia": "Guía", "guias": "Guías · {pais}", "volver": "Volver",
    },
    "cs": {
        "nombre": "Čeština",
        "etiqueta": "Delegace · {pais}",
        "titulo": "Ztratili jste se?",
        "texto": "Jste součástí delegace „{pais}“ na Mezinárodním folklorním festivalu Almojábano v Dolega, provincie Chiriquí, Panama. "
                 "Ukažte tuto stránku komukoli, kdo vám může pomoci.",
        "llamar_comite": "Zavolat organizátorům",
        "llamar_jefe": "Zavolat vedoucímu delegace",
        "hotel": "Hotel delegace",
        "taxi": "Ukažte tuto adresu řidiči taxi",
        "mapa": "Otevřít v mapě",
        "sede": "Areál festivalu",
        "sede_nota": "Místo konání festivalu · Dolega, Chiriquí",
        "emergencia": "Tísňová linka v Panamě",
        "llamar_911": "Zavolat 911",
        "fechas": "Festival 20.–24. ledna 2027",
        "intl_texto": "Najděte svou zemi a zavolejte jednomu ze svých průvodců. "
                      "Tuto stránku můžete ukázat komukoli, kdo vám může pomoci.",
        "guia": "Průvodce", "guias": "Průvodci · {pais}", "volver": "Zpět",
    },
    "en": {
        "nombre": "English",
        "etiqueta": "Delegation · {pais}",
        "titulo": "Are you lost?",
        "texto": "You are part of the {pais} delegation at the Almojábano International Folk Festival in Dolega, Chiriquí, Panama. "
                 "Show this page to anyone who can help you.",
        "llamar_comite": "Call the festival organizers",
        "llamar_jefe": "Call your delegation head",
        "hotel": "Delegation hotel",
        "taxi": "Show this address to the taxi driver",
        "mapa": "Open in maps",
        "sede": "Almojábano festival grounds",
        "sede_nota": "Festival venue · Dolega, Chiriquí",
        "emergencia": "Emergencies in Panama",
        "llamar_911": "Call 911",
        "fechas": "Festival: 20–24 January 2027",
        "intl_texto": "Find your country and call one of your guides. "
                      "You can show this page to anyone who can help you.",
        "guia": "Guide", "guias": "Guides · {pais}", "volver": "Back",
    },
}

SEDE_MAPA = "https://www.google.com/maps/search/?api=1&query=" + quote("Recinto del Almojábano, Dolega, Chiriquí, Panamá")
# Mapas a la vista en la página de internacionales, por coordenadas para que el punto rojo sea siempre el mismo.
MAPA_FUNDACION = "8.501132,-82.4258346"  # "Academia Folk. Jose Corella" en Google Maps
MAPA_SEDE = "8.5645042,-82.4141281"  # "Festival del Almojabano" en Google Maps
LOGO = "https://www.festivaldelalmojabano.com/web/image/334-0d83a8a4/festival-logo-centro.svg"

IC_TEL = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
          '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 '
          '12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>')
IC_PIN = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
          '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>')

IC_VOLVER = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M19 12H5M11 6l-6 6 6 6"/></svg>')

CSS = """
:root{--gold:#ffb000;--sun:#ffc21a;--orange:#f07a1a;--coral:#e8545e;--purple:#9e328a;--ink:#1d1020;--cream:#fff4d6;
--f-display:"Rubik Spray Paint","Arial Black",Impact,sans-serif;--f-text:"Figtree","Segoe UI",Helvetica,Arial,sans-serif;--ease:cubic-bezier(.23,1,.32,1)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font:500 1.0625rem/1.45 var(--f-text);color:var(--ink);background:var(--purple)}
.wrap{min-height:100vh;min-height:100dvh;background:linear-gradient(180deg,var(--gold) 0%,var(--sun) 30%,var(--gold) 46%,var(--orange) 66%,var(--coral) 84%,var(--purple) 100%)}
.page{width:min(100%,520px);margin:0 auto;padding:max(20px,env(safe-area-inset-top)) max(20px,env(safe-area-inset-right)) max(36px,env(safe-area-inset-bottom)) max(20px,env(safe-area-inset-left))}
.logo{display:block;width:min(70%,260px);height:auto;margin:4px auto 0;filter:drop-shadow(0 10px 14px rgba(120,60,0,.22))}
.label{display:flex;width:fit-content;max-width:100%;margin:18px auto 0;background:var(--ink);color:#fff;border-radius:999px;padding:10px 20px;font:400 .9rem/1.1 var(--f-display);text-transform:uppercase;text-align:center}
.langs{display:flex;justify-content:center;gap:8px;margin:16px 0 0;flex-wrap:wrap}
.langs button{border:0;border-radius:999px;padding:10px 18px;min-height:44px;background:rgba(255,255,255,.6);color:var(--ink);font:400 .85rem/1 var(--f-display);text-transform:uppercase;cursor:pointer}
.langs button[aria-pressed="true"]{background:var(--ink);color:#fff}
.langs button:focus-visible,.btn:focus-visible{outline:3px solid #fff;outline-offset:3px}
section[hidden]{display:none}
.card{margin-top:16px;padding:22px 22px 24px;border-radius:28px;background:var(--cream);box-shadow:0 14px 30px rgba(29,16,32,.18)}
.card h1,.card h2{margin:0 0 8px;font:400 clamp(1.5rem,7vw,1.9rem)/1.08 var(--f-display);text-transform:uppercase;color:var(--purple)}
.card h2{font-size:1.2rem}
.card p{margin:0 0 16px;font-weight:600}
.card p:last-child{margin-bottom:0}
.fechas{margin:14px 0 0;text-align:center;font:400 .8rem/1.2 var(--f-display);text-transform:uppercase}
.btns{display:grid;gap:10px}
.btn{display:grid;grid-template-columns:1fr auto;align-items:center;gap:12px;min-height:64px;padding:10px 12px 10px 22px;border-radius:999px;background:#fff;color:var(--ink);text-decoration:none;box-shadow:0 8px 18px rgba(29,16,32,.14);transition:transform .16s var(--ease)}
.btn strong{font:400 .95rem/1.15 var(--f-display);text-transform:uppercase}
.btn small{display:block;margin-top:3px;font:600 .85rem/1.2 var(--f-text);opacity:.75;text-transform:none}
.btn i{display:grid;place-items:center;width:44px;height:44px;border-radius:50%;background:var(--ink);color:#fff}
.btn i svg{width:20px;height:20px}
.btn:active{transform:scale(.97)}
.btn-ink{background:var(--ink);color:#fff}.btn-ink i{background:var(--gold);color:var(--ink)}
.btn-sos{background:var(--coral)}.btn-sos i{background:var(--ink)}
.dir{margin:0 0 14px;padding:16px;border-radius:18px;background:#fff;font:800 1.35rem/1.25 var(--f-text);overflow-wrap:anywhere}
.dir span{display:block;margin-bottom:4px;font:600 .85rem/1.2 var(--f-text);opacity:.7}
.ejemplo{margin:0 0 14px;padding:10px 16px;border-radius:14px;background:var(--ink);color:#fff;text-align:center;font:400 .85rem/1.2 var(--f-display);text-transform:uppercase}
.foot{margin:22px 0 0;text-align:center;color:#fff;font-size:.8rem;font-weight:600}
@media (prefers-reduced-motion:reduce){.btn{transition:none}}
"""

CSS_INTL = """
.card .pais{margin:26px 0 10px;font:400 1.15rem/1.1 var(--f-display);text-transform:uppercase;color:var(--ink)}
.card .sos{margin-top:26px}
.volver{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 18px 0 12px;border-radius:999px;background:var(--ink);color:#fff;text-decoration:none;font:400 .85rem/1 var(--f-display);text-transform:uppercase}
.volver svg{width:18px;height:18px}
.volver:focus-visible{outline:3px solid #fff;outline-offset:3px}
.mapa{display:block;width:100%;height:240px;margin:0 0 14px;border:0;border-radius:18px;background:#fff}
"""

JS = """
(function(){var s=[].slice.call(document.querySelectorAll('[data-lang]'));if(s.length<2)return;
var bar=document.getElementById('langs'),b=[].slice.call(bar.querySelectorAll('button'));bar.hidden=false;
function show(l){s.forEach(function(x){x.hidden=x.dataset.lang!==l});b.forEach(function(x){x.setAttribute('aria-pressed',x.dataset.pick===l)})}
var n=(navigator.language||'es').slice(0,2).toLowerCase(),l=s.map(function(x){return x.dataset.lang});
show(l.indexOf(n)>-1?n:l[0]);b.forEach(function(x){x.addEventListener('click',function(){show(x.dataset.pick)})});})();
"""


# Idioma en las páginas de internacionales: el elegido se recuerda y vale para las dos pantallas.
JS_INTL = """
(function(){var K='festival-idioma',d=document,L=['es','cs','en'],T=window.TEXTOS||{},todos=function(q){return [].slice.call(d.querySelectorAll(q))};
var s=todos('[data-lang]'),b=todos('[data-pick]'),t=todos('[data-t]'),a=todos('[data-t-aviso]');
t.forEach(function(x){x.textoEs=x.textContent});a.forEach(function(x){x.avisoEs=x.dataset.aviso});
function dice(l,k,es){return (T[l]&&T[l][k])||es}
function show(l){d.documentElement.lang=l;s.forEach(function(x){x.hidden=x.dataset.lang!==l});
b.forEach(function(x){x.setAttribute('aria-pressed',x.dataset.pick===l)});
t.forEach(function(x){x.textContent=dice(l,x.dataset.t||x.textoEs,x.textoEs)});a.forEach(function(x){x.dataset.aviso=dice(l,x.dataset.tAviso,x.avisoEs)})}
function actual(){var l;try{l=localStorage.getItem(K)}catch(e){}
if(L.indexOf(l)<0)l=(navigator.language||'es').slice(0,2).toLowerCase();return L.indexOf(l)<0?'es':l}
b.forEach(function(x){x.addEventListener('click',function(){try{localStorage.setItem(K,x.dataset.pick)}catch(e){}show(x.dataset.pick)})});
window.addEventListener('pageshow',function(e){if(e.persisted)show(actual())});
d.getElementById('langs').hidden=false;show(actual())})();
"""

# Portada de internacionales: clave -> (texto en español tal como está en la página, checo, inglés)
PORTADA = {
    "fecha": ("20 al 24 · Enero 2027", "20.–24. ledna 2027", "20–24 January 2027"),
    "lema": ("Panamá, tradición que une al mundo", "Panama, tradice, která spojuje svět", "Panama, a tradition that unites the world"),
    "enlaces": ("Enlaces", "Odkazy", "Links"),
    "edicion": ("Edición 2027", "Ročník 2027", "2027 Edition"),
    "programa": ("Programa 2027", "Program 2027", "2027 Program"),
    "programa_nota": ("Del miércoles 20 al domingo 24 de enero", "Od středy 20. do neděle 24. ledna", "Wednesday 20 to Sunday 24 January"),
    "perdido": ("¿Te perdiste?", "Ztratili jste se?", "Are you lost?"),
    "perdido_nota": ("Guías, 911 y mapas", "Průvodci, linka 911 a mapy", "Guides, 911 and maps"),
    "fotos": ("Fotos", "Fotky", "Photos"),
    "fotos_nota": ("Galería del festival", "Galerie festivalu", "Festival gallery"),
    "pronto": ("Próximamente", "Již brzy", "Coming soon"),
    "entendido": ("Entendido", "Rozumím", "Got it"),
    "web": ("Web oficial:", "Oficiální web:", "Official website:"),
}
# Textos de los botones que todavía muestran "Próximamente" (ninguno por ahora)
AVISOS_PORTADA = {}
CSS_PORTADA = """  /* Selector de idioma */
  .langs { display: flex; justify-content: center; flex-wrap: wrap; gap: 8px; margin: 22px 0 0; position: relative; z-index: 2; }
  .langs button {
    border: 0; border-radius: 999px; padding: 10px 18px; min-height: 44px; cursor: pointer;
    background: rgba(255, 255, 255, .6); color: var(--ink);
    font: 400 .85rem/1 var(--f-display); text-transform: uppercase;
  }
  .langs button[aria-pressed="true"] { background: var(--ink); color: #fff; }
  .langs button:focus-visible { outline: 3px solid #fff; outline-offset: 3px; }

"""


def tel(num):
    return "tel:" + re.sub(r"[^\d+]", "", num)


def e(s):
    return html.escape(s, quote=True)


def boton(href, icono, titulo, sub="", clase=""):
    sub_html = f"<small>{e(sub)}</small>" if sub else ""
    return f'<a class="btn {clase}" href="{e(href)}"><span><strong>{e(titulo)}</strong>{sub_html}</span><i>{icono}</i></a>'


def bloque(lang, pais, comite_tel, jefe, hotel):
    t = T[lang]
    nombre = pais["nombre"].get(lang) or pais["nombre"]["es"]
    llamadas = []
    if comite_tel:
        llamadas.append(boton(tel(comite_tel), IC_TEL, t["llamar_comite"], comite_tel, "btn-ink"))
    if jefe.get("telefono"):
        quien = " · ".join(x for x in (jefe.get("nombre"), jefe["telefono"]) if x)
        llamadas.append(boton(tel(jefe["telefono"]), IC_TEL, t["llamar_jefe"], quien))
    llamadas.append(boton("tel:911", IC_TEL, t["llamar_911"], t["emergencia"], "btn-sos"))

    partes = [f'<section data-lang="{lang}" lang="{lang}">',
              f'<div class="card"><h1>{e(t["titulo"])}</h1><p>{e(t["texto"].format(pais=nombre))}</p>'
              f'<div class="btns">{"".join(llamadas)}</div></div>']

    if any(hotel.get(k) for k in ("titulo", "nombre", "direccion", "mapa")):
        consulta = ", ".join(x for x in (hotel.get("titulo") or hotel.get("nombre"), hotel.get("direccion")) if x)
        mapa = hotel.get("mapa") or "https://www.google.com/maps/search/?api=1&query=" + quote(consulta)
        dir_html = ""
        if hotel.get("nombre") or hotel.get("direccion"):
            dir_html = f'<div class="dir"><span>{e(t["taxi"])}</span>'
            if hotel.get("nombre"):
                dir_html += f'{e(hotel["nombre"])}<br>'
            dir_html += f'{e(hotel.get("direccion", ""))}</div>'
        titulo = hotel.get("titulo") or t["hotel"]
        partes.append(f'<div class="card"><h2>{e(titulo)}</h2>{dir_html}'
                      f'<div class="btns">{boton(mapa, IC_PIN, t["mapa"])}</div></div>')

    partes.append(f'<div class="card"><h2>{e(t["sede"])}</h2><p>{e(t["sede_nota"])}</p>'
                  f'<div class="btns">{boton(SEDE_MAPA, IC_PIN, t["mapa"])}</div></div>')
    partes.append(f'<p class="fechas">{e(t["fechas"])}</p></section>')
    return "".join(partes)


def selector_idiomas(idiomas):
    if len(idiomas) < 2:
        return ""
    botones = "".join(f'<button type="button" data-pick="{l}" aria-pressed="false">{e(T[l]["nombre"])}</button>' for l in idiomas)
    return f'<div class="langs" id="langs" hidden>{botones}</div>'


def pagina(pais, comite_tel, ejemplo=False):
    idiomas = pais["idiomas"]
    nombre_es = pais["nombre"]["es"]
    bloques = "".join(bloque(l, pais, comite_tel, pais.get("jefe", {}), pais.get("hotel", {})) for l in idiomas)
    return documento(f"Delegación {nombre_es}", T["es"]["etiqueta"].format(pais=nombre_es), idiomas, bloques, ejemplo)


def por_idioma(idiomas, texto):
    """El mismo texto en cada idioma; el selector deja a la vista solo uno."""
    return "".join(f'<span data-lang="{l}" lang="{l}"{"" if n == 0 else " hidden"}>{e(texto(T[l]))}</span>' for n, l in enumerate(idiomas))


def tarjeta_mapa(idiomas, titulo, nota, coords, enlace):
    """Va fuera de las secciones de idioma: un mapa de Google que empieza oculto se queda a medias, sin el punto rojo."""
    src = f"https://www.google.com/maps?q={coords}&z=15&hl={idiomas[0]}&output=embed"
    nombre = titulo(T[idiomas[0]])
    nota_html = f"<p>{por_idioma(idiomas, nota)}</p>" if nota else ""
    abrir = por_idioma(idiomas, lambda t: t["mapa"])
    return (f'<div class="card"><h2>{por_idioma(idiomas, titulo)}</h2>{nota_html}'
            f'<iframe class="mapa" src="{e(src)}" title="{e(nombre)}" loading="lazy" allowfullscreen></iframe>'
            f'<div class="btns"><a class="btn" href="{e(enlace)}"><span><strong>{abrir}</strong></span><i>{IC_PIN}</i></a></div></div>')


def bloque_internacional(lang, paises):
    t = T[lang]
    grupos = ""
    for p in paises:
        botones = "".join(
            boton(tel(g["telefono"]), IC_TEL, g.get("nombre") or t["guia"], g["telefono"])
            for g in p["guias"] if g.get("telefono"))
        if botones:
            grupos += f'<h2 class="pais">{e(t["guias"].format(pais=p["nombre"].get(lang) or p["nombre"]["es"]))}</h2><div class="btns">{botones}</div>'
    sos = boton("tel:911", IC_TEL, t["llamar_911"], t["emergencia"], "btn-sos")
    return (f'<section data-lang="{lang}" lang="{lang}">'
            f'<div class="card"><h1>{e(t["titulo"])}</h1><p>{e(t["intl_texto"])}</p>{grupos}'
            f'<div class="btns sos">{sos}</div></div></section>')


def pagina_internacional(paises):
    """Solo teléfonos reales: el guía que aún no tenga número no aparece (nunca se rellena con uno de ejemplo)."""
    idiomas = ["es", "cs", "en"]
    fundacion = paises[0]["hotel"]
    bloques = ("".join(bloque_internacional(l, paises) for l in idiomas)
               + tarjeta_mapa(idiomas, lambda t: fundacion["titulo"], None, MAPA_FUNDACION, fundacion["mapa"])
               + tarjeta_mapa(idiomas, lambda t: t["sede"], lambda t: t["sede_nota"], MAPA_SEDE, SEDE_MAPA)
               + f'<p class="fechas">{por_idioma(idiomas, lambda t: t["fechas"])}</p>')
    volver = f'<a class="volver" href="../">{IC_VOLVER}{por_idioma(idiomas, lambda t: t["volver"])}</a>'
    return documento("¿Te perdiste?", "Delegaciones internacionales", idiomas, bloques, False, CSS + CSS_INTL, volver, JS_INTL)


def copia_portada(titulo, css, selector, enlace, boton_titulo, boton_nota):
    """La portada (index.html) sin indexar, sin el conteo y con otro botón en lugar de "Grupos nacionales".
    Devuelve también la función para seguir cambiándola: se detiene si index.html ya no es como se espera."""
    pag = [(RAIZ / "index.html").read_text(encoding="utf-8")]

    def cambia(patron, nuevo):
        pag[0], n = re.subn(patron, lambda m: nuevo, pag[0], flags=re.S)
        if n != 1:
            sys.exit(f"index.html cambió y no encuentro (o está repetido): {patron}")

    cambia(r'<title>.*?</title>', f'<title>{titulo} · Festival del Almojábano</title>\n{programa.OCULTA}')
    cambia(r'  /\* Cuenta regresiva \*/.*?(?=  /\* Etiqueta tipo)', css)
    cambia(r'  <div class="count" id="count".*?</div>\n  </div>\n\n', selector)
    cambia(r'<script>\s*// Cuenta regresiva.*?</script>\n', '')
    cambia(r'href="https://www\.festivaldelalmojabano\.com/grupos-nacionales"', f'href="{enlace}"')
    cambia(r'<strong>Grupos nacionales</strong><span>.*?</span>', f'<strong>{boton_titulo}</strong><span>{boton_nota}</span>')
    return pag, cambia


def portada_voluntarios():
    """Programa, cronograma de suéteres y fotos, en español."""
    pag, cambia = copia_portada("Voluntarios", "", "", "sueteres/", "Cronograma de suéteres", "El suéter que toca cada día")
    cambia(r'Enlaces (?=<b>)', 'Voluntarios ')
    cambia(r'Del miércoles 20 al domingo 24 de enero', 'Del jueves 14 al domingo 24 de enero')
    return pag[0]


def portada_internacional():
    """Con "¿Te perdiste?" y en tres idiomas."""
    pag, cambia = copia_portada("Delegaciones internacionales", CSS_PORTADA, f'  {selector_idiomas(["es", "cs", "en"])}\n\n',
                                "perdidos/", PORTADA["perdido"][0], PORTADA["perdido_nota"][0])
    cambia(r'Enlaces (?=<b>)', '<span>Enlaces</span> ')
    cambia(r'Web oficial: (?=<a )', '<span>Web oficial:</span> ')
    for clave, (es, _, _) in PORTADA.items():
        cambia(rf'(?<=[a-z0-9"])>{re.escape(es)}(?=</)', f' data-t="{clave}">{es}')
    for clave, (es, _, _) in AVISOS_PORTADA.items():
        cambia(rf'data-aviso="{re.escape(es)}"', f'data-t-aviso="{clave}" data-aviso="{es}"')
    textos = {l: {k: v[n] for k, v in {**PORTADA, **AVISOS_PORTADA}.items()} for n, l in ((1, "cs"), (2, "en"))}
    cambia(r'</body>', f'<script>window.TEXTOS={json.dumps(textos, ensure_ascii=False)};{JS_INTL}</script>\n</body>')
    return pag[0]


def documento(titulo, etiqueta, idiomas, bloques, ejemplo, css=CSS, arriba="", js=JS):
    banner = '<p class="ejemplo">Datos de ejemplo · Sample data</p>' if ejemplo else ""
    selector = selector_idiomas(idiomas)
    return f"""<!doctype html>
<html lang="{idiomas[0]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(titulo)} · Festival del Almojábano</title>
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#ffb000">
<link rel="icon" href="https://www.festivaldelalmojabano.com/web/image/327-110a257a/festival-favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@500;600;700;800&family=Rubik+Spray+Paint&display=swap" rel="stylesheet">
<style>{css}</style>
</head>
<body>
<div class="wrap"><main class="page">
{banner}{arriba}
<img class="logo" src="{LOGO}" alt="Festival Folklórico Internacional del Almojábano con Queso" width="586" height="300">
<h2 class="label">{e(etiqueta)}</h2>
{selector}
{bloques}
<p class="foot">festivaldelalmojabano.com</p>
</main></div>
<script>{js}</script>
</body>
</html>
"""


DEMO = {
    "comite": "+507 0000-0000",
    "jefe": {"nombre": "Nombre Apellido", "telefono": "+507 0000-0001"},
    "hotel": {"nombre": "Hotel de Ejemplo", "direccion": "Calle Principal, David, Chiriquí, Panamá", "mapa": ""},
}


def main():
    demo = None
    if "--demo" in sys.argv:
        demo = Path(sys.argv[sys.argv.index("--demo") + 1]).resolve()

    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    comite_tel = datos["comite"].get("telefono", "")
    base = datos["dominio"].rstrip("/")
    destino = demo or RAIZ
    ejemplo = bool(demo) or bool(datos.get("modo_ejemplo"))
    if ejemplo:
        comite_tel = DEMO["comite"]
    if demo:
        shutil.rmtree(demo, ignore_errors=True)
        demo.mkdir(parents=True)

    qr_dir = destino / "qr-delegaciones"
    qr_dir.mkdir(exist_ok=True)
    avisos, cambiado = [], False

    for p in datos["paises"]:
        if not p.get("token"):
            p["token"] = "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(10))
            cambiado = True
        if ejemplo:
            p = {**p, "jefe": p["jefe"] if any(p["jefe"].values()) else DEMO["jefe"],
                 "hotel": p["hotel"] if any(p["hotel"].values()) else DEMO["hotel"]}
        else:
            if not comite_tel:
                avisos.append(f"{p['slug']}: falta el teléfono del comité")
            if not p["jefe"].get("telefono"):
                avisos.append(f"{p['slug']}: falta el teléfono del jefe de delegación")
            if not p["hotel"].get("direccion"):
                avisos.append(f"{p['slug']}: falta la dirección del hotel")

        carpeta = destino / "d" / f"{p['slug']}-{p['token']}"
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "index.html").write_text(pagina(p, comite_tel, ejemplo), encoding="utf-8")

        url = f"{base}/d/{p['slug']}-{p['token']}/"
        qr = segno.make(url, error="m")
        qr.save(qr_dir / f"{p['slug']}.svg", scale=10, border=2)
        qr.save(qr_dir / f"{p['slug']}.png", scale=24, border=2)
        print(f"{p['slug']:10} {url}")

    carpeta = destino / "internacionales"
    (carpeta / "perdidos").mkdir(parents=True, exist_ok=True)
    (carpeta / "index.html").write_text(portada_internacional(), encoding="utf-8")
    (carpeta / "perdidos" / "index.html").write_text(pagina_internacional(datos["paises"]), encoding="utf-8")
    (carpeta / "programa").mkdir(exist_ok=True)
    (destino / "programa").mkdir(exist_ok=True)
    (destino / "programa" / "index.html").write_text(programa.pagina(IC_VOLVER)[0], encoding="utf-8")
    prog, sin_traducir = programa.pagina(IC_VOLVER, selector_idiomas(["es", "cs", "en"]), JS_INTL, oculta=True, solo_informar=True, sellos=True)
    (carpeta / "programa" / "index.html").write_text(prog, encoding="utf-8")
    avisos += sin_traducir

    carpeta = destino / "voluntarios"
    (carpeta / "programa").mkdir(parents=True, exist_ok=True)
    (carpeta / "sueteres").mkdir(exist_ok=True)
    (carpeta / "index.html").write_text(portada_voluntarios(), encoding="utf-8")
    (carpeta / "programa" / "index.html").write_text(programa.pagina(IC_VOLVER, oculta=True, sellos=True)[0], encoding="utf-8")
    sueteres, sin_sueter = voluntarios.pagina_sueteres(IC_VOLVER)
    (carpeta / "sueteres" / "index.html").write_text(sueteres, encoding="utf-8")
    avisos += sin_sueter

    print(f"{'todos':10} {base}/internacionales/")
    print(f"{'voluntarios':10} {base}/voluntarios/")
    print(f"{'programa':10} {base}/programa/")
    for p in datos["paises"]:
        for n, g in enumerate(p["guias"], 1):
            if not g.get("telefono"):
                avisos.append(f"{p['slug']}: falta el teléfono del guía {n}")

    (destino / "robots.txt").write_text("User-agent: *\nDisallow: /d/\n", encoding="utf-8")
    if cambiado and not demo:
        DATOS.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for a in avisos:
        print("PENDIENTE:", a)


if __name__ == "__main__":
    main()
