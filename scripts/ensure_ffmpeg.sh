#!/bin/bash
if ! command -v ffprobe &> /dev/null; then
    apt-get update -qq && apt-get install -y ffmpeg -qq
fi
