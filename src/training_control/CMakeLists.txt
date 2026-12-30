cmake_minimum_required(VERSION 3.16)
project(training_control)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config urdf launch rviz DESTINATION share/${PROJECT_NAME})
ament_package()
