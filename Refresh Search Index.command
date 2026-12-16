#!/bin/bash
cd "$(dirname "$0")"
python3 refresh_search_index.py
read -r -p "Press Return to close... "
