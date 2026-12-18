#!/data/data/com.termux/files/usr/bin/bash
# Lanza la mini app y abre el navegador. Ctrl+C para parar.
cd "$(dirname "$0")" || exit 1
python servidor.py &
SERVIDOR=$!
sleep 2
am start -a android.intent.action.VIEW -d "http://127.0.0.1:8731/" > /dev/null 2>&1 \
  || termux-open-url "http://127.0.0.1:8731/"
wait $SERVIDOR
