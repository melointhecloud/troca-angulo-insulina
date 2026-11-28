---
name: troca-angulo-insulina
description: Use when the user sends a Segredo da Insulina ad creative (novelinha script as .txt or .mp4) and asks to change its angle ("trocar ângulo", "muda pro ângulo 12", "ângulo inimigo comum"), or wants several creatives re-angled in batch.
---

# Troca de ângulo: Segredo da Insulina

Recebe um criativo (novelinha) e um ângulo da biblioteca. Devolve um roteiro NOVO contado por aquele ângulo, com o mesmo esqueleto invisível, o mesmo mecanismo, a mesma solução, o mesmo CTA e a mesma fatia de público. Mais um relatório HTML explicando cada troca.

**Princípio:** o ângulo é a LENTE pela qual a história é contada. A história pode mudar inteira (personagens, situação, evento). O esqueleto, o mecanismo, a solução, o CTA e a fatia NÃO mudam. Trocar só palavras é falha; mexer no mecanismo é falha.

## Definições (não misture)
- **Fatia (FIXA):** o perfil da protagonista: mulher 40+ que já tentou de tudo, tem uma data/evento onde vai ser vista. Ver `references/oferta.md`.
- **Esqueleto (FIXO):** blocos E1–E13, mesma ordem e função. Ver `references/esqueleto.md`.
- **Blocos fixos (LITERAIS):** E7 mecanismo, E8 solução, frases de CTA do E13. Copie do original; troque só nomes de personagem.
- **Ângulo (O QUE MUDA):** gancho, a história de E2–E4, a ponte antes do E7, o clímax E11, a abertura e a frase final do E13. Blocos de "ambientação" (E5, E6, E9, E10, E12) mantêm a lógica e se adaptam à história nova.

## Entradas
- `criativo`: .txt ou .mp4. Se .mp4: `python3 scripts/transcrever.py <video>` (precisa de ELEVENLABS_API_KEY; sem ela, peça o .txt).
- `angulo`: ID (1–78) ou nome. Ache em `references/angulos.md` (`grep -n '^## 22 '` ou pelo nome).
- `saida`: padrão `saida/` ao lado do criativo.
Faltou criativo ou ângulo? Pergunte só o que falta.

## Processo
1. **Leia** `references/aprendizados.md` (correções do Rafael: mandam em tudo, menos E7/E8/CTA/proibições), `references/oferta.md`, `references/esqueleto.md`, `references/persuasao.md` e a entrada do ângulo em `references/angulos.md`. Se `references/exemplos/` tiver gabarito do mesmo ângulo ou formato, leia 1. Leia 1 criativo de `references/criativos-referencia/` do mesmo formato (monólogo: 02 ou 03; diálogo: 01) para calibrar o tom.
2. **Encaixe do ângulo.** `FATO` sem o fato em oferta.md → pare e diga qual fato falta (em lote: pule com uma linha). `ADAPTAR` → siga a nota à risca.
3. **Segmente o original** em E1–E13, copiando o texto LITERALMENTE (o validador exige 97%+ de fidelidade). Bloco que o original não tem fica `""`.
4. **Escolha as peças (antes de escrever).** Pela categoria do ângulo, ache o nível de consciência e onde o ângulo pesa (persuasao.md §2). Escolha UMA prova principal e UMA objeção principal que combinem com essa parte (§3). Lote com o mesmo ângulo: varie prova e objeção entre os criativos.
5. **Escolha a história nova.** Pergunte: "que situação, dentro da fatia, PROVA esse ângulo melhor?" Às vezes a história original já serve e só a lente muda; outras vezes uma história nova é mais forte. Decida e justifique em `historia_nova`.
6. **Reescreva** bloco a bloco seguindo a tabela do esqueleto. O ângulo tem que aparecer em E1, E2–E4, na ponte antes do E7 e em E11/E13. A prova fica colada na alegação; a objeção principal ganha uma fala a mais; as 3 camadas de benefício aparecem. Cada função (problema, causa, consequência, o que resolve) cabe em 1–3 frases faladas. Uma causa só: a insulina. E5 nomeia o método e por que falhou. Mantenha formato (monólogo ou diálogo), tom falado e tamanho parecido (mire ~100%, nunca fora de 85–115% das palavras). Dor + história: toda cena emocional do original continua, adaptada à lente; corte só repetição e explicação.
7. **Escreva o JSON** (formato abaixo) em `<saida>/<nome>__ang<ID>.json`.
8. **Valide e gere:** `python3 scripts/finalizar.py <json> --original <criativo.txt> --saida <saida>`. Deu ERRO? Corrija o JSON e rode de novo até passar. Nunca use `--forcar` sem o usuário pedir.
9. **Entregue:** mostre o roteiro final no chat + caminho do .txt e do .html. Se a ferramenta Artifact existir, publique o .html como artifact e dê o link; senão, diga para abrir o .html no navegador.

