#!/usr/bin/env bash
set -o errexit
pip install -r requirements.txt
mkdir -p bin
wget -q https://johnvansickle.com
tar -xf ffmpeg-release-amd64-static.tar.xz
cp ffmpeg-*-amd64-static/ffmpeg bin/
rm -rf ffmpeg-*
