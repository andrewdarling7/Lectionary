#!/bin/zsh
cd "$(dirname "$0")"
python3 refresh_id_index.py
status=$?
echo
if [ "$status" -eq 0 ]; then
  echo "ID index refresh finished."
else
  echo "Refresh failed with exit code $status."
fi
echo "Press Return to close this window."
read
exit "$status"
