cmake_minimum_required(VERSION 3.8)
project(real_steve_bringup)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch config
  DESTINATION share/${PROJECT_NAME})

install(PROGRAMS scripts/joy_guard.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME joy_guard)

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_joy_guard test/test_joy_guard.py)
endif()

ament_package()
