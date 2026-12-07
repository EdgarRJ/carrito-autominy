// Nodo ROS 2 (Humble) para ORB-SLAM3 RGB-D en el carro AutoMiny.
//
// Entradas:  color (rgb8) + profundidad alineada al color (16UC1, mm) + camera_info (intrínsecos).
// Salidas:   ~/odom   nav_msgs/Odometry  pose de base_link en el frame orb_map (para el EKF)
//            ~/path   nav_msgs/Path      trayectoria (decimada, para RViz)
//            ~/state  std_msgs/Int32     estado de seguimiento de ORB-SLAM3 (2 = OK)
//            ~/imagen/compressed  sensor_msgs/CompressedImage  lo que ve ORB-SLAM3: todos los puntos ORB de la foto
//                     (grises), los que sigue del mapa (color = distancia, con la línea de su movimiento) y su estado.
//            ~/mapa_puntos  sensor_msgs/PointCloud2  los puntos 3D del mapa de ORB-SLAM3 (en orb_map)
//            ~/mapa_3d      visualization_msgs/MarkerArray  keyframes (cámaras azules), grafo de covisibilidad y árbol
//                     (verde), cierres de lazo (rojo), cámara actual (verde) y puntos que ve ahora (rojo)
//            Todo eso se arma solo si alguien lo está viendo (./carro.sh slam, ./carro.sh rviz3d).
// Servicios: ~/localization_mode (SetBool)  true = solo localizar (no agrega keyframes)
//            ~/reset (Trigger)              reinicia el mapa activo
//
// Frames: ORB-SLAM3 usa como mundo el frame óptico de la primera imagen. Aquí se re-expresa para que
// orb_map coincida con base_link en ese primer instante:  T_mb = T_bc * T_wc * T_bc^-1
// (T_bc = base_link -> frame óptico de la cámara, leído de TF o de los parámetros de respaldo).
// No se publica TF por defecto: el EKF del carro ya publica map->odom.

#include <chrono>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <memory>
#include <string>
#include <unistd.h>
#include <unordered_map>
#include <cmath>

#include <Eigen/Geometry>
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>
#if __has_include(<cv_bridge/cv_bridge.hpp>)
#include <cv_bridge/cv_bridge.hpp>
#else
#include <cv_bridge/cv_bridge.h>
#endif
#include <message_filters/subscriber.h>
#include <message_filters/sync_policies/approximate_time.h>
#include <message_filters/synchronizer.h>
#include <geometry_msgs/msg/transform_stamped.hpp>
#include <nav_msgs/msg/odometry.hpp>
#include <nav_msgs/msg/path.hpp>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/camera_info.hpp>
#include <sensor_msgs/msg/compressed_image.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <sensor_msgs/msg/point_cloud2.hpp>
#include <sensor_msgs/point_cloud2_iterator.hpp>
#include <std_msgs/msg/int32.hpp>
#include <std_srvs/srv/set_bool.hpp>
#include <std_srvs/srv/trigger.hpp>
#include <tf2_ros/buffer.h>
#include <tf2_ros/transform_broadcaster.h>
#include <tf2_ros/transform_listener.h>
#include <visualization_msgs/msg/marker_array.hpp>

#include "KeyFrame.h"
#include "Map.h"
#include "MapPoint.h"
#include "System.h"

using sensor_msgs::msg::Image;
using SyncPolicy = message_filters::sync_policies::ApproximateTime<Image, Image>;

