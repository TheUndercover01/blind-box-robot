python movie.py "$@" > mq_$1_${5%%:*}.log 2>&1 || grep -E "Error|line" mq_$1_${5%%:*}.log | tail -5
