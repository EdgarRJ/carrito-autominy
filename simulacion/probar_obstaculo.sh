#!/usr/bin/env bash
# Prueba con obstáculo sorpresa: a medio camino aparece una caja que no está en el mapa, y el carro debe rodearla.
#   ./probar_obstaculo.sh [mapa]      resultados en ~/carrito_nav/resultados/sim_obstaculo
DIR="$(cd "$(dirname "$0")" && pwd)"; N="${1:-sim_lab}"; export RES="$HOME/carrito_nav/resultados/sim_obstaculo"
export GUI="${GUI:-false}" RVIZ="${RVIZ:-false}"
mkdir -p "$RES"; rm -f "$RES"/*
"$DIR/sim.sh" navegar "$N" > "$RES/log.txt" 2>&1 & P=$!
until grep -q -E "ORB-SLAM3 listo|process has died" "$RES/log.txt"; do sleep 1; done; sleep 4
METAS="9.0,2.4,0;1.6,3.2,180" "$DIR/sim.sh" probar "$N" > "$RES/log_metas.txt" 2>&1 & T=$!
until grep -q "Plan:" "$RES/log.txt" || ! kill -0 $T; do sleep 0.5; done; sleep 4
"$DIR/sim.sh" obstaculo 4.6 2.45
wait $T
"$DIR/sim.sh" parar
cat "$RES/log_metas.txt"; grep -E "Retrocedo|re-plan|Re-plan|SIN RUTA|abandon" "$RES/log.txt" | cut -c1-150
/usr/bin/python3 "$DIR/evaluar.py" "$RES" "$HOME/carrito_nav/mapas/$N"