class OrbSlam3Rgbd : public rclcpp::Node
{
public:
  OrbSlam3Rgbd() : Node("orbslam3")
  {
    const std::string home = std::getenv("HOME") ? std::getenv("HOME") : "/tmp";
    voc_ = declare_parameter("vocabulary", home + "/orbslam3/ORB_SLAM3/Vocabulary/ORBvoc.txt");
    color_topic_ = declare_parameter("color_topic", std::string("/sensors/camera/color/image_raw"));
    depth_topic_ = declare_parameter("depth_topic", std::string("/sensors/camera/aligned_depth_to_color/image_raw"));
    info_topic_ = declare_parameter("camera_info_topic", std::string("/sensors/camera/color/camera_info"));
    map_frame_ = declare_parameter("map_frame", std::string("orb_map"));
    base_frame_ = declare_parameter("base_frame", std::string("base_link"));
    camera_frame_ = declare_parameter("camera_frame", std::string("camera_color_optical_frame"));
    // Respaldo si no hay TF base_link->cámara: pose de camera_link (convención ROS: x adelante, z arriba)
    // como x y z (m) roll pitch yaw (rad). Del URDF: ~0.25 m de alto, inclinada 0.2 rad hacia abajo.
    fallback_bc_ = declare_parameter("fallback_base_to_camera_link",
                                     std::vector<double>{0.02, 0.0, 0.26, 0.0, 0.2, 0.0});
    tf_wait_s_ = declare_parameter("tf_wait_s", 5.0);
    data_dir_ = declare_parameter("data_dir", home + "/orbslam3/datos");
    atlas_load_ = declare_parameter("atlas_load", std::string(""));  // nombre sin .osa, dentro de data_dir
    atlas_save_ = declare_parameter("atlas_save", std::string(""));  // idem; se guarda al cerrar el nodo
    localization_only_ = declare_parameter("localization_only", false);
    publish_tf_ = declare_parameter("publish_tf", false);  // orb_map -> orb_base_link (solo depuración)
    use_viewer_ = declare_parameter("use_viewer", false);
    // Parámetros ORB / profundidad
    n_features_ = declare_parameter("orb_features", 1250);
    scale_factor_ = declare_parameter("orb_scale_factor", 1.2);
    n_levels_ = declare_parameter("orb_levels", 8);
    ini_fast_ = declare_parameter("orb_ini_fast", 20);
    min_fast_ = declare_parameter("orb_min_fast", 7);
    baseline_ = declare_parameter("depth_baseline", 0.05);  // D435: 50 mm
    th_depth_ = declare_parameter("th_depth", 60.0);        // cerca/lejos = baseline * th_depth = 3 m
    depth_factor_ = declare_parameter("depth_map_factor", 1000.0);
    fps_ = declare_parameter("fps", 15);
    // Un cierre de lazo falso deforma todo el mapa (pasó en la simulación, ver simulacion/LEEME.md)
    loop_closing_ = declare_parameter("loop_closing", true);
    // Diferencia máxima entre la foto y la profundidad. Si se pierde un cuadro, ApproximateTime juntaba la foto
    // con la profundidad del cuadro vecino (66 ms): girando a 0.4 rad/s son ~16 pixeles de desfase.
    sync_max_ms_ = declare_parameter("sync_max_ms", 25.0);
    // En el carro, una suscripción "best effort" a imágenes crudas se quedaba muda a ratos (ver LEEME_CARRITO.md §5)
    image_reliable_ = declare_parameter("image_reliable", false);
    // Imagen con los puntos de ORB-SLAM3 para verla en la laptop (JPEG, ~40 kB). 0 = nunca.
    debug_image_hz_ = declare_parameter("debug_image_hz", 5.0);
    // Mapa 3D para RViz: puntos y grafo cada 1/map_viz_hz s (pesa ~16 bytes por punto por el WiFi); 0 = nunca.
    map_viz_hz_ = declare_parameter("map_viz_hz", 0.5);
    map_viz_max_points_ = declare_parameter("map_viz_max_points", 15000);

    std::filesystem::create_directories(data_dir_);

    auto latched = rclcpp::QoS(1).transient_local();
    odom_pub_ = create_publisher<nav_msgs::msg::Odometry>("~/odom", 10);
    path_pub_ = create_publisher<nav_msgs::msg::Path>("~/path", latched);
    state_pub_ = create_publisher<std_msgs::msg::Int32>("~/state", 10);
    img_pub_ = create_publisher<sensor_msgs::msg::CompressedImage>("~/imagen/compressed", rclcpp::SensorDataQoS());
    cloud_pub_ = create_publisher<sensor_msgs::msg::PointCloud2>("~/mapa_puntos", rclcpp::QoS(1));
    graph_pub_ = create_publisher<visualization_msgs::msg::MarkerArray>("~/mapa_3d", rclcpp::QoS(5));
    tf_buffer_ = std::make_shared<tf2_ros::Buffer>(get_clock());
    tf_listener_ = std::make_shared<tf2_ros::TransformListener>(*tf_buffer_);
    if (publish_tf_) tf_pub_ = std::make_unique<tf2_ros::TransformBroadcaster>(*this);

    info_sub_ = create_subscription<sensor_msgs::msg::CameraInfo>(
      info_topic_, rclcpp::SensorDataQoS(),
      [this](sensor_msgs::msg::CameraInfo::ConstSharedPtr m) { info_ = m; });

    srv_loc_ = create_service<std_srvs::srv::SetBool>(
      "~/localization_mode",
      [this](const std::shared_ptr<std_srvs::srv::SetBool::Request> req,
             std::shared_ptr<std_srvs::srv::SetBool::Response> res) {
        if (!slam_) { res->success = false; res->message = "ORB-SLAM3 aún no arranca"; return; }
        if (req->data) slam_->ActivateLocalizationMode(); else slam_->DeactivateLocalizationMode();
        res->success = true;
        res->message = req->data ? "modo localización" : "modo mapeo";
        RCLCPP_INFO(get_logger(), "%s", res->message.c_str());
      });
    srv_reset_ = create_service<std_srvs::srv::Trigger>(
      "~/reset",
      [this](const std::shared_ptr<std_srvs::srv::Trigger::Request>,
             std::shared_ptr<std_srvs::srv::Trigger::Response> res) {
        if (!slam_) { res->success = false; res->message = "ORB-SLAM3 aún no arranca"; return; }
        slam_->ResetActiveMap();
        path_.poses.clear();
        res->success = true; res->message = "mapa activo reiniciado";
      });

    start_timer_ = create_wall_timer(std::chrono::milliseconds(200), [this] { try_start(); });
    RCLCPP_INFO(get_logger(), "Esperando camera_info en %s ...", info_topic_.c_str());
  }

