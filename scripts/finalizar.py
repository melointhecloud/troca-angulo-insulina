#!/usr/bin/env python3
"""Valida a troca de ângulo e gera roteiro (.txt) + relatório (.html).

Uso:
  python3 finalizar.py <troca.json> --original <criativo.txt> [--saida DIR] [--forcar]

O JSON é escrito pelo Claude (formato em SKILL.md). Este script:
  1. confere se o original foi segmentado sem perder texto;
  2. confere blocos fixos (E7 mecanismo, E8 solução, CTA do E13) intactos;
  3. confere se a troca foi profunda (E1–E4 de fato reescritos);
  4. barra termos proibidos (números de resultado, cura, etc.);
  5. confere tamanho parecido com o original;
  6. confere as peças de persuasão (prova, objeção, 3 benefícios) com trecho literal no texto novo;
  7. escreve <nome>__ang<ID>.txt e .html.
Sai com código 1 se houver ERRO (nada é escrito, a não ser com --forcar).
"""
import argparse
import difflib
import html
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

BLOCOS = [f"E{i}" for i in range(1, 14)]
NOMES = {
    "E1": "Gancho", "E2": "Contexto + data", "E3": "Escalada", "E4": "Fundo do poço + juramento",
    "E5": "Tentativas falhas", "E6": "Mentora", "E7": "Mecanismo", "E8": "Solução + teste",
    "E9": "Objeção de prazo", "E10": "Progressão", "E11": "Clímax", "E12": "Prova de terceiros",
    "E13": "Fechamento + CTA",
}
FIXOS = {"E7", "E8"}
OBRIGATORIOS = {
    "E7": [r"insulina", r"chave", r"tranc", r"biologia"],
    "E8": [r"(tr[eê]s coisas|3 coisas)", r"cinco reais|r\$ ?5", r"liquidificador", r"manh[aã]", r"medida", r"teste"],
}
CTA_GATILHOS = r"saiba mais|teste gratuito|clica aqui|clique aqui|responde algumas perguntas"
PROIBIDOS = [
    (r"\b\d+[.,]?\d*\s*(kg|quilo|quilos|kilos?)\b", "número de quilos (resultado com número é proibido)"),
    (r"\b(perdi|eliminei|sequei)\s+\d+", "resultado com número"),
    (r"\b\d+\s*(cm|cent[ií]metros?)\b", "centímetros (resultado com número)"),
    (r"\bcur(a|ou|ar|ei)\b", "promessa de cura"),
    (r"\bdiabet", "doença: diabetes"),
    (r"\bpress[aã]o (alta|normalizou|baixou)", "promessa sobre pressão"),
    (r"\bgarantid[oa]\b", "'garantido'"),
    (r"100 ?%", "'100%'"),
    (r"\b(chia|gengibre|lim[aã]o|canela|vinagre|aveia|psyllium|linha[cç]a)\b", "possível revelação de ingrediente"),
]


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^\w\s$]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def palavras(t: str) -> list:
    return norm(t).split()


def sim(a: str, b: str) -> float:
    wa, wb = palavras(a), palavras(b)
    if not wa and not wb:
        return 1.0
    return difflib.SequenceMatcher(None, wa, wb, autojunk=False).ratio()


def frases(t: str) -> list:
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+", t) if f.strip()]


