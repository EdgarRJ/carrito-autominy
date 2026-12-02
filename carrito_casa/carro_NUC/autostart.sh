#!/bin/bash

ROS_HOSTNAME=10.10.10.2
# ROS_HOSTNAME=10.42.0.1

# load environment settings from .bashrc
source /home/karr/.bashrc
journalctl --vacum-size=200M

echo "Wait until network to come online"
until nc -vzw 2 $ROS_HOSTNAME 22; do sleep 1; done
echo "Network online"

#clear ROS log
rm -rf /home/karr/.ros/log

#Start autominy ROS packages
source /opt/ros/humble/setup.bash
source /home/karr/autominy_ws/install/setup.bash
export ROS_DOMAIN_ID=88
export ROS_LOCALHOST_ONLY=0
# export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="wlp0s20f3"/></Interfaces></General></Domain></CycloneDDS>'
ros2 launch autominy Live.launch
