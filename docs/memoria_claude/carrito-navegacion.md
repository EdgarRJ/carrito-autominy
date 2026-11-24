---
name: carrito-navegacion
description: "navegacion_autonoma (pure pursuit, metrics, xbox teleop) symlinked into ~/ros2_ws; shortcuts nav/metricas/origen0/meta in carrito_env.sh"
metadata:
  type: project
---

On 2026-11-24 the user added `carrito/navegacion_autonoma/` (3 ament_python packages written for Humble/domain 61: autominy_pure_pursuit v6.1, autominy_metrics, autominy_teleop). They're integrated as symlinks in `~/ros2_ws/src/`, built on Jazzy, topics match the cart. Metrics output_dir points to `navegacion_autonoma/resultados`. Aliases are in `carrito_env.sh`, usage is in `navegacion_autonoma/LEEME.md`. Not yet tested on the real cart.

**Why/gotcha:** `autominy_msgs` was built without --symlink-install; a full `colcon build --symlink-install` fails on it, so build with `--packages-select`. Timeouts use receive time, so the cart's ~40 s clock offset is harmless.

Related: [[carrito-hardware]] [[carrito-yolo-setup]]
