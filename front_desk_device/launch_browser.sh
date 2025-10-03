#!/bin/bash
echo "Launching dashboard in browser..."
chromium-browser --kiosk --disable-infobars --disable-session-crashed-bubble file:///home/arcadecashier/Downloads/test/dashboard.html
