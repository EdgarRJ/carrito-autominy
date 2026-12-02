// joyBlue ROS2 V1

#include <chrono>

#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/joy.hpp>
#include <autominy_msgs/msg/speed_command.hpp>
#include <autominy_msgs/msg/normalized_steering_command.hpp>

using namespace std;
using namespace std::chrono_literals;

bool isData;
sensor_msgs::msg::Joy joyMsg;

void joyCallback (const sensor_msgs::msg::Joy &msg) {

	joyMsg = msg;
	isData = true;

}

int main(int argc, char **argv) {

    rclcpp::Node::SharedPtr g_node = nullptr;

	rclcpp::init(argc, argv);
    g_node = rclcpp::Node::make_shared("joyBlue");

	auto joySub = g_node->create_subscription<sensor_msgs::msg::Joy>("/joy", 1, joyCallback);
	auto speedPub = g_node->create_publisher<autominy_msgs::msg::SpeedCommand>("/actuators/speed", 1);
	auto steerPub = g_node->create_publisher<autominy_msgs::msg::NormalizedSteeringCommand>("/actuators/steering_normalized", 1);

    rclcpp::WallRate rate(50ms);

	isData = false;

	while (rclcpp::ok()) {

		if (isData) {

			autominy_msgs::msg::SpeedCommand speedMsg;
			autominy_msgs::msg::NormalizedSteeringCommand steerMsg;

			steerMsg.header = joyMsg.header;
			steerMsg.value = joyMsg.axes[3];
			steerPub->publish(steerMsg);
			
			speedMsg.header = joyMsg.header;
			speedMsg.value = joyMsg.axes[1] / 2.0;
			speedPub->publish(speedMsg);

			isData = false;

		}

		rclcpp::spin_some(g_node);
		rate.sleep();

	}

    rclcpp::shutdown();
	return 0;

}
