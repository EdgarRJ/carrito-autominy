#!/usr/bin/env bash
# Exporta el mapa 3D final desde la base de datos de RTAB-Map (no necesita el carro).
#   ./exportar.sh                 usa rtabmap.db
#   ./exportar.sh mi_mapa.db      usa otra base de datos
# Genera en export/<nombre>_<fecha>/:
#   *_cloud.ply   nube de puntos a color (densa: 1 punto por pixel, voxel 1 cm, hasta 3.5 m)
#   *_mesh.obj    malla con textura (.obj + .mtl + .jpg)
# Abrir con MeshLab o CloudCompare (sudo apt install meshlab cloudcompare).
DIR="$(cd "$(dirname "$0")" && pwd)"
DB="${1:-$DIR/rtabmap.db}"
[ -f "$DB" ] || { echo "No existe $DB"; exit 1; }
NOMBRE="$(basename "${DB%.db}")_$(date +%Y%m%d_%H%M)"
OUT="$DIR/export/$NOMBRE"; mkdir -p "$OUT"

echo "== Nube de puntos densa..."
rtabmap-export --cloud --decimation 1 --voxel 0.01 --max_range 3.5 --noise_radius 0.05 --noise_k 5 \
  --output nube --output_dir "$OUT" "$DB" 2>&1 | grep -E 'Saving|points\)|rror' | tail -2
echo "== Malla con textura..."
rtabmap-export --mesh --texture --decimation 2 --voxel 0.01 --max_range 3.5 --texture_size 4096 \
  --output malla --output_dir "$OUT" "$DB" 2>&1 | grep -E 'Saved obj|vertices|rror' | tail -2
echo "== Trayectoria..."
rtabmap-export --poses --output trayectoria --output_dir "$OUT" "$DB" >/dev/null 2>&1
python3 - "$OUT/trayectoria_poses.txt" <<'EOF'
import sys, numpy as np
A = np.loadtxt(sys.argv[1], comments='#')
A = A.reshape(-1, A.shape[-1])
d = np.linalg.norm(np.diff(A[:, 1:4], axis=0), axis=1).sum() if len(A) > 1 else 0
print(f"   {len(A)} cuadros clave, el carro recorrió {d:.2f} m")
if d < 1.0:
    print("   OJO: recorrió menos de 1 m; el mapa será como una foto panorámica desde un punto.")
EOF
echo "Listo: $OUT"
ls -lh "$OUT" | awk 'NR>1{print "   "$5"  "$9}'
