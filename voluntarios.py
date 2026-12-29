"""Página de voluntarios (voluntarios/): portada, programa con sellos y cronograma de suéteres.

La arma generar_delegaciones.py. Los suéteres salen de sueteres.json: "sueteres" dice cuáles hay y "dias" cuál toca:
    "Negro": "negro"             las fotos son voluntarios/sueteres/img/negro-frente.webp y negro-espalda.webp
    "2027-01-14": "Rojo vino"
    "2027-01-17": {"Mañana": "Amarillo", "Noche": "Rojo vino"}   si ese día se cambia de suéter
El día que no esté sale como "Por confirmar" (nunca se rellena con uno de ejemplo).
"""
import json
from pathlib import Path

import programa
from programa import e

SUETERES = Path(__file__).parent / "sueteres.json"
FOTOS = Path(__file__).parent / "voluntarios" / "sueteres" / "img"

CSS = programa.CSS + """
.grupo + .grupo{margin-top:clamp(48px,6vw,80px)}
.sueteres{position:relative;z-index:2;list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,440px),1fr));gap:14px 20px;color:var(--ink)}
.sueteres li{display:grid;grid-template-columns:116px minmax(0,1fr);min-height:124px;border-radius:var(--r)}
.fecha,.prenda{--m:10px;border-radius:var(--r)}
.fecha{display:grid;justify-items:center;align-content:center;gap:8px;padding:14px 6px;background:var(--ink);color:#fff;font:800 1rem/1 var(--f-text);
-webkit-mask:radial-gradient(var(--m) at 100% 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 100% 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat;
mask:radial-gradient(var(--m) at 100% 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 100% 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat}
.fecha b{font:400 3.4rem/.8 var(--f-display);color:var(--gold)}
.fecha .hoy{padding:5px 11px;border-radius:999px;background:var(--gold);color:var(--ink);font:400 .8rem/1 var(--f-display);text-transform:uppercase}
.prenda{display:grid;align-content:center;gap:12px;padding:14px 18px;background:#fff;border-left:3px dashed #d9c6de;
-webkit-mask:radial-gradient(var(--m) at 0 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 0 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat;
mask:radial-gradient(var(--m) at 0 0,#0000 96%,#000) 0 0/100% 51% no-repeat,radial-gradient(var(--m) at 0 100%,#0000 96%,#000) 0 100%/100% 51% no-repeat}
.muda{display:grid;grid-template-columns:104px minmax(0,1fr);align-items:center;gap:16px}
.muda + .muda{padding-top:12px;border-top:1px solid #eadfec}
.muda svg,.muda img{display:block;width:100%;height:auto}
.muda a{color:var(--purple);font-weight:800;text-underline-offset:3px}
.muda .foto{display:block;border-radius:12px}
.ver{display:inline-flex;align-items:center;min-height:44px;margin-bottom:-10px;font-size:.92rem}
.modelos{position:relative;z-index:2;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:20px;color:var(--ink)}
.modelo{padding:20px 18px 22px;border-radius:var(--r);background:#fff;scroll-margin-top:16px}
.modelo h3{font:400 1.7rem/1 var(--f-display);text-transform:uppercase;text-align:center}
.modelo:target{box-shadow:0 0 0 5px var(--gold)}
.lados{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px}
.lados figure{text-align:center}
.lados img{display:block;width:100%;height:auto}
.lados figcaption{margin-top:8px;font-weight:700;color:#5a4860}
.modelo p{margin-top:14px;text-align:center;font-weight:600}
.muda a:focus-visible{outline:3px solid var(--purple);outline-offset:3px}
.turno{display:block;width:fit-content;margin-bottom:6px;padding:5px 10px;border-radius:999px;background:var(--purple);color:#fff;font:400 .75rem/1 var(--f-display);text-transform:uppercase}
.prenda h3{font:800 1.3rem/1.15 var(--f-text)}
.prenda p{margin-top:4px;font-size:.95rem;line-height:1.3;color:#5a4860}
.falta h3{color:#5a4860}
@media (max-width:480px){.sueteres li{grid-template-columns:96px minmax(0,1fr);min-height:112px}.fecha{font-size:.92rem}.fecha b{font-size:2.9rem}
.prenda{padding:12px 14px}.muda{grid-template-columns:92px minmax(0,1fr);gap:12px}.modelo{padding-inline:12px}.lados{gap:6px}.prenda h3{font-size:1.15rem}.prenda p{font-size:.88rem}}
"""

JS = """
(function(){var hoy=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Panama'}).format(new Date()),f=document.querySelector('[data-fecha="'+hoy+'"] .fecha');
if(f){var s=document.createElement('span');s.className='hoy';s.textContent='Hoy';f.appendChild(s)}})();
"""

