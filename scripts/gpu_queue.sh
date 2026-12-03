#!/bin/bash
# Run one command per line of JOBS on the first free GPU of GPUS ({GPU} is replaced).
# usage: gpu_queue.sh JOBS "0 1 2 3" TAG   (runs detached with nohup; survives logout)
JOBS=$1; GPUS=$2; TAG=$3; LOCK=/tmp/ece714_gpu_locks; mkdir -p $LOCK
while IFS= read -r cmd; do
  [ -z "$cmd" ] && continue
  while true; do
    for g in $GPUS; do
      if mkdir $LOCK/$g 2>/dev/null; then
        ( eval "${cmd//\{GPU\}/$g}"; echo "$(date +%H:%M) rc=$? $cmd" >> ../logs/queue_$TAG.log; rmdir $LOCK/$g ) &
        sleep 5; continue 3
      fi
    done
    sleep 30
  done
done < "$JOBS"
wait; echo ALLDONE >> ../logs/queue_$TAG.log
