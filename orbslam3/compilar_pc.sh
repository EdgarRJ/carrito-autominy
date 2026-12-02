#!/usr/bin/env bash
# Compila Pangolin 0.8 + ORB-SLAM3 (parchado del carro) en esta PC (Ubuntu 24.04 / Jazzy) sin sudo.
# Mismo layout que en el NUC: ~/orbslam3/{Pangolin,ORB_SLAM3,local}. Bitácora: ~/orbslam3/compilar.log
B="$HOME/orbslam3"; PREFIX="$B/local"; J="${J:-16}"
# Sin conda/pyenv: sus librerías y python chocan con las del sistema y ROS
export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -E 'miniconda3|anaconda|\.pyenv' | paste -sd:)"
unset CONDA_PREFIX PYTHONHOME
export PKG_CONFIG_PATH="$PREFIX/x/usr/lib/x86_64-linux-gnu/pkgconfig:$PREFIX/x/usr/share/pkgconfig:${PKG_CONFIG_PATH:-}"
export CMAKE_PREFIX_PATH="$PREFIX/x/usr:$PREFIX"
rm -f "$B/COMPILADO_OK" "$B/COMPILADO_ERROR"
exec > "$B/compilar.log" 2>&1
set -eE
trap 'echo "!! FALLÓ en la línea $LINENO: $BASH_COMMAND"; date > "$B/COMPILADO_ERROR"' ERR
echo "== inicio $(date)  J=$J"

echo "== Pangolin"
if [ ! -f "$PREFIX/lib/cmake/Pangolin/PangolinConfig.cmake" ]; then
  # GCC 13 ya no incluye <cstdint> de forma indirecta (Pangolin 0.8 lo asume)
  cmake -S "$B/Pangolin" -B "$B/Pangolin/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS="-include cstdint" \
    -DCMAKE_INSTALL_PREFIX="$PREFIX" -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF -DBUILD_TESTS=OFF \
    -DBUILD_PANGOLIN_PYTHON=OFF -DBUILD_PANGOLIN_FFMPEG=OFF -DBUILD_PANGOLIN_REALSENSE=OFF \
    -DBUILD_PANGOLIN_REALSENSE2=OFF -DBUILD_PANGOLIN_OPENNI2=OFF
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