def validar(d: dict, original: str):
    erros, avisos, ok = [], [], []
    for k in ["criativo", "angulo", "leitura_angulo", "fatia", "historia_original", "historia_nova", "blocos"]:
        if k not in d:
            erros.append(f"JSON sem o campo '{k}'.")
    if erros:
        return erros, avisos, ok
    ids = [b.get("id") for b in d["blocos"]]
    if ids != BLOCOS:
        erros.append(f"Blocos devem ser E1..E13 em ordem. Veio: {ids}")
        return erros, avisos, ok
    B = {b["id"]: b for b in d["blocos"]}

    # 1. segmentação fiel
    orig_seg = " ".join(B[i].get("original", "") for i in BLOCOS)
    cobertura = sim(orig_seg, original)
    if cobertura < 0.97:
        erros.append(f"Segmentação do original perdeu/alterou texto (fidelidade {cobertura:.0%}, mínimo 97%). Copie o original literalmente nos campos 'original'.")
    else:
        ok.append(f"Original segmentado com fidelidade de {cobertura:.0%}.")

    for i in BLOCOS:
        b = B[i]
        if b.get("original", "").strip() and not b.get("novo", "").strip():
            erros.append(f"{i} existe no original mas está vazio no novo.")
        if not b.get("original", "").strip() and b.get("novo", "").strip():
            erros.append(f"{i} não existe no original e foi criado no novo. O formato deve seguir o original (bloco vazio no original = vazio no novo).")
        if b.get("mudou") not in ("sim", "ambientacao", "nao"):
            erros.append(f"{i}: campo 'mudou' deve ser sim | ambientacao | nao.")
        if b.get("mudou") != "nao" and not b.get("porque", "").strip():
            erros.append(f"{i}: falta o 'porque' da troca.")

    # 2. blocos fixos
    for i in FIXOS:
        b = B[i]
        if not b.get("original", "").strip():
            continue
        s = sim(b["original"], b["novo"])
        faltam = [p for p in OBRIGATORIOS[i] if not re.search(p, norm(b["novo"]))]
        if faltam:
            erros.append(f"{i} ({NOMES[i]}) perdeu elementos obrigatórios: {faltam}.")
        if s < 0.7:
            erros.append(f"{i} ({NOMES[i]}) foi reescrito demais ({s:.0%} igual ao original, mínimo 70%). Bloco fixo: só troque nomes.")
        else:
            ok.append(f"{i} ({NOMES[i]}) preservado ({s:.0%} igual ao original).")

    # CTA literal
    cta_orig = [f for f in frases(B["E13"].get("original", "")) if re.search(CTA_GATILHOS, norm(f))]
    novo13 = norm(B["E13"].get("novo", ""))
    for f in cta_orig:
        if norm(f) not in novo13:
            erros.append(f"CTA alterado. Esta frase do original precisa estar idêntica no E13: \"{f}\"")
    if cta_orig and not any(e.startswith("CTA") for e in erros):
        ok.append("CTA idêntico ao original.")
    if not cta_orig:
        avisos.append("Não achei o CTA no E13 do original. Confira a segmentação.")

    # 3. profundidade
    sims_inicio = [sim(B[i]["original"], B[i]["novo"]) for i in ["E1", "E2", "E3", "E4"] if B[i].get("original", "").strip()]
    if sims_inicio:
        media = sum(sims_inicio) / len(sims_inicio)
        if media > 0.5:
            erros.append(f"Troca cosmética: E1–E4 ainda {media:.0%} iguais ao original (máximo 50%). O ângulo precisa reescrever o começo.")
        else:
            ok.append(f"Começo (E1–E4) reescrito: só {media:.0%} igual ao original.")
    for i in ["E1", "E2", "E3", "E4", "E11"]:
        if B[i].get("mudou") == "sim" and B[i].get("original", "").strip() and sim(B[i]["original"], B[i]["novo"]) > 0.75:
            avisos.append(f"{i} marcado como 'sim' mas quase igual ao original.")
    if re.search(r"segredo da insulina", norm(B["E1"].get("original", ""))) and not re.search(r"segredo da insulina", norm(B["E1"]["novo"])):
        erros.append("O original cita 'segredo da insulina' no gancho (E1). O novo também precisa citar.")

    # 4. proibidos (só no texto novo, e só se não estavam no original)
    novo_total = " ".join(B[i].get("novo", "") for i in BLOCOS)
    for pad, motivo in PROIBIDOS:
        achou = re.findall(pad, norm(novo_total))
        if achou and not re.search(pad, norm(original)):
            erros.append(f"Termo proibido ({motivo}): {achou[:3]}")
    n_oz = len(re.findall(r"ozempic|mounjaro|caneta", norm(novo_total)))
    if n_oz > 1:
        erros.append(f"Ozempic/caneta citado {n_oz}x (máximo 1).")
    elif n_oz == 1:
        avisos.append("Cita Ozempic/caneta 1x. Confirme que o ângulo pede isso (comparação/custo).")

    # 5. peças de persuasão (persuasao.md): cada uma com trecho literal no bloco citado
    pc = d.get("pecas")
    if not isinstance(pc, dict):
        erros.append("JSON sem 'pecas' (nível, prova, objeção, benefício funcional/dimensional/emocional). Ver SKILL.md.")
    else:
        if not str(pc.get("nivel", "")).strip():
            erros.append("pecas.nivel vazio: diga o nível de consciência e onde o ângulo pesa.")
        itens = [("prova", pc.get("prova")), ("objecao", pc.get("objecao"))]
        ben = pc.get("beneficio") or {}
        itens += [(f"beneficio {k}", ben.get(k)) for k in ("funcional", "dimensional", "emocional")]
        faltou = []
        for nome, it in itens:
            if not isinstance(it, dict):
                faltou.append(nome); continue
            if nome in ("prova", "objecao") and not str(it.get("tipo", "")).strip():
                erros.append(f"pecas.{nome}: falta o 'tipo'.")
            bl, tr = it.get("bloco"), str(it.get("trecho", ""))
            if bl not in B:
                erros.append(f"pecas.{nome}: bloco '{bl}' inválido."); continue
            if len(palavras(tr)) < 4:
                erros.append(f"pecas.{nome}: trecho curto demais (mínimo 4 palavras)."); continue
            if norm(tr) not in norm(B[bl].get("novo", "")):
                erros.append(f"pecas.{nome}: o trecho \"{tr[:60]}\" não está no texto novo do {bl}. Cite literal.")
        if faltou:
            erros.append(f"pecas incompleto, falta: {', '.join(faltou)}.")
        if not any(x.startswith("pecas") for x in erros):
            ok.append("Peças conferidas: prova, objeção e 3 camadas de benefício estão no texto novo.")
    cat = norm(str(d["angulo"].get("categoria", "")))
    if cat not in ("produto", "oferta") and re.search(r"12 ?\.? ?847|mil mulheres", norm(novo_total)) and not re.search(r"12 ?\.? ?847|mil mulheres", norm(original)):
        avisos.append("Prova social (+12.847 mulheres) num ângulo que não é de produto/oferta. Renan: prova social é prova do produto.")

    # 6. tamanho
    po, pn = len(palavras(original)), len(palavras(novo_total))
    r = pn / max(po, 1)
    if r < 0.85 or r > 1.15:
        erros.append(f"Tamanho fora do padrão: {pn} palavras vs {po} do original ({r:.0%}; aceito 85–115%).")
    elif r < 0.95:
        avisos.append(f"Tamanho {r:.0%} do original ({pn} vs {po} palavras). Abaixo de 95%: confira se alguma cena emocional do original foi cortada e devolva (aprendizados.md).")
    else:
        ok.append(f"Tamanho parecido com o original ({pn} vs {po} palavras).")
    return erros, avisos, ok