FALTA = ('<svg viewBox="0 0 100 92" aria-hidden="true"><path d="M36 7 13 18 4 42l17 7 5-9v45h48V40l5 9 17-7-9-24L64 7c-4 9-24 9-28 0Z" fill="#f6f0f7" '
         'stroke="#8b7591" stroke-width="3" stroke-dasharray="7 6" stroke-linejoin="round"/>'
         '<text x="50" y="66" text-anchor="middle" font-size="36" font-weight="800" fill="#8b7591">?</text></svg>')


def foto(archivo, lado, alt, espera=True):
    carga = ' loading="lazy"' if espera else ""
    return f'<img src="img/{e(archivo)}-{lado}.webp" alt="{e(alt)}" width="520" height="590"{carga}>'


def pagina_sueteres(volver_icono):
    datos = json.loads(programa.DATOS.read_text(encoding="utf-8"))
    sueteres = json.loads(SUETERES.read_text(encoding="utf-8"))
    modelos, por_dia = sueteres["sueteres"], sueteres["dias"]
    dias = [d for tr in datos["tramos"] for d in tr["dias"]]
    avisos = [f"suéteres: {f} no es un día del cronograma" for f in por_dia if f not in {d["fecha"] for d in dias}]
    avisos += [f"suéteres: falta la foto {a}-{lado}.webp" for a in modelos.values() for lado in ("frente", "espalda")
               if not (FOTOS / f"{a}-{lado}.webp").exists()]
    cuando = {}

    def muda(d, turno, nombre, resumen):
        if nombre not in modelos:
            avisos.append(f"suéteres: falta el del {d['dia'].lower()} {d['n']}" if not nombre else f"suéteres: no sé cuál es «{nombre}»")
            nombre = ""
        turno_html = f'<span class="turno">{e(turno)}</span>' if turno else ""
        nota = f"<p>{e(resumen)}</p>" if resumen else ""
        if not nombre:
            return f'<div class="muda falta">{FALTA}<div>{turno_html}<h3>Por confirmar</h3>{nota}</div></div>'
        cuando.setdefault(nombre, []).append(f"{d['dia'].lower()} {d['n']}" + (f" ({turno.lower()})" if turno else ""))
        a = modelos[nombre]
        return (f'<div class="muda"><a class="foto" href="#{e(a)}" tabindex="-1" aria-hidden="true">{foto(a, "frente", "", False)}</a><div>{turno_html}<h3>{e(nombre)}</h3>{nota}'
                f'<a class="ver" href="#{e(a)}" aria-label="Ver de cerca el suéter {e(nombre.lower())}">Ver de cerca</a></div></div>')

    def fila(d):
        toca = por_dia.get(d["fecha"], "")
        toca = toca if isinstance(toca, dict) else {"": toca}
        mudas = "".join(muda(d, turno, nombre, d["resumen"] if n == 0 else "") for n, (turno, nombre) in enumerate(toca.items()))
        return (f'<li data-fecha="{e(d["fecha"])}"><div class="fecha"><b>{e(d["n"])}</b><span>{e(d["dia"])}</span></div>'
                f'<div class="prenda">{mudas}</div></li>\n')

    def modelo(nombre):
        a, fechas = modelos[nombre], cuando.get(nombre, [])
        lados = "".join(f'<figure>{foto(a, lado, f"Suéter {nombre.lower()}, {lado}")}<figcaption>{lado.capitalize()}</figcaption></figure>' for lado in ("frente", "espalda"))
        texto = " y ".join([", ".join(fechas[:-1]), fechas[-1]] if len(fechas) > 1 else fechas)
        return f'<article class="modelo" id="{e(a)}"><h3>{e(nombre)}</h3><div class="lados">{lados}</div>{f"<p>{e(texto[0].upper() + texto[1:])}</p>" if texto else ""}</article>\n'

    grupos = "".join(
        f'<section class="grupo">\n<h2 class="f-h2 tramo{" tramo-antes" if n == 0 else ""}">{e(tr["titulo"])}</h2>\n'
        f'<ol class="sueteres">\n{"".join(map(fila, tr["dias"]))}</ol>\n</section>\n' for n, tr in enumerate(datos["tramos"]))
    grupos += (f'<section class="grupo">\n<h2 class="f-h2 tramo">Cuál es cuál</h2>\n<div class="modelos">\n{"".join(map(modelo, modelos))}</div>\n</section>\n')
    pag = programa.marco("Cronograma de suéteres", programa.OCULTA, volver_icono, "Suéteres",
                         f"El suéter que nos toca a los voluntarios cada día, del {dias[0]['n']} al {dias[-1]['n']} de enero.",
                         f'<div class="wrap">\n{grupos}</div>', CSS, JS)
    return pag, avisos
