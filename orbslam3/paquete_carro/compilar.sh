#!/usr/bin/env bash
# Compila Pangolin 0.8 + ORB-SLAM3 en el NUC del carro (sin internet).
# Todo queda dentro de ~/orbslam3 (Pangolin se instala en ~/orbslam3/local, nada en /usr).
#   ~/orbslam3/compilar.sh           (los .deb de debs/ se instalan antes, con sudo, desde la laptop)
#   J=2 ~/orbslam3/compilar.sh       menos procesos en paralelo si falta RAM
# Al final crea ~/orbslam3/COMPILADO_OK o ~/orbslam3/COMPILADO_ERROR; la bitácora queda en ~/orbslam3/compilar.log.
B="$HOME/orbslam3"; PREFIX="$B/local"; J="${J:-3}"
rm -f "$B/COMPILADO_OK" "$B/COMPILADO_ERROR"
exec > "$B/compilar.log" 2>&1
set -eE
trap 'echo "!! FALLÓ en la línea $LINENO: $BASH_COMMAND"; date > "$B/COMPILADO_ERROR"' ERR
echo "== inicio $(date)  J=$J"
GEN=""; command -v ninja >/dev/null && GEN="-G Ninja"

echo "== Pangolin"
if [ ! -f "$PREFIX/lib/cmake/Pangolin/PangolinConfig.cmake" ]; then
  cmake -S "$B/Pangolin" -B "$B/Pangolin/build" $GEN -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$PREFIX" -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF -DBUILD_TESTS=OFF \
    -DBUILD_PANGOLIN_PYTHON=OFF
  cmake --build "$B/Pangolin/build" -j"$J"
  cmake --install "$B/Pangolin/build"
fi

cd "$B/ORB_SLAM3"
echo "== DBoW2"
cmake -S Thirdparty/DBoW2 -B Thirdparty/DBoW2/build -DCMAKE_BUILD_TYPE=Release
cmake --build Thirdparty/DBoW2/build -j"$J"
echo "== g2o"
cmake -S Thirdparty/g2o -B Thirdparty/g2o/build -DCMAKE_BUILD_TYPE=Release
cmake --build Thirdparty/g2o/build -j"$J"
echo "== Vocabulario"
[ -f Vocabulary/ORBvoc.txt ] || tar -xf Vocabulary/ORBvoc.txt.tar.gz -C Vocabulary
echo "== ORB_SLAM3"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$PREFIX"
cmake --build build -j"$J"
ls -l lib/libORB_SLAM3.so
echo "== fin $(date)"
date > "$B/COMPILADO_OK"
