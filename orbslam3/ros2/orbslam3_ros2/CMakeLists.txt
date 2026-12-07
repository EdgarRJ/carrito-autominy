cmake_minimum_required(VERSION 3.8)
project(orbslam3_ros2)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# Mismas banderas que ORB-SLAM3 (-march=native): si no coinciden, Eigen crashea por alineación.
add_compile_options(-O3 -march=native -Wno-deprecated-declarations)

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(std_msgs REQUIRED)
find_package(std_srvs REQUIRED)
find_package(cv_bridge REQUIRED)
find_package(message_filters REQUIRED)
find_package(tf2_ros REQUIRED)
find_package(visualization_msgs REQUIRED)
find_package(OpenCV 4 REQUIRED)
find_package(Eigen3 REQUIRED)

# ORB-SLAM3 y Pangolin compilados con ~/orbslam3/compilar.sh
set(ORB_SLAM3_DIR "$ENV{HOME}/orbslam3/ORB_SLAM3" CACHE PATH "Carpeta de ORB_SLAM3 compilado")
set(ORBSLAM3_LOCAL "$ENV{HOME}/orbslam3/local" CACHE PATH "Prefijo donde se instaló Pangolin")
list(APPEND CMAKE_PREFIX_PATH "${ORBSLAM3_LOCAL}")
find_package(Pangolin REQUIRED)

add_executable(rgbd_node src/rgbd_node.cpp)
target_include_directories(rgbd_node PRIVATE
  ${ORB_SLAM3_DIR} ${ORB_SLAM3_DIR}/include ${ORB_SLAM3_DIR}/include/CameraModels
  ${ORB_SLAM3_DIR}/Thirdparty/Sophus ${EIGEN3_INCLUDE_DIR} ${Pangolin_INCLUDE_DIRS})
target_compile_definitions(rgbd_node PRIVATE COMPILEDWITHC11)
target_link_libraries(rgbd_node
  ${ORB_SLAM3_DIR}/lib/libORB_SLAM3.so
  ${ORB_SLAM3_DIR}/Thirdparty/DBoW2/lib/libDBoW2.so
  ${ORB_SLAM3_DIR}/Thirdparty/g2o/lib/libg2o.so
  ${Pangolin_LIBRARIES} ${OpenCV_LIBS} boost_serialization crypto)
# RPATH clásico (no RUNPATH): también aplica a las dependencias indirectas de Pangolin
# (libpango_display -> libpango_windowing). Sin esto: "libpango_windowing.so: cannot open shared object".
target_link_options(rgbd_node PRIVATE "-Wl,--disable-new-dtags")
ament_target_dependencies(rgbd_node rclcpp sensor_msgs nav_msgs geometry_msgs std_msgs std_srvs
  cv_bridge message_filters tf2_ros visualization_msgs)
set_target_properties(rgbd_node PROPERTIES
  BUILD_WITH_INSTALL_RPATH TRUE
  INSTALL_RPATH "${ORB_SLAM3_DIR}/lib;${ORB_SLAM3_DIR}/Thirdparty/DBoW2/lib;${ORB_SLAM3_DIR}/Thirdparty/g2o/lib;${ORBSLAM3_LOCAL}/lib")

install(TARGETS rgbd_node DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch config DESTINATION share/${PROJECT_NAME})
ament_package()