def diff_html(a: str, b: str) -> str:
    """Mostra o novo com as palavras novas destacadas."""
    wa, wb = a.split(), b.split()
    na, nb = [norm(w) for w in wa], [norm(w) for w in wb]
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, na, nb, autojunk=False).get_opcodes():
        seg = html.escape(" ".join(wb[j1:j2]))
        if not seg:
            continue
        out.append(seg if op == "equal" else f"<mark>{seg}</mark>")
    return " ".join(out)


CSS = """
/* Layout: mesa de revisão de copy. Coluna de leitura, blocos E1–E13 como fichas de revisão, marca-texto nos trechos novos. */
:root{--paper:#f3f4f6;--sheet:#ffffff;--ink:#1c2333;--muted:#5d6576;--rule:#dfe2e8;--accent:#2f4fb5;--hl:#fde68a;--ok:#1f7a4d;--warn:#9a6400;--err:#b42318;--chip:#e8ebf2;
--f-display:'Fraunces',Georgia,serif;--f-text:'Source Serif 4',Georgia,serif;--f-ui:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif;--f-mono:'IBM Plex Mono',ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#12151c;--sheet:#1a1f29;--ink:#e6e9f0;--muted:#9aa3b5;--rule:#2b3240;--accent:#8ea6ff;--hl:#6b5a14;--ok:#5fc48f;--warn:#e3b24f;--err:#ff8a7e;--chip:#252c3a;color-scheme:dark}}
:root[data-theme=dark]{--paper:#12151c;--sheet:#1a1f29;--ink:#e6e9f0;--muted:#9aa3b5;--rule:#2b3240;--accent:#8ea6ff;--hl:#6b5a14;--ok:#5fc48f;--warn:#e3b24f;--err:#ff8a7e;--chip:#252c3a;color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);font:17px/1.65 var(--f-text);margin:0;padding-block:40px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:1080px;margin:0 auto;display:flex;flex-direction:column;gap:12px}
h1{font:600 clamp(1.9rem,4.5vw,2.8rem)/1.1 var(--f-display);margin:0;text-wrap:balance;letter-spacing:-.01em}
h2{font:600 .78rem/1 var(--f-ui);text-transform:uppercase;letter-spacing:.12em;color:var(--muted);margin:40px 0 8px;display:flex;gap:10px;align-items:center}
h2::after{content:"";flex:1;height:1px;background:var(--rule)}
.kicker{font:600 .78rem var(--f-mono);color:var(--accent);letter-spacing:.04em}
.meta{font:.85rem/1.5 var(--f-ui);color:var(--muted);display:flex;flex-wrap:wrap;gap:6px 16px}
.lede{font-size:1.2rem;max-width:64ch;margin:0}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
.card{background:var(--sheet);border:1px solid var(--rule);border-radius:6px;padding:16px 18px;font-size:.98rem}
.card h3{margin:0 0 6px;font:600 .72rem var(--f-ui);text-transform:uppercase;letter-spacing:.1em;color:var(--muted)}
.check{padding:0;margin:0;display:flex;flex-direction:column;gap:4px}.check li{list-style:none;font:.86rem/1.45 var(--f-ui)}
.ok{color:var(--ok)}.warn{color:var(--warn)}.err{color:var(--err)}
.bloco{background:var(--sheet);border:1px solid var(--rule);border-radius:6px;padding:18px 20px;display:grid;grid-template-columns:140px 1fr;gap:18px}
@media (max-width:720px){.bloco{grid-template-columns:1fr;gap:10px}}
.bid{font:.85rem/1.4 var(--f-ui);color:var(--muted)}.bid b{display:block;font:600 1.3rem var(--f-mono);color:var(--ink)}
.badge{display:inline-block;font:600 .68rem var(--f-ui);padding:3px 8px;border-radius:3px;margin-top:8px;text-transform:uppercase;letter-spacing:.08em}
.b-sim{background:var(--accent);color:var(--sheet)}.b-ambientacao{background:var(--chip);color:var(--ink)}.b-nao{border:1px solid var(--ok);color:var(--ok)}
.porque{font:.9rem/1.5 var(--f-ui);color:var(--ink);border-left:2px solid var(--accent);padding:2px 0 2px 12px;margin-bottom:14px;max-width:75ch}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:20px;font-size:.97rem}@media (max-width:720px){.cols{grid-template-columns:1fr}}
.lab{font:600 .68rem var(--f-ui);text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin-bottom:4px}
.orig{color:var(--muted)}mark{background:var(--hl);color:inherit;padding:0 2px;border-radius:2px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
.roteiro{white-space:pre-wrap;background:var(--sheet);border:1px solid var(--rule);border-radius:6px;padding:24px;max-width:72ch}
button{font:600 .85rem var(--f-ui);background:var(--accent);color:var(--sheet);border:0;border-radius:4px;padding:9px 16px;cursor:pointer}
button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
"""


