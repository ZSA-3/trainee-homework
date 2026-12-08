#!/usr/bin/env bash

set -o pipefail
find -H "${1:-.}" -maxdepth 1 -type f -name '*.txt' -exec echo 1 \; | wc -l