## Formato do JSON
```json
{
  "criativo": "03_festa-40",
  "angulo": {"id": 3, "nome": "Inimigo comum", "categoria": "Problema", "encaixe": "OK"},
  "leitura_angulo": "2-4 frases: o que o ângulo faz e como virou lente nesta história.",
  "fatia": "Perfil mantido, em 1 frase.",
  "historia_original": "1 frase.",
  "historia_nova": "1 frase + por que essa história prova o ângulo.",
  "pecas": {
    "nivel": "Problema · consciente do problema (onde pesa: E1–E5)",
    "prova": {"tipo": "Contraprova das alternativas", "bloco": "E5", "trecho": "trecho LITERAL do novo"},
    "objecao": {"tipo": "Já tentei de tudo e nada funcionou", "bloco": "E7", "trecho": "trecho LITERAL do novo"},
    "beneficio": {
      "funcional": {"bloco": "E10", "trecho": "..."},
      "dimensional": {"bloco": "E11", "trecho": "..."},
      "emocional": {"bloco": "E13", "trecho": "..."}
    }
  },
  "blocos": [
    {"id": "E1", "original": "texto literal", "novo": "texto novo", "mudou": "sim", "porque": "o que mudou e por quê, ligado ao ângulo"},
    "... E2 a E13, todos, em ordem. mudou = sim | ambientacao | nao"
  ]
}
```
Cada `trecho` de `pecas` precisa existir no `novo` do bloco citado (o validador confere, com 4+ palavras). O roteiro .txt é a junção dos `novo` (um parágrafo por bloco). Não escreva o .txt à mão.

## Erros comuns
| Erro | Correção |
|---|---|
| Trocar sinônimos e chamar de ângulo novo | O validador barra se E1–E4 ficarem >50% iguais. Reescreva a cena, não as palavras. |
| "Melhorar" o mecanismo ou a solução pro ângulo caber | E7/E8 são literais. O ângulo entra na PONTE (falas antes e depois). |
| Inventar resultado com número ("perdi 8 kg em 21 dias") | Progressão só por sensação e roupa. |
| Inventar fato (estudo, prazo, escassez, credencial) | Ângulo FATO sem fato = parar e avisar. |
| Mudar o CTA ou o formato (monólogo↔diálogo) | CTA palavra por palavra; formato igual ao original. |
| Cortar cenas emocionais pra "bater na dor" | Dor + história. Cena de dor do original fica, com a lente do ângulo dentro dela. |
| Texto "escrito" demais | Fala de mulher comum: frases curtas, "tava", "pra", diálogos entre aspas, cenas concretas. |
| Trocar a fatia (ex.: protagonista de 25 anos, homem) | A protagonista é sempre da fatia em oferta.md. |
| Empilhar provas e objeções | Um argumento por anúncio: 1 prova, 1 objeção principal. |
| Prova do tipo errado pra parte | Depoimento/prova social só em ângulo de produto. Estatística e estudo: não temos fonte, não use. |
| Urgência/escassez sem motivo real | Só fatos de oferta.md. O teste gratuito já é a oferta. |
| Segunda causa biológica (tireoide, cortisol, menopausa) | Uma causa só: a insulina. |
| E5 só lista o que ela tentou | Diga o método e por que falhou: a insulina trancou. |
| Bloco que explica em vez de mostrar | Uma função, 1–3 frases faladas. A cena fica; a aula sai. |

## Quando o Rafael corrigir ou aprovar
Correção ("isso ficou ruim", "nunca faça X", "prefiro Y"): aplique no roteiro E registre a regra em `references/aprendizados.md` (formato no topo do arquivo), com o porquê e o exemplo ruim → bom. Aprovação de um roteiro como gabarito: copie o JSON para `references/exemplos/<criativo>__ang<ID>.json` e cite em aprendizados.md. Confirme com ele em 1 linha o que foi registrado.

## Lote (vários criativos)
- Poucos (até ~5): processe um por um nesta conversa, repetindo o Processo completo para cada.
- Muitos: `bash scripts/lote.sh <pasta> <angulo> [saida]` ou `bash scripts/lote.sh plano.csv [saida]` (CSV `arquivo;angulo`). Cada criativo roda num `claude -p` separado, com contexto limpo.
