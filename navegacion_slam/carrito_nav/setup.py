from glob import glob
from setuptools import find_packages, setup

package_name = "carrito_nav"
setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
        ("share/" + package_name + "/config", glob("config/*.yaml") + glob("config/*.rviz")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="carrito",
    maintainer_email="carrito@example.com",
    description="EKF + rejilla LiDAR + RRT* + pure pursuit para el AutoMiny",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "ekf_node = carrito_nav.ekf_node:main",
            "mapper_node = carrito_nav.mapper_node:main",
            "planner_node = carrito_nav.planner_node:main",
            "follower_node = carrito_nav.follower_node:main",
            "sim_node = carrito_nav.sim_node:main",
        ],
    },
)
