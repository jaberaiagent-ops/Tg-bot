#!/bin/sh
# MH=<makehuman-data package> tools/build.sh <temp dir>
cd "$(dirname "$0")" && python3 bake_people.py "$1" >/dev/null && node lod.cjs "$1" ../assets | tail -1