  ~OrbSlam3Rgbd() override { shutdown(); }

  void shutdown()
  {
    if (!slam_ || closed_) return;
    closed_ = true;
    RCLCPP_INFO(get_logger(), "Cerrando ORB-SLAM3 (guardando atlas/trayectorias en %s)", data_dir_.c_str());
    slam_->Shutdown();
    const std::string stamp = std::to_string(std::time(nullptr));
    slam_->SaveTrajectoryTUM(data_dir_ + "/trayectoria_camara_" + stamp + ".txt");
    slam_->SaveKeyFrameTrajectoryTUM(data_dir_ + "/trayectoria_keyframes_" + stamp + ".txt");
    base_traj_.close();
  }

private:
  bool lookup_base_to_cam()
  {
    try {
      auto t = tf_buffer_->lookupTransform(base_frame_, camera_frame_, tf2::TimePointZero);
      const auto &q = t.transform.rotation;
      const auto &p = t.transform.translation;
      T_bc_ = Eigen::Isometry3d::Identity();
      T_bc_.linear() = Eigen::Quaterniond(q.w, q.x, q.y, q.z).toRotationMatrix();
      T_bc_.translation() = Eigen::Vector3d(p.x, p.y, p.z);
      RCLCPP_INFO(get_logger(), "TF %s->%s: t=(%.3f %.3f %.3f)", base_frame_.c_str(), camera_frame_.c_str(),
                  p.x, p.y, p.z);
      return true;
    } catch (const tf2::TransformException &) {
      return false;
    }
  }

  void try_start()
  {
    if (!info_) return;
    if (!tf_ok_) {
      if (tf_wait_start_.nanoseconds() == 0) tf_wait_start_ = now();
      tf_ok_ = lookup_base_to_cam();
      if (!tf_ok_ && (now() - tf_wait_start_).seconds() < tf_wait_s_) return;
      if (!tf_ok_) {
        const auto &f = fallback_bc_;
        // camera_link -> frame óptico: rpy (-pi/2, 0, -pi/2) (z adelante, x derecha, y abajo)
        const Eigen::Isometry3d T_link_opt(Eigen::AngleAxisd(-M_PI / 2, Eigen::Vector3d::UnitZ()) *
                                           Eigen::AngleAxisd(-M_PI / 2, Eigen::Vector3d::UnitX()));
        T_bc_ = Eigen::Translation3d(f[0], f[1], f[2]) *
                Eigen::AngleAxisd(f[5], Eigen::Vector3d::UnitZ()) *
                Eigen::AngleAxisd(f[4], Eigen::Vector3d::UnitY()) *
                Eigen::AngleAxisd(f[3], Eigen::Vector3d::UnitX()) * T_link_opt;
        RCLCPP_WARN(get_logger(), "Sin TF %s->%s; uso fallback_base_to_camera_link", base_frame_.c_str(),
                    camera_frame_.c_str());
        tf_ok_ = true;
      }
    }
    start_timer_->cancel();

    const std::string settings = write_settings(*info_);
    // ORB-SLAM3 guarda/carga el atlas como "./<nombre>.osa": se trabaja dentro de data_dir.
    if (chdir(data_dir_.c_str()) != 0) RCLCPP_WARN(get_logger(), "No pude entrar a %s", data_dir_.c_str());
    RCLCPP_INFO(get_logger(), "Arrancando ORB-SLAM3 (carga del vocabulario ~10 s)...");
    slam_ = std::make_unique<ORB_SLAM3::System>(voc_, settings, ORB_SLAM3::System::RGBD, use_viewer_);
    if (localization_only_ && !atlas_load_.empty()) {
      const int n = slam_->LocalizeInLoadedMap();  // parche [carrito] en ORB-SLAM3
      RCLCPP_INFO(get_logger(), "Atlas '%s' cargado: %d keyframes; relocalizando en ese mapa...", atlas_load_.c_str(), n);
    } else if (localization_only_) {
      slam_->ActivateLocalizationMode();
    }

    base_traj_.open(data_dir_ + "/trayectoria_base_" + std::to_string(std::time(nullptr)) + ".txt");
    base_traj_ << "# timestamp x y z qx qy qz qw  (base_link en orb_map, formato TUM)\n";

    auto qos = rmw_qos_profile_sensor_data;
    qos.depth = 5;
    if (image_reliable_) qos.reliability = RMW_QOS_POLICY_RELIABILITY_RELIABLE;
    color_sub_.subscribe(this, color_topic_, qos);
    depth_sub_.subscribe(this, depth_topic_, qos);
    sync_ = std::make_shared<message_filters::Synchronizer<SyncPolicy>>(SyncPolicy(10), color_sub_, depth_sub_);
    sync_->setMaxIntervalDuration(rclcpp::Duration::from_seconds(sync_max_ms_ * 1e-3));
    sync_->registerCallback(&OrbSlam3Rgbd::on_rgbd, this);
    RCLCPP_INFO(get_logger(), "ORB-SLAM3 listo. color=%s depth=%s", color_topic_.c_str(), depth_topic_.c_str());
  }

