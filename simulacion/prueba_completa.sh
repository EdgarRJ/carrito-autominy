#!/usr/bin/env bash
# Todo de principio a fin, sin ventanas: mapear, navegar a 20 metas y medir. Tarda unos 25 min.
#   ./prueba_completa.sh [nombre]        resultados en ~/carrito_nav/resultados/<nombre>_{mapear,navegar}
#   SOLO_NAVEGAR=1 ./prueba_completa.sh  usa el mapa que ya existe
DIR="$(cd "$(dirname "$0")" && pwd)"; N="${1:-sim_lab}"; R="$HOME/carrito_nav/resultados"
export GUI="${GUI:-false}" RVIZ="${RVIZ:-false}"
espera() { until grep -q -E "$2" "$1" || ! kill -0 "$3" 2>/dev/null; do sleep 3; done; }
if [ -z "$SOLO_NAVEGAR" ]; then
  mkdir -p "$R/${N}_mapear"; rm -f "$R/${N}_mapear"/*
  RES="$R/${N}_mapear" "$DIR/sim.sh" mapear "$N" > "$R/${N}_mapear/log.txt" 2>&1 & P=$!
  espera "$R/${N}_mapear/log.txt" "RECORRIDO TERMINADO|process has died" $P; "$DIR/sim.sh" parar
  /usr/bin/python3 "$DIR/evaluar.py" "$R/${N}_mapear" "$HOME/carrito_nav/mapas/$N"
fi
mkdir -p "$R/${N}_navegar"; rm -f "$R/${N}_navegar"/*
RES="$R/${N}_navegar" "$DIR/sim.sh" navegar "$N" > "$R/${N}_navegar/log.txt" 2>&1 & P=$!
espera "$R/${N}_navegar/log.txt" "ORB-SLAM3 listo|process has died" $P
RES="$R/${N}_navegar" "$DIR/sim.sh" probar "$N" 2>&1 | tee "$R/${N}_navegar/log_metas.txt"
"$DIR/sim.sh" parar
/usr/bin/python3 "$DIR/evaluar.py" "$R/${N}_navegar" "$HOME/carrito_nav/mapas/$N"
