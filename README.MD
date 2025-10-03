# K1 Speed Arcade System Documentation

This project consists of three major components that work together to create a complete arcade card system:

1. **Main API Server** (`api.py`) - Central database and API for tap systems
2. **ESP32 Tap System** - Hardware and firmware for card reading machines
3. **Front Desk Device** - Raspberry Pi software for cashiers to load credits

## 1. Main API Server Setup

The API server runs the central database and provides endpoints for all tap systems to connect.

### Prerequisites
- Python 3.7+
- pip package manager

### Installation
1. Navigate to the project root directory
2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the API server:
   ```bash
   python api.py
   ```

The API will be available at `http://localhost:8000` by default.

### Configuration
- The API uses a static API key for security: `b825571844decde2ef8cb66c0a5ab62837bdfcdb1392567b4ebb0f0b56806123`
- Make note of the server IP address and port for ESP32 configuration

## 2. ESP32 Tap System Setup

The ESP32 devices handle card reading and communicate with the main API server.

### Hardware Wiring Configuration

**ST7789 Display (240x320 LCD)**
```
VCC → ESP32 3.3V
GND → ESP32 GND
DIN (MOSI) → ESP32 GPIO 23
CLK (SCLK) → ESP32 GPIO 18
CS → ESP32 GPIO 5
DC → ESP32 GPIO 2
RST → ESP32 GPIO 4
BLK (Backlight) → ESP32 GPIO 15
```

**RC522 RFID Reader**
```
3.3V → ESP32 3.3V
GND → ESP32 GND
MISO → ESP32 GPIO 12
MOSI → ESP32 GPIO 13
SCK → ESP32 GPIO 14
SDA/SS → ESP32 GPIO 21
IRQ → ESP32 GPIO 19
```

**Relay Module**
```
VCC → ESP32 3.3V (or 5V if required)
GND → ESP32 GND
IN (Control) → ESP32 GPIO 22
```

**Power Supply**
```
ESP32 VIN → 5V (USB or external)
ESP32 GND → Common Ground for all components
```

**GPIO Pin Summary:**
- Total GPIO pins used: 12 pins (2, 4, 5, 12, 13, 14, 15, 18, 19, 21, 22, 23)
- SPI Bus 1 (RC522): GPIO 12, 13, 14
- SPI Bus 2 (Display): GPIO 18, 23

### Firmware Setup

1. **Flash Custom Firmware**
   - All firmware files are located in the `firmware/` folder
   - Flash the ESP32 with the custom firmware following standard ESP32 flashing procedures

1. Install the flash tool 

```
pip3 install esptool

```
2. Flash the Firmware

For Windows:

```
cmdesptool.py --port COM3 erase_flash
esptool.py --chip esp32 --port COM3 write_flash -z 0x1000 firmware.bin

```


For Linux/Mac:

```

esptool.py --port /dev/ttyUSB0 erase_flash
esptool.py --chip esp32 --port /dev/ttyUSB0 write_flash -z 0x1000 firmware.bin

```


2. **Upload Python Files**
   - Open Thonny IDE
   - Connect to the ESP32
   - Upload the following files from the `ESP32/` directory:
     ```
     ESP32/
     ├── main.py
     ├── mfrc522.py
     └── text_display.py
     ```

### Configuration

Edit the variables in `main.py` for each ESP32 device:

```python
WIFI_SSID = "K1 Speed"
WIFI_PASSWORD = "K1speed@2025"
API_BASE_URL = "http://192.168.1.218:8000"  # Update with your API server address
API_KEY = "b825571844decde2ef8cb66c0a5ab62837bdfcdb1392567b4ebb0f0b56806123"  # DO NOT CHANGE
MACHINE_ID = ""  # Set unique machine ID for each device
```

**Important Configuration Notes:**
- `API_BASE_URL`: Update the IP address to match your API server location
- `API_KEY`: Keep this static value unchanged
- `MACHINE_ID`: Assign a unique identifier for each tap system machine

Here are the machines id that can be used for the system. 


![](static/2025-10-03_08-57.png)


## 3. Front Desk Device Setup (Raspberry Pi)

The front desk device allows cashiers to load credits onto customer cards.

### Prerequisites
- Raspberry Pi with Raspbian OS
- Node.js and npm (for PM2)
- Chromium browser

### Installation

1. **Install PM2 Process Manager**
   ```bash
   npm install -g pm2
   ```

2. **Navigate to Front Desk Directory**
   ```bash
   cd front_desk_device
   ```

3. **Start Dashboard Server**
   ```bash
   pm2 start "python dashboard_server.py" --name "dashboard-server"
   ```

4. **Start Kiosk Browser**
   ```bash
   pm2 start "chromium-browser --kiosk --disable-infobars --disable-session-crashed-bubble file:///path/to/your/file/dashboard.html" --name "kiosk-browser"
   ```

   **Note:** Replace `/path/to/your/file/dashboard.html` with the actual path to your dashboard.html file.

### PM2 Management Commands

- **View running processes:** `pm2 list`
- **View logs:** `pm2 logs`
- **Restart services:** `pm2 restart all`
- **Stop services:** `pm2 stop all`
- **Auto-start on boot:** `pm2 startup` and `pm2 save`

## System Architecture


![alt text](static/2025-10-03_08-54.png)

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────────┐
│   Front Desk    │    │   Main API       │    │   ESP32 Tap         │
│   Device (Pi)   │◄──►│   Server         │◄──►│   Systems           │
│                 │    │   (api.py)       │    │                     │
│ - Load Credits  │    │ - Database       │    │ - Card Reading      │
│ - Cashier UI    │    │ - Authentication │    │ - Transaction       │
└─────────────────┘    │ - Transaction    │    │   Processing        │
                       │   Management     │    └─────────────────────┘
                       └──────────────────┘
```

## Network Configuration

Ensure all devices are on the same network and can communicate:

- **API Server:** Default port 8000
- **WiFi Network:** "K1 Speed"
- **WiFi Password:** "K1speed@2025"
- **API Key:** Static authentication token (do not modify)

## Troubleshooting

### ESP32 Issues
- Verify WiFi credentials are correct
- Check API server IP address and port
- Ensure MACHINE_ID is unique for each device
- Verify all three Python files are uploaded to ESP32

### API Server Issues
- Check if port 8000 is available
- Verify all dependencies are installed
- Check firewall settings for incoming connections

### Front Desk Device Issues
- Ensure PM2 is properly installed
- Verify dashboard.html path is correct
- Check if Python dashboard_server.py runs without errors
- Verify Chromium browser is installed

## Security Notes

- The API key is hardcoded for system security
- WiFi credentials should be updated for production environments
- Ensure proper network security measures are in place
- Consider firewall rules to restrict API access to known devices only