  std::string write_settings(const sensor_msgs::msg::CameraInfo &ci)
  {
    const std::string path = data_dir_ + "/orbslam3_rgbd_generado.yaml";
    const bool rgb = true;  // la RealSense publica rgb8
    std::ofstream f(path);
    // Siempre con punto decimal: ORB-SLAM3 aborta ("must be a real number") si lee 1000 en vez de 1000.0
    f << std::fixed << std::setprecision(6);
    f << "%YAML:1.0\n"
      << "File.version: \"1.0\"\n"
      << "Camera.type: \"PinHole\"\n"
      << "Camera1.fx: " << ci.k[0] << "\nCamera1.fy: " << ci.k[4] << "\n"
      << "Camera1.cx: " << ci.k[2] << "\nCamera1.cy: " << ci.k[5] << "\n";
    const double d[5] = {ci.d.size() > 0 ? ci.d[0] : 0.0, ci.d.size() > 1 ? ci.d[1] : 0.0,
                         ci.d.size() > 2 ? ci.d[2] : 0.0, ci.d.size() > 3 ? ci.d[3] : 0.0,
                         ci.d.size() > 4 ? ci.d[4] : 0.0};
    f << "Camera1.k1: " << d[0] << "\nCamera1.k2: " << d[1] << "\nCamera1.p1: " << d[2]
      << "\nCamera1.p2: " << d[3] << "\n";
    if (d[4] != 0.0) f << "Camera1.k3: " << d[4] << "\n";
    f << "Camera.width: " << ci.width << "\nCamera.height: " << ci.height << "\n"
      << "Camera.fps: " << fps_ << "\nCamera.RGB: " << (rgb ? 1 : 0) << "\n"
      << "Stereo.ThDepth: " << th_depth_ << "\nStereo.b: " << baseline_ << "\n"
      << "RGBD.DepthMapFactor: " << depth_factor_ << "\n"
      << "ORBextractor.nFeatures: " << n_features_ << "\nORBextractor.scaleFactor: " << scale_factor_ << "\n"
      << "ORBextractor.nLevels: " << n_levels_ << "\nORBextractor.iniThFAST: " << ini_fast_ << "\n"
      << "ORBextractor.minThFAST: " << min_fast_ << "\n"
      << "Viewer.KeyFrameSize: 0.05\nViewer.KeyFrameLineWidth: 1.0\nViewer.GraphLineWidth: 0.9\n"
      << "Viewer.PointSize: 2.0\nViewer.CameraSize: 0.08\nViewer.CameraLineWidth: 3.0\n"
      << "Viewer.ViewpointX: 0.0\nViewer.ViewpointY: -0.7\nViewer.ViewpointZ: -3.5\nViewer.ViewpointF: 500.0\n";
    if (!loop_closing_) f << "loopClosing: 0\n";
    if (!atlas_load_.empty()) f << "System.LoadAtlasFromFile: \"" << atlas_load_ << "\"\n";
    if (!atlas_save_.empty()) f << "System.SaveAtlasToFile: \"" << atlas_save_ << "\"\n";
    RCLCPP_INFO(get_logger(), "Configuración: %s (fx=%.1f fy=%.1f cx=%.1f cy=%.1f %ux%u)", path.c_str(), ci.k[0],
                ci.k[4], ci.k[2], ci.k[5], ci.width, ci.height);
    return path;
  }

