#!/bin/bash
source /opt/ros/humble/setup.bash
source /ros2_ws/install/setup.bash

# Inicia o turtlesim em background
ros2 run turtlesim turtlesim_node &

# Aguarda o turtlesim subir (3s normalmente é suficiente)
sleep 3

# Roda o nó que processa a imagem e desenha
ros2 run turtle_draw_pkg draw_node

# Mantém o container aberto para ver o resultado
wait
