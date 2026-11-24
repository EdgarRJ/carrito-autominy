from setuptools import setup

setup(
    name='carrito_ps5',
    version='0.1.0',
    packages=['carrito_ps5'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/carrito_ps5']),
        ('share/carrito_ps5', ['package.xml']),
        ('share/carrito_ps5/launch', ['launch/ps5.launch.py']),
    ],
    install_requires=['setuptools'],
    entry_points={'console_scripts': ['ps5_teleop = carrito_ps5.ps5_teleop:main']},
)