  void on_rgbd(const Image::ConstSharedPtr &color, const Image::ConstSharedPtr &depth)
  {
    cv_bridge::CvImageConstPtr c, dimg;
    try {
      c = cv_bridge::toCvShare(color, "rgb8");
      dimg = cv_bridge::toCvShare(depth, depth->encoding);
    } catch (const cv_bridge::Exception &e) {
      RCLCPP_ERROR_THROTTLE(get_logger(), *get_clock(), 2000, "cv_bridge: %s", e.what());
      return;
    }
    const double t = rclcpp::Time(color->header.stamp).seconds();
    const auto t0 = std::chrono::steady_clock::now();
    Sophus::SE3f Tcw = slam_->TrackRGBD(c->image, dimg->image, t);
    const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    const int state = slam_->GetTrackingState();

    std_msgs::msg::Int32 s; s.data = state; state_pub_->publish(s);
    if (state != last_state_) {
      RCLCPP_INFO(get_logger(), "Estado ORB-SLAM3: %d (%s)", state, state_name(state));
      last_state_ = state;
    }
    RCLCPP_INFO_THROTTLE(get_logger(), *get_clock(), 10000, "TrackRGBD %.1f ms, estado %s", ms, state_name(state));
    const bool tracking_ok = state == 2 || state == 5;
    if (tracking_ok) update_map_ptr();
    publish_debug_image(color, c->image, dimg->image, state, ms);
    publish_map_3d(color->header.stamp, tracking_ok, Tcw);
    if (!tracking_ok) return;  // solo OK / OK_KLT

    // Pose del frame óptico en el mundo ORB y re-expresión para base_link en orb_map
    Eigen::Isometry3d T_wc(Tcw.inverse().matrix().cast<double>());
    Eigen::Isometry3d T_mb = T_bc_ * T_wc * T_bc_.inverse();
    Eigen::Quaterniond q(T_mb.rotation());
    q.normalize();
    const auto &p = T_mb.translation();

    nav_msgs::msg::Odometry o;
    o.header.stamp = color->header.stamp;
    o.header.frame_id = map_frame_;
    o.child_frame_id = base_frame_;
    o.pose.pose.position.x = p.x(); o.pose.pose.position.y = p.y(); o.pose.pose.position.z = p.z();
    o.pose.pose.orientation.x = q.x(); o.pose.pose.orientation.y = q.y();
    o.pose.pose.orientation.z = q.z(); o.pose.pose.orientation.w = q.w();
    // Covarianza nominal (x y z roll pitch yaw); el EKF la usa para pesar ORB contra odometría/IMU.
    const double cov[6] = {0.02 * 0.02, 0.02 * 0.02, 0.05 * 0.05, 0.03 * 0.03, 0.03 * 0.03, 0.02 * 0.02};
    for (int i = 0; i < 6; ++i) o.pose.covariance[i * 7] = cov[i];
    odom_pub_->publish(o);

    base_traj_ << std::fixed << t << " " << p.x() << " " << p.y() << " " << p.z() << " " << q.x() << " " << q.y()
               << " " << q.z() << " " << q.w() << "\n";

    if (publish_tf_) {
      geometry_msgs::msg::TransformStamped tf;
      tf.header = o.header;
      tf.child_frame_id = "orb_" + base_frame_;
      tf.transform.translation.x = p.x(); tf.transform.translation.y = p.y(); tf.transform.translation.z = p.z();
      tf.transform.rotation = o.pose.pose.orientation;
      tf_pub_->sendTransform(tf);
    }

    geometry_msgs::msg::PoseStamped ps;
    ps.header = o.header;
    ps.pose = o.pose.pose;
    const bool far_enough = path_.poses.empty() ||
      std::hypot(p.x() - path_.poses.back().pose.position.x, p.y() - path_.poses.back().pose.position.y) > 0.05;
    if (far_enough) {
      path_.header = o.header;
      path_.poses.push_back(ps);
      path_pub_->publish(path_);
    }
  }

  // El mapa activo de ORB-SLAM3, a través de un punto que se está siguiendo (la librería no expone el Atlas).
  void update_map_ptr()
  {
    for (ORB_SLAM3::MapPoint *mp : slam_->GetTrackedMapPoints())
      if (mp && !mp->isBad()) { map_ = mp->GetMap(); return; }
  }

  // Rojo cerca (0.3 m) -> amarillo -> verde -> azul lejos (4 m); gris sin profundidad.
  cv::Scalar depth_color(double z)
  {
    if (lut_.empty()) {
      cv::Mat hsv(1, 121, CV_8UC3), bgr;
      for (int i = 0; i <= 120; ++i) hsv.at<cv::Vec3b>(0, i) = cv::Vec3b(static_cast<uchar>(i), 255, 255);
      cv::cvtColor(hsv, bgr, cv::COLOR_HSV2BGR);
      for (int i = 0; i <= 120; ++i) { const cv::Vec3b v = bgr.at<cv::Vec3b>(0, i); lut_.emplace_back(v[0], v[1], v[2]); }
    }
    if (!(z > 0.0)) return cv::Scalar(170, 170, 170);
    const double t = std::min(1.0, std::max(0.0, (z - 0.3) / 3.7));
    return lut_[static_cast<size_t>(std::lround(120.0 * t))];
  }

  double depth_at(const cv::Mat &d, const cv::Point &q) const
  {
    if (d.empty() || q.x < 0 || q.y < 0 || q.x >= d.cols || q.y >= d.rows) return 0.0;
    if (d.type() == CV_16UC1) return d.at<uint16_t>(q.y, q.x) / depth_factor_;
    if (d.type() == CV_32FC1) return d.at<float>(q.y, q.x);
    return 0.0;
  }

