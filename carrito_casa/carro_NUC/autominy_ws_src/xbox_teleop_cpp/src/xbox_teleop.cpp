#include <memory>
#include <cmath>

#include "rclcpp/rclcpp.hpp"

#include "sensor_msgs/msg/joy.hpp"
#include "geometry_msgs/msg/twist.hpp"

using std::placeholders::_1;

class XboxTeleop : public rclcpp::Node
{
public:

    XboxTeleop()
    : Node("xbox_teleop")
    {
        // =====================================================
        // CONFIGURACIÓN
        // =====================================================

        linear_scale_ = 0.15;
        angular_scale_ = 0.8;

        deadzone_ = 0.10;

        // =====================================================
        // QoS
        // =====================================================

        rclcpp::QoS qos(10);

        // =====================================================
        // SUSCRIPTOR JOY
        // =====================================================

        joy_subscriber_ = this->create_subscription<sensor_msgs::msg::Joy>(
            "/joy",
            qos,
            std::bind(&XboxTeleop::joyCallback, this, _1)
        );

        // =====================================================
        // PUBLICADOR CMD_VEL
        // =====================================================

        cmd_vel_publisher_ = this->create_publisher<geometry_msgs::msg::Twist>(
            "/cmd_vel",
            qos
        );

        RCLCPP_INFO(this->get_logger(), "Xbox Teleop iniciado");
    }

private:

    // =========================================================
    // VARIABLES
    // =========================================================

    double linear_scale_;
    double angular_scale_;

    double deadzone_;

    rclcpp::Subscription<sensor_msgs::msg::Joy>::SharedPtr joy_subscriber_;

    rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr cmd_vel_publisher_;

    // =========================================================
    // DEADZONE
    // =========================================================

    double applyDeadzone(double value)
    {
        if (std::abs(value) < deadzone_)
        {
            return 0.0;
        }

        return value;
    }

    // =========================================================
    // CALLBACK
    // =========================================================

    void joyCallback(const sensor_msgs::msg::Joy::SharedPtr msg)
    {
        // =====================================================
        // MAPEO XBOX SERIES X
        // =====================================================

        int A_button = msg->buttons[0];

        double left_x = msg->axes[0];
        double left_y = msg->axes[1];

        // =====================================================
        // DEADZONE
        // =====================================================

        left_x = applyDeadzone(left_x);
        left_y = applyDeadzone(left_y);

        // =====================================================
        // MENSAJE
        // =====================================================

        geometry_msgs::msg::Twist cmd;

        // =====================================================
        // SOLO MOVER CON BOTÓN A
        // =====================================================

        if (A_button)
        {
            // Invertir eje Y:
            // arriba = avanzar

            cmd.linear.x = -left_y * linear_scale_;

            // Giro

            cmd.angular.z = left_x * angular_scale_;
        }
        else
        {
            // STOP AUTOMÁTICO

            cmd.linear.x = 0.0;
            cmd.angular.z = 0.0;
        }

        // =====================================================
        // PUBLICAR
        // =====================================================

        cmd_vel_publisher_->publish(cmd);

        // =====================================================
        // DEBUG
        // =====================================================

        RCLCPP_INFO(
            this->get_logger(),
            "Linear: %.2f | Angular: %.2f",
            cmd.linear.x,
            cmd.angular.z
        );
    }
};

// =============================================================
// MAIN
// =============================================================

int main(int argc, char * argv[])
{
    rclcpp::init(argc, argv);

    auto node = std::make_shared<XboxTeleop>();

    rclcpp::spin(node);

    rclcpp::shutdown();

    return 0;
}
