cmake_minimum_required(VERSION 3.8)
project(real_steve_description)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config urdf meshes launch rviz
  DESTINATION share/${PROJECT_NAME})

ament_package()