  // Lo que ve ORB-SLAM3: todos los puntos ORB de la imagen (grises) y los del mapa que sigue (color = distancia), con
  // una línea desde donde estaban en la imagen anterior. Arriba: estado, puntos seguidos y tamaño del mapa.
  void publish_debug_image(const Image::ConstSharedPtr &color, const cv::Mat &rgb, const cv::Mat &depth, int state,
                           double ms)
  {
    if (debug_image_hz_ <= 0.0 || img_pub_->get_subscription_count() == 0) return;
    const auto now_s = std::chrono::steady_clock::now();
    if (now_s - last_img_ < std::chrono::duration<double>(1.0 / debug_image_hz_)) return;
    last_img_ = now_s;

    cv::Mat img;
    cv::cvtColor(rgb, img, cv::COLOR_RGB2BGR);
    depth_color(0.0);  // arma la tabla de colores
    const std::vector<cv::KeyPoint> kps = slam_->GetTrackedKeyPointsUn();
    const std::vector<ORB_SLAM3::MapPoint *> mps = slam_->GetTrackedMapPoints();
    const bool ok = state == 2 || state == 5;
    for (size_t i = 0; i < kps.size(); ++i) {
      if (ok && i < mps.size() && mps[i]) continue;
      cv::circle(img, cv::Point(cvRound(kps[i].pt.x), cvRound(kps[i].pt.y)), 1, cv::Scalar(210, 210, 210), -1);
    }
    int n = 0;
    std::unordered_map<ORB_SLAM3::MapPoint *, cv::Point> now_pts;
    for (size_t i = 0; ok && i < kps.size() && i < mps.size(); ++i) {
      if (!mps[i]) continue;
      const cv::Point q(cvRound(kps[i].pt.x), cvRound(kps[i].pt.y));
      const cv::Scalar col = depth_color(depth_at(depth, q));
      const auto it = prev_pts_.find(mps[i]);
      if (it != prev_pts_.end() && cv::norm(it->second - q) < 90.0) cv::line(img, it->second, q, col, 2, cv::LINE_AA);
      cv::circle(img, q, 3, col, -1, cv::LINE_AA);
      now_pts[mps[i]] = q;
      ++n;
    }
    prev_pts_.swap(now_pts);

    std::string txt = std::string(state_name(state)) + (localization_only_ ? "  LOCALIZANDO" : "  MAPEANDO") +
                      "  sigue " + std::to_string(n) + " de " + std::to_string(kps.size()) + " puntos";
    if (map_)
      txt += "  | mapa: " + std::to_string(map_->MapPointsInMap()) + " puntos, " +
             std::to_string(map_->KeyFramesInMap()) + " keyframes";
    txt += "  | " + std::to_string(static_cast<int>(ms)) + " ms";
    cv::rectangle(img, cv::Point(0, 0), cv::Point(img.cols, 24), cv::Scalar(0, 0, 0), -1);
    cv::putText(img, txt, cv::Point(6, 17), cv::FONT_HERSHEY_SIMPLEX, 0.45,
                ok ? cv::Scalar(0, 255, 0) : cv::Scalar(0, 0, 255), 1, cv::LINE_AA);
    // escala de color de la distancia, abajo a la derecha
    const int x0 = img.cols - 190, y0 = img.rows - 22;
    cv::rectangle(img, cv::Point(x0 - 6, y0 - 16), cv::Point(img.cols, img.rows), cv::Scalar(0, 0, 0), -1);
    for (int i = 0; i < 120; ++i)
      cv::line(img, cv::Point(x0 + i, y0), cv::Point(x0 + i, y0 + 10), lut_[i], 1);
    cv::putText(img, "0.3 m", cv::Point(x0, y0 - 4), cv::FONT_HERSHEY_SIMPLEX, 0.35, cv::Scalar(255, 255, 255), 1);
    cv::putText(img, "4 m", cv::Point(x0 + 100, y0 - 4), cv::FONT_HERSHEY_SIMPLEX, 0.35, cv::Scalar(255, 255, 255), 1);
    cv::putText(img, "distancia", cv::Point(x0 + 124, y0 + 9), cv::FONT_HERSHEY_SIMPLEX, 0.35,
                cv::Scalar(255, 255, 255), 1);

    sensor_msgs::msg::CompressedImage m;
    m.header = color->header;
    m.format = "bgr8; jpeg compressed bgr8";
    cv::imencode(".jpg", img, m.data, {cv::IMWRITE_JPEG_QUALITY, 70});
    img_pub_->publish(m);
  }

  static visualization_msgs::msg::Marker line_marker(const std::string &ns, const std::string &frame,
                                                     const builtin_interfaces::msg::Time &stamp, double width,
                                                     float r, float g, float b, float a)
  {
    visualization_msgs::msg::Marker m;
    m.header.frame_id = frame;
    m.header.stamp = stamp;
    m.ns = ns;
    m.id = 0;
    m.type = visualization_msgs::msg::Marker::LINE_LIST;
    m.action = visualization_msgs::msg::Marker::ADD;
    m.pose.orientation.w = 1.0;
    m.scale.x = width;
    m.color.r = r; m.color.g = g; m.color.b = b; m.color.a = a;
    return m;
  }

  static geometry_msgs::msg::Point pt(const Eigen::Vector3f &v)
  {
    geometry_msgs::msg::Point p;
    p.x = v.x(); p.y = v.y(); p.z = v.z();
    return p;
  }

