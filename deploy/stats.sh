#!/bin/sh
# Contêiner "stats" (GoAccess) do site Alemão. Roda em loop:
# - a cada 10 min lê /logs/access.log (gravado pelo nginx) e gera o painel /stats/index.html → www.alemaoafiacao.com.br/estatisticas/
#   IP anonimizado (--anonymize-ip), robôs ignorados, sem cookies. O painel fica em /estatisticas/<código>/;
#   o código é criado aqui na 1ª vez (/stats/.token) e fica só no servidor. Para trocar: apagar /stats/.token e reiniciar.
# - 1 vez por dia apaga as linhas com mais de 6 meses (Marco Civil da Internet, art. 15: guardar 6 meses).
export LANG=pt_BR.UTF-8 LC_ALL=pt_BR.UTF-8   # painel em português
LOG=/logs/access.log
[ -s /stats/.token ] || head -c 24 /dev/urandom | base64 | tr -dc 'a-zA-Z0-9' | head -c 24 > /stats/.token
TOKEN=$(cat /stats/.token)
mkdir -p "/stats/$TOKEN"
# limpa painéis de códigos antigos e o painel solto da 1ª versão
for d in /stats/*/; do [ "$d" = "/stats/$TOKEN/" ] || rm -rf "$d"; done
rm -f /stats/index.html /stats/.htpasswd
n=0
while true; do
  if [ -s "$LOG" ]; then
    goaccess "$LOG" --log-format=COMBINED --anonymize-ip --ignore-crawlers --no-query-string \
      --tz=America/Sao_Paulo --html-report-title="Alemão · visitas do site" \
      -o "/stats/$TOKEN/index.tmp.html" >/dev/null 2>&1 && mv "/stats/$TOKEN/index.tmp.html" "/stats/$TOKEN/index.html"
  fi
  if [ $((n % 144)) -eq 0 ] && [ -s "$LOG" ]; then
    corte=$(date -d "@$(( $(date +%s) - 183 * 86400 ))" +%Y%m%d)
    awk -v c="$corte" 'BEGIN{split("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec",m," ");for(i=1;i<=12;i++)M[m[i]]=sprintf("%02d",i)}
      { if (match($0, /\[[0-9][0-9]\/[A-Z][a-z][a-z]\/[0-9][0-9][0-9][0-9]/)) { d=substr($0,RSTART+1,11); k=substr(d,8,4) M[substr(d,4,3)] substr(d,1,2); if (k < c) next } print }' \
      "$LOG" > /logs/.corte && cat /logs/.corte > "$LOG"; rm -f /logs/.corte
  fi
  n=$((n + 1))
  sleep 600
done
