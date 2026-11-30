#!/bin/bash
# restarts the difficulty-sweep generators if they die before completion; exits when both have 91 systems or after 6 restarts
KEEP=$(cat /home/claude/pool/keep.txt); restarts=0
count(){ python3 -c "import json;print(len(json.load(open('/home/claude/pool_cl$1/pool_meta.json'))))" 2>/dev/null || echo 0; }
while true; do
  c1=$(count 1); c9=$(count 9); echo "$(date +%T) cl1=$c1 cl9=$c9"
  if [ "$c1" -ge 91 ] && [ "$c9" -ge 91 ]; then echo "COMPLETE"; exit 0; fi
  for cl in 1 9; do
    n=$(count $cl)
    if [ "$n" -lt 91 ] && ! pgrep -f "pool.py /home/claude/pool_cl$cl " >/dev/null; then
      restarts=$((restarts+1)); echo "$(date +%T) DIED: cl$cl at $n -> restart #$restarts"
      [ $restarts -gt 6 ] && { echo "TOO MANY RESTARTS"; exit 1; }
      ONLY=$KEEP TARGET_CL=$cl nohup python3 pool.py /home/claude/pool_cl$cl 12 >> /home/claude/pool_cl$cl.log 2>&1 &
    fi
  done
  sleep 60
done