  // Mapa 3D de ORB-SLAM3 para RViz, como su visor: nube de puntos, keyframes, grafo; y lo que ve en este instante.
  void publish_map_3d(const builtin_interfaces::msg::Time &stamp, bool ok, const Sophus::SE3f &Tcw)
  {
    if (map_viz_hz_ <= 0.0 || !map_) return;
    const bool want_cloud = cloud_pub_->get_subscription_count() > 0;
    const bool want_graph = graph_pub_->get_subscription_count() > 0;
    if (!want_cloud && !want_graph) return;
    const Eigen::Matrix3f R = T_bc_.rotation().cast<float>();
    const Eigen::Vector3f tr = T_bc_.translation().cast<float>();
    auto to_map = [&](const Eigen::Vector3f &p) { return Eigen::Vector3f(R * p + tr); };
    const float fw = 0.07f, fh = 0.05f, fz = 0.05f;  // tamaño de las camaritas (m)
    auto frustum = [&](visualization_msgs::msg::Marker &m, const Sophus::SE3f &Twc, float k) {
      const Eigen::Matrix3f Rwc = Twc.rotationMatrix();
      const Eigen::Vector3f twc = Twc.translation();
      auto c = [&](float x, float y, float z) { return pt(to_map(Rwc * Eigen::Vector3f(k * x, k * y, k * z) + twc)); };
      const auto o = c(0, 0, 0), a = c(fw, fh, fz), b = c(fw, -fh, fz), d = c(-fw, -fh, fz), e = c(-fw, fh, fz);
      for (const auto &q : {a, b, d, e}) { m.points.push_back(o); m.points.push_back(q); }
      m.points.push_back(a); m.points.push_back(b); m.points.push_back(b); m.points.push_back(d);
      m.points.push_back(d); m.points.push_back(e); m.points.push_back(e); m.points.push_back(a);
    };

    // Lo de este instante (rápido, ~5 Hz): cámara actual y puntos que ve
    const auto now_s = std::chrono::steady_clock::now();
    if (want_graph && now_s - last_live_ >= std::chrono::duration<double>(0.2)) {
      last_live_ = now_s;
      visualization_msgs::msg::MarkerArray arr;
      auto cam = line_marker("camara_actual", map_frame_, stamp, 0.015, 0.1f, 1.0f, 0.1f, 1.0f);
      auto seen = line_marker("puntos_que_ve", map_frame_, stamp, 0.0, 1.0f, 0.15f, 0.15f, 1.0f);
      seen.type = visualization_msgs::msg::Marker::POINTS;
      seen.scale.x = seen.scale.y = 0.04;
      if (ok) {
        frustum(cam, Tcw.inverse(), 2.0f);
        for (ORB_SLAM3::MapPoint *mp : slam_->GetTrackedMapPoints())
          if (mp && !mp->isBad()) seen.points.push_back(pt(to_map(mp->GetWorldPos())));
      }
      if (cam.points.empty()) cam.action = visualization_msgs::msg::Marker::DELETE;
      if (seen.points.empty()) seen.action = visualization_msgs::msg::Marker::DELETE;
      arr.markers = {cam, seen};
      graph_pub_->publish(arr);
    }

    // Lo de todo el mapa (pesado, cada 1/map_viz_hz s)
    if (now_s - last_map_ < std::chrono::duration<double>(1.0 / map_viz_hz_)) return;
    last_map_ = now_s;
    if (want_cloud) {
      const std::vector<ORB_SLAM3::MapPoint *> mps = map_->GetAllMapPoints();
      const size_t maxp = static_cast<size_t>(std::max<int64_t>(1, map_viz_max_points_));
      const size_t step = mps.size() > maxp ? (mps.size() + maxp - 1) / maxp : 1;
      std::vector<Eigen::Vector3f> pts;
      pts.reserve(mps.size() / step + 1);
      for (size_t i = 0; i < mps.size(); i += step)
        if (mps[i] && !mps[i]->isBad()) pts.push_back(to_map(mps[i]->GetWorldPos()));
      sensor_msgs::msg::PointCloud2 cloud;
      cloud.header.stamp = stamp;
      cloud.header.frame_id = map_frame_;
      sensor_msgs::PointCloud2Modifier mod(cloud);
      mod.setPointCloud2FieldsByString(1, "xyz");
      mod.resize(pts.size());
      sensor_msgs::PointCloud2Iterator<float> ix(cloud, "x"), iy(cloud, "y"), iz(cloud, "z");
      for (const auto &p : pts) { *ix = p.x(); *iy = p.y(); *iz = p.z(); ++ix; ++iy; ++iz; }
      cloud_pub_->publish(cloud);
    }
    if (want_graph) {
      visualization_msgs::msg::MarkerArray arr;
      auto kfm = line_marker("keyframes", map_frame_, stamp, 0.006, 0.2f, 0.4f, 1.0f, 1.0f);
      auto covis = line_marker("covisibilidad", map_frame_, stamp, 0.004, 0.0f, 0.9f, 0.0f, 0.35f);
      auto tree = line_marker("arbol", map_frame_, stamp, 0.008, 0.0f, 0.9f, 0.0f, 0.9f);
      auto loops = line_marker("cierres_de_lazo", map_frame_, stamp, 0.012, 1.0f, 0.0f, 0.0f, 1.0f);
      for (ORB_SLAM3::KeyFrame *kf : map_->GetAllKeyFrames()) {
        if (!kf || kf->isBad()) continue;
        frustum(kfm, kf->GetPoseInverse(), 1.0f);
        const auto oc = pt(to_map(kf->GetCameraCenter()));
        for (ORB_SLAM3::KeyFrame *k2 : kf->GetCovisiblesByWeight(100))
          if (k2 && k2->mnId < kf->mnId && !k2->isBad()) {
            covis.points.push_back(oc); covis.points.push_back(pt(to_map(k2->GetCameraCenter())));
          }
        if (ORB_SLAM3::KeyFrame *par = kf->GetParent()) {
          tree.points.push_back(oc); tree.points.push_back(pt(to_map(par->GetCameraCenter())));
        }
        for (ORB_SLAM3::KeyFrame *lk : kf->GetLoopEdges())
          if (lk && lk->mnId < kf->mnId) {
            loops.points.push_back(oc); loops.points.push_back(pt(to_map(lk->GetCameraCenter())));
          }
      }
      for (auto *m : {&kfm, &covis, &tree, &loops})
        if (!m->points.empty()) arr.markers.push_back(*m);
      if (!arr.markers.empty()) graph_pub_->publish(arr);
    }
  }

