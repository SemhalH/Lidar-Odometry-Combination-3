#!/usr/bin/env bash
lsb_release -ds; uname -r
lscpu | grep -E "Model name|^CPU\(s\)"
free -h | head -2
lspci | grep -Ei "vga|3d" || true
echo "ROS_DISTRO=$ROS_DISTRO"
