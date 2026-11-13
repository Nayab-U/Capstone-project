#!/bin/zsh
# Double-click to open the PJIP dashboard. Works without internet.
# Keep this Terminal window open while you use the dashboard; close it (or press Ctrl+C) to stop.

PROJECT="$HOME/Desktop/Nayab/Capstone-project/Capstone-project"
URL="http://localhost:8501"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"

cd "$PROJECT" || { echo "Project folder not found: $PROJECT"; read -k1 "?Press any key to close."; exit 1; }

# Already running? Just open the browser.
if curl -s "$URL/_stcore/health" >/dev/null 2>&1; then
  echo "Dashboard is already running. Opening $URL"
  open "$URL"
  exit 0
fi

echo "Starting the PJIP dashboard (offline)..."
echo "It will open in your browser in a few seconds."
echo "KEEP THIS WINDOW OPEN. Press Ctrl+C here to stop the dashboard."
echo

# Open the browser as soon as the server answers.
(
  for i in {1..60}; do
    if curl -s "$URL/_stcore/health" >/dev/null 2>&1; then open "$URL"; exit 0; fi
    sleep 1
  done
  echo "The dashboard did not start within 60 seconds. Check the messages above."
) &

uv run --offline streamlit run app/streamlit_app.py --server.port 8501