  static const char *state_name(int s)
  {
    switch (s) {
      case -1: return "SYSTEM_NOT_READY";
      case 0: return "NO_IMAGES_YET";
      case 1: return "NOT_INITIALIZED";
      case 2: return "OK";
      case 3: return "RECENTLY_LOST";
      case 4: return "LOST";
      case 5: return "OK_KLT";
      default: return "?";
    }
  }

  // parámetros
  std::string voc_, color_topic_, depth_topic_, info_topic_, map_frame_, base_frame_, camera_frame_, data_dir_,
    atlas_load_, atlas_save_;
  std::vector<double> fallback_bc_;
  double tf_wait_s_, sync_max_ms_, scale_factor_, baseline_, th_depth_, depth_factor_, debug_image_hz_, map_viz_hz_;
  int64_t n_features_, n_levels_, ini_fast_, min_fast_, fps_, map_viz_max_points_;
  bool localization_only_, loop_closing_, publish_tf_, use_viewer_, image_reliable_;

  // estado
  std::unique_ptr<ORB_SLAM3::System> slam_;
  sensor_msgs::msg::CameraInfo::ConstSharedPtr info_;
  Eigen::Isometry3d T_bc_ = Eigen::Isometry3d::Identity();
  bool tf_ok_ = false, closed_ = false;
  rclcpp::Time tf_wait_start_{0, 0, RCL_ROS_TIME};
  int last_state_ = -99;
  nav_msgs::msg::Path path_;
  std::ofstream base_traj_;
  std::chrono::steady_clock::time_point last_img_{}, last_map_{}, last_live_{};
  ORB_SLAM3::Map *map_ = nullptr;                                     // mapa activo (para dibujarlo)
  std::unordered_map<ORB_SLAM3::MapPoint *, cv::Point> prev_pts_;     // dónde iba cada punto en la imagen anterior
  std::vector<cv::Scalar> lut_;                                       // colores por distancia

  // ROS
  rclcpp::Publisher<nav_msgs::msg::Odometry>::SharedPtr odom_pub_;
  rclcpp::Publisher<nav_msgs::msg::Path>::SharedPtr path_pub_;
  rclcpp::Publisher<std_msgs::msg::Int32>::SharedPtr state_pub_;
  rclcpp::Publisher<sensor_msgs::msg::CompressedImage>::SharedPtr img_pub_;
  rclcpp::Publisher<sensor_msgs::msg::PointCloud2>::SharedPtr cloud_pub_;
  rclcpp::Publisher<visualization_msgs::msg::MarkerArray>::SharedPtr graph_pub_;
  rclcpp::Subscription<sensor_msgs::msg::CameraInfo>::SharedPtr info_sub_;
  rclcpp::Service<std_srvs::srv::SetBool>::SharedPtr srv_loc_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr srv_reset_;
  rclcpp::TimerBase::SharedPtr start_timer_;
  std::shared_ptr<tf2_ros::Buffer> tf_buffer_;
  std::shared_ptr<tf2_ros::TransformListener> tf_listener_;
  std::unique_ptr<tf2_ros::TransformBroadcaster> tf_pub_;
  message_filters::Subscriber<Image> color_sub_, depth_sub_;
  std::shared_ptr<message_filters::Synchronizer<SyncPolicy>> sync_;
};

int main(int argc, char **argv)
{
  rclcpp::init(argc, argv);
  auto node = std::make_shared<OrbSlam3Rgbd>();
  rclcpp::spin(node);
  node->shutdown();  // guarda atlas y trayectorias al salir con Ctrl+C
  rclcpp::shutdown();
  return 0;
}
