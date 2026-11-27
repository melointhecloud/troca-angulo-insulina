# troca-angulo-insulina

Skill do Claude Code que pega um criativo (novelinha) do Segredo da Insulina e reescreve por um ângulo da biblioteca (1–78). O esqueleto, o mecanismo, a solução, o CTA e a fatia de público continuam iguais. Gera o roteiro `.txt` e um relatório `.html` que explica cada troca.

## Instalar

Precisa: [Claude Code](https://claude.com/claude-code), `git`, `python3`.
Opcional (só para criativo em .mp4): `ffmpeg` e a variável `ELEVENLABS_API_KEY`.

```bash
git clone https://github.com/melointhecloud/troca-angulo-insulina.git ~/.claude/skills/troca-angulo-insulina
```

Abra o Claude Code em qualquer pasta e digite `/troca-angulo-insulina`.

## Usar

```
/troca-angulo-insulina ângulo: contra-intuitivo
```
Depois cole o roteiro (ou passe o caminho do .txt / .mp4). Para teste A/B, peça "faz 3 versões A/B".

Lote: `bash ~/.claude/skills/troca-angulo-insulina/scripts/lote.sh <pasta> <angulo>`.

## Como a skill aprende

Corrija o roteiro na conversa ("isso ficou ruim", "nunca faça X"). A skill aplica a correção e grava a regra em `references/aprendizados.md`. Roteiro aprovado vira gabarito em `references/exemplos/`.

## Atualizar

```bash
git -C ~/.claude/skills/troca-angulo-insulina pull
```

## Estrutura

- `SKILL.md`: o processo
- `references/`: oferta, esqueleto E1–E13, persuasão, biblioteca de ângulos, aprendizados, criativos de referência
- `scripts/finalizar.py`: validador + gerador do .txt/.html
- `scripts/transcrever.py`: .mp4 → .txt (ElevenLabs)
- `scripts/lote.sh`: vários criativos de uma vez
