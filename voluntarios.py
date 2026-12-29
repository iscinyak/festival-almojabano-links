"""Página de voluntarios (voluntarios/): portada, programa con sellos y cronograma de suéteres.

La arma generar_delegaciones.py. Los suéteres salen de sueteres.json, un renglón por día:
    "2027-01-14": {"sueter": "Rojo", "color": "#d7263d"}
Si un día se cambia de suéter, va una lista, cada uno con su "turno":
    "2027-01-17": [{"turno": "Mañana", "sueter": "Amarillo", "color": "#ffd60a"}, {"turno": "Noche", ...}]
"sueter" es el nombre que se lee y "color" el del dibujo. El día sin "sueter" sale como "Por confirmar"
(nunca se rellena con uno de ejemplo).
"""
import json, re
from pathlib import Path

import programa
from programa import e

SUETERES = Path(__file__).parent / "sueteres.json"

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
.muda{display:grid;grid-template-columns:84px minmax(0,1fr);align-items:center;gap:16px}
.muda + .muda{padding-top:12px;border-top:1px solid #eadfec}
.prenda svg{display:block;width:84px;height:auto}
.turno{display:block;width:fit-content;margin-bottom:6px;padding:5px 10px;border-radius:999px;background:var(--purple);color:#fff;font:400 .75rem/1 var(--f-display);text-transform:uppercase}
.prenda h3{font:800 1.3rem/1.15 var(--f-text)}
.prenda p{margin-top:4px;font-size:.95rem;line-height:1.3;color:#5a4860}
.falta h3{color:#5a4860}
@media (max-width:480px){.sueteres li{grid-template-columns:96px minmax(0,1fr);min-height:112px}.fecha{font-size:.92rem}.fecha b{font-size:2.9rem}
.prenda{padding:12px 14px}.muda{grid-template-columns:62px minmax(0,1fr);gap:12px}.prenda svg{width:62px}.prenda h3{font-size:1.15rem}.prenda p{font-size:.88rem}}
"""

JS = """
(function(){var hoy=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Panama'}).format(new Date()),f=document.querySelector('[data-fecha="'+hoy+'"] .fecha');
if(f){var s=document.createElement('span');s.className='hoy';s.textContent='Hoy';f.appendChild(s)}})();
"""

CAMISETA = "M36 7 13 18 4 42l17 7 5-9v45h48V40l5 9 17-7-9-24L64 7c-4 9-24 9-28 0Z"


def dibujo(color):
    if color:
        return f'<svg viewBox="0 0 100 92" aria-hidden="true"><path d="{CAMISETA}" fill="{e(color)}" stroke="#1d1020" stroke-width="3" stroke-linejoin="round"/></svg>'
    return (f'<svg viewBox="0 0 100 92" aria-hidden="true"><path d="{CAMISETA}" fill="#f6f0f7" stroke="#8b7591" stroke-width="3" stroke-dasharray="7 6" stroke-linejoin="round"/>'
            '<text x="50" y="66" text-anchor="middle" font-size="36" font-weight="800" fill="#8b7591">?</text></svg>')


def pagina_sueteres(volver_icono):
    datos = json.loads(programa.DATOS.read_text(encoding="utf-8"))
    sueteres = json.loads(SUETERES.read_text(encoding="utf-8"))
    dias = [d for tr in datos["tramos"] for d in tr["dias"]]
    avisos = [f"suéteres: {f} no es un día del cronograma" for f in sueteres if f not in {d["fecha"] for d in dias}]

    def muda(d, s, resumen):
        nombre, color, turno = s.get("sueter", ""), s.get("color", ""), s.get("turno", "")
        if not nombre:
            avisos.append(f"suéteres: falta el del {d['dia'].lower()} {d['n']}")
            color = ""
        elif not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            avisos.append(f"suéteres: el color del {d['dia'].lower()} {d['n']} debe ser como #d7263d")
            color = ""
        turno_html = f'<span class="turno">{e(turno)}</span>' if turno else ""
        nota = f"<p>{e(resumen)}</p>" if resumen else ""
        return f'<div class="muda{"" if nombre else " falta"}">{dibujo(color)}<div>{turno_html}<h3>{e(nombre or "Por confirmar")}</h3>{nota}</div></div>'

    def fila(d):
        del_dia = sueteres.get(d["fecha"], {})
        del_dia = del_dia if isinstance(del_dia, list) else [del_dia]
        mudas = "".join(muda(d, s, d["resumen"] if n == 0 else "") for n, s in enumerate(del_dia))
        return (f'<li data-fecha="{e(d["fecha"])}"><div class="fecha"><b>{e(d["n"])}</b><span>{e(d["dia"])}</span></div>'
                f'<div class="prenda">{mudas}</div></li>\n')

    grupos = "".join(
        f'<section class="grupo">\n<h2 class="f-h2 tramo{" tramo-antes" if n == 0 else ""}">{e(tr["titulo"])}</h2>\n'
        f'<ol class="sueteres">\n{"".join(map(fila, tr["dias"]))}</ol>\n</section>\n' for n, tr in enumerate(datos["tramos"]))
    pag = programa.marco("Cronograma de suéteres", programa.OCULTA, volver_icono, "Suéteres",
                         f"El suéter que nos toca a los voluntarios cada día, del {dias[0]['n']} al {dias[-1]['n']} de enero.",
                         f'<div class="wrap">\n{grupos}</div>', CSS, JS)
    return pag, avisos
