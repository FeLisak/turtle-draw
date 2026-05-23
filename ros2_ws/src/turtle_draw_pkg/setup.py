from setuptools import find_packages, setup

package_name = 'turtle_draw_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Felipe',
    maintainer_email='felipeklisak@gmail.com',
    description='Desenha contornos de imagem no turtlesim via visão computacional do zero',
    license='Apache-2.0',
    extras_require={
        'test': ['pytest'],
    },
    entry_points={
        'console_scripts': [
            'draw_node = turtle_draw_pkg.draw_node:main',
        ],
    },
)
