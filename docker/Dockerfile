# Build environment matching the robot PC: Ubuntu 22.04, ROS 2 Humble, plus apt-packages.txt.
# Built and used by scripts/build.sh.
FROM ros:humble-ros-base-jammy

RUN apt-get update && apt-get install -y --no-install-recommends \
      python3-vcstool python3-colcon-common-extensions git \
    && rm -rf /var/lib/apt/lists/*

COPY apt-packages.txt /tmp/apt-packages.txt
RUN apt-get update \
    && grep -vE '^[[:space:]]*(#|$)' /tmp/apt-packages.txt | xargs apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
