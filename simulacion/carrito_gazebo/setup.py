from glob import glob

from setuptools import find_packages, setup

P = "carrito_gazebo"
setup(
    name=P, version="0.1.0", packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + P]),
        ("share/" + P, ["package.xml"]),
        ("share/" + P + "/launch", glob("launch/*.py")),
        ("share/" + P + "/urdf", glob("urdf/*")),
        ("share/" + P + "/meshes", glob("meshes/*")),
        ("share/" + P + "/config", glob("config/*")),
        ("share/" + P + "/worlds", glob("worlds/*.sdf")),
        ("share/" + P + "/worlds/texturas", glob("worlds/texturas/*")),
    ],
    install_requires=["setuptools"], zip_safe=True,
    maintainer="carrito", maintainer_email="carrito@example.com",
    description="AutoMiny en Gazebo Harmonic", license="Apache-2.0",
    entry_points={"console_scripts": [
        "adaptador = carrito_gazebo.adaptador:main",
        "ruta_mapeo = carrito_gazebo.ruta_mapeo:main",
        "registro = carrito_gazebo.registro:main",
        "probar_metas = carrito_gazebo.probar_metas:main",
    ]},
)