def render_html(d: dict, original_nome: str, erros, avisos, ok) -> str:
    a = d["angulo"]
    B = {b["id"]: b for b in d["blocos"]}
    e = html.escape
    roteiro = "\n\n".join(B[i]["novo"].strip() for i in BLOCOS if B[i].get("novo", "").strip())
    chk = "".join(f'<li class="ok">✓ {e(x)}</li>' for x in ok) + "".join(f'<li class="warn">! {e(x)}</li>' for x in avisos) + "".join(f'<li class="err">✗ {e(x)}</li>' for x in erros)
    blocos = []
    for i in BLOCOS:
        b = B[i]
        if not b.get("original", "").strip() and not b.get("novo", "").strip():
            continue
        m = b.get("mudou", "nao")
        rot = {"sim": "reescrito", "ambientacao": "ambientação", "nao": "mantido"}[m]
        porque = f'<div class="porque">{e(b["porque"])}</div>' if b.get("porque") else ""
        blocos.append(f"""<section class="bloco"><div class="bid"><b>{i}</b>{e(NOMES[i])}<br><span class="badge b-{m}">{rot}</span></div>
<div>{porque}<div class="cols"><div><div class="lab">Original</div><div class="orig">{e(b.get('original',''))}</div></div>
<div><div class="lab">Novo (trechos novos marcados)</div><div>{diff_html(b.get('original',''), b.get('novo',''))}</div></div></div></div></section>""")
    pc = d.get("pecas") or {}
    def peca(rot, it, tipo=True):
        if not isinstance(it, dict):
            return ""
        t = f"<b>{e(it.get('tipo',''))}</b><br>" if tipo and it.get("tipo") else ""
        return f'<div class="card"><h3>{rot} · {e(str(it.get("bloco","")))}</h3>{t}<span class="orig">“{e(it.get("trecho",""))}”</span></div>'
    ben = pc.get("beneficio") or {}
    pecas_html = "" if not pc else (f'<h2>Peças escolhidas antes de escrever</h2><p class="lede">{e(pc.get("nivel",""))}</p><div class="grid2">'
        + peca("Prova principal", pc.get("prova")) + peca("Objeção principal", pc.get("objecao"))
        + peca("Benefício funcional", ben.get("funcional"), False) + peca("Benefício dimensional", ben.get("dimensional"), False)
        + peca("Benefício emocional", ben.get("emocional"), False) + "</div>")
    titulo = f"{d['criativo']} · {a.get('nome','')}"
    return f"""<title>{e(titulo)}</title><meta name="claude:viewport-fit-sides" content="cover"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=IBM+Plex+Mono:wght@600&family=Inter:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap"><style>{CSS}</style><main>
<div class="kicker">TROCA DE ÂNGULO / SEGREDO DA INSULINA</div>
<h1>{e(str(a.get('id')))} · {e(a.get('nome',''))}</h1>
<div class="meta">Criativo: {e(d['criativo'])} · Categoria: {e(a.get('categoria',''))} · Encaixe: {e(a.get('encaixe',''))} · Original: {e(original_nome)} · {datetime.now():%d/%m/%Y %H:%M}</div>
<h2>Como a skill pensou</h2><p class="lede">{e(d['leitura_angulo'])}</p>
<div class="grid2">
<div class="card"><h3>História antes</h3>{e(d['historia_original'])}</div>
<div class="card"><h3>História depois</h3>{e(d['historia_nova'])}</div>
<div class="card"><h3>Fatia mantida</h3>{e(d['fatia'])}</div>
<div class="card"><h3>Validação automática</h3><ul class="check">{chk}</ul></div>
</div>{pecas_html}
<h2>Bloco a bloco</h2>{''.join(blocos)}
<h2>Roteiro final</h2><p><button onclick="navigator.clipboard.writeText(document.getElementById('rt').innerText).then(()=>this.textContent='Copiado')">Copiar roteiro</button></p>
<div class="roteiro" id="rt">{e(roteiro)}</div></main>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("--original", required=True)
    ap.add_argument("--saida", default=None)
    ap.add_argument("--forcar", action="store_true")
    args = ap.parse_args()

    d = json.loads(Path(args.json).read_text(encoding="utf-8"))
    original = Path(args.original).read_text(encoding="utf-8")
    erros, avisos, ok = validar(d, original)

    for x in ok:
        print("OK    ", x)
    for x in avisos:
        print("AVISO ", x)
    for x in erros:
        print("ERRO  ", x)
    if erros and not args.forcar:
        print(f"\n{len(erros)} erro(s). Corrija o JSON e rode de novo.")
        sys.exit(1)

    saida = Path(args.saida) if args.saida else Path(args.json).parent
    saida.mkdir(parents=True, exist_ok=True)
    base = f"{d['criativo']}__ang{d['angulo'].get('id')}"
    B = {b["id"]: b for b in d["blocos"]}
    roteiro = "\n\n".join(B[i]["novo"].strip() for i in BLOCOS if B[i].get("novo", "").strip())
    (saida / f"{base}.txt").write_text(roteiro + "\n", encoding="utf-8")
    (saida / f"{base}.html").write_text(render_html(d, Path(args.original).name, erros, avisos, ok), encoding="utf-8")
    print(f"\nRoteiro:   {(saida / f'{base}.txt').resolve()}")
    print(f"Relatório: {(saida / f'{base}.html').resolve()}")


if __name__ == "__main__":
    main()
