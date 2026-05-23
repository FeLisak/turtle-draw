FROM osrf/ros:humble-desktop

# Instala turtlesim e dependências Python
RUN apt-get update && apt-get install -y \
    ros-humble-turtlesim \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Fixa numpy<2 para compatibilidade com o matplotlib do sistema ROS
RUN pip3 install "numpy<2" matplotlib opencv-python

# Copia o workspace e a imagem
WORKDIR /ros2_ws
COPY ros2_ws/src/ /ros2_ws/src/
COPY dog.png /ros2_ws/dog.png

# Compila o pacote dentro do workspace (igual ao colcon build local)
RUN /bin/bash -c "source /opt/ros/humble/setup.bash && \
    colcon build --packages-select turtle_draw_pkg --symlink-install"

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
