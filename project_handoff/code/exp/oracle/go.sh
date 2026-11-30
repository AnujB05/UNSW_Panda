#!/bin/bash
cd /home/claude/exp/oracle
(for s in lorenz63 chen sprott_b; do python3 run_oracle.py $s > $s.log 2>&1; done) &
(for s in halvorsen14 rossler lorenz_r40; do python3 run_oracle.py $s > $s.log 2>&1; done) &
wait
