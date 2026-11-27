#!/usr/bin/env bash
# Roda a troca de ângulo em vários criativos, um processo do Claude por arquivo (contexto limpo em cada um).
#
# Uso:
#   lote.sh <pasta-de-criativos> <angulo> [pasta-saida]
#   lote.sh <arquivo-plano.csv> [pasta-saida]      # CSV: arquivo;angulo (um por linha)
#
# Exemplos:
#   lote.sh entrada/ 3
#   lote.sh plano.csv saida/
set -uo pipefail

if [[ $# -lt 1 ]]; then sed -n 2,10p "$0"; exit 2; fi

jobs=()
if [[ -f "$1" && "$1" == *.csv ]]; then
  SAIDA="${2:-saida}"
  while IFS=';' read -r arq ang; do
    [[ -z "${arq// }" || "$arq" == \#* ]] && continue
    jobs+=("$arq|$ang")
  done < "$1"
else
  [[ $# -lt 2 ]] && { echo "Falta o ângulo."; exit 2; }
  SAIDA="${3:-saida}"
  shopt -s nullglob nocaseglob
  for f in "$1"/*.txt "$1"/*.mp4; do jobs+=("$f|$2"); done
fi

mkdir -p "$SAIDA"
ok=0; falha=0
for j in "${jobs[@]}"; do
  arq="${j%%|*}"; ang="${j##*|}"
  echo "▶ $arq  →  ângulo $ang"
  if claude -p "Use a skill troca-angulo-insulina. Criativo: $arq. Ângulo: $ang. Saída: $SAIDA. Lote: não faça perguntas; se o ângulo for FATO sem fato disponível, pule e explique em uma linha. Antes de escolher as peças, leia o campo pecas dos .json do mesmo ângulo já em $SAIDA e use prova e objeção diferentes deles." \
       --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Bash(python3:*),Bash(ffmpeg:*)" \
       > "$SAIDA/$(basename "${arq%.*}")__ang${ang}.log" 2>&1; then
    ok=$((ok+1)); echo "  ✓"
  else
    falha=$((falha+1)); echo "  ✗ (ver log em $SAIDA)"
  fi
done
echo "Concluído: $ok ok, $falha com falha. Saída em $SAIDA/"
