# Detailed Setup Guide

## Prerequisites

Before starting, ensure you have:
- Raspberry Pi 4/5 with Raspberry Pi OS installed
- Internet connection
- Basic command-line knowledge

## Step-by-Step Installation

### 1. Hardware Setup

1. **Connect Camera Module**:
   - Power off Raspberry Pi
   - Connect camera ribbon cable to camera port
   - Ensure cable is firmly seated

2. **Connect GPS Module**:
   - Plug USB GPS module into any USB port
   - No additional configuration needed

3. **Power Supply**:
   - Use quality power bank (5V 3A minimum)
   - Avoid cheap adapters that cause voltage drops

### 2. Software Installation
```bash
# Update system
sudo apt update
sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3-pip python3-venv git
sudo apt install -y python3-picamera2 python3-serial python3-pil
sudo apt install -y gpsd gpsd-clients

# Clone repository
cd ~
git clone https://github.com/yourusername/helmet-garbage-detector.git
cd helmet-garbage-detector

# Create virtual environment (optional but recommended)
python3 -m venv venv
source venv/bin/activate

# Install Python packages
pip3 install -r requirements.txt
```

### 3. Camera Configuration
```bash
# Enable camera interface
sudo raspi-config
# Navigate: Interface Options -> Camera -> Yes

# Reboot
sudo reboot

# Test camera after reboot
libcamera-hello --timeout 5000
```

### 4. GPS Configuration
```bash
# Find GPS device
ls -l /dev/ttyUSB* /dev/ttyACM*
# Usually appears as /dev/ttyUSB0

# Test GPS (go outside for clear sky view)
sudo gpsd /dev/ttyUSB0 -F /var/run/gpsd.sock
cgps -s

# Wait 1-2 minutes for GPS lock
# You should see lat/lon coordinates appear
```

### 5. API Keys Setup

#### Get Anthropic API Key

1. Visit https://console.anthropic.com
2. Sign up or log in
3. Navigate to "API Keys"
4. Click "Create Key"
5. Copy the key (starts with `sk-ant-`)

#### Setup Gmail App Password

1. Enable 2-Factor Authentication on Gmail
2. Visit https://myaccount.google.com/apppasswords
3. Select app: "Mail"
4. Select device: "Other" → name it "Raspberry Pi"
5. Click "Generate"
6. Copy the 16-character password

### 6. Configure Environment
```bash
cd ~/helmet-garbage-detector

# Copy example file
cp .env.example .env

# Edit configuration
nano .env
```

Update with your values:
```bash
ANTHROPIC_API_KEY=sk-ant-api03-YOUR_ACTUAL_KEY_HERE
ALERT_EMAIL=where-to-send-alerts@example.com
SENDER_EMAIL=your-gmail@gmail.com
SENDER_PASSWORD=xxxx xxxx xxxx xxxx
```

Save and exit (Ctrl+X, Y, Enter)

### 7. Test Run
```bash
# Activate virtual environment (if using)
source venv/bin/activate

# Run the detector
python3 garbage_detector.py

# You should see:
# ✓ Camera initialized
# ✓ GPS connected
# 🔍 Monitoring started...

# Let it run for a few minutes to test
# Press Ctrl+C to stop
```

### 8. Setup Auto-Start (Optional)
```bash
# Create systemd service file
sudo nano /etc/systemd/system/garbage-detector.service
```

Paste this content (update paths if needed):
```ini
[Unit]
Description=Garbage Dump Detection System
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/helmet-garbage-detector
ExecStart=/home/pi/helmet-garbage-detector/venv/bin/python3 /home/pi/helmet-garbage-detector/garbage_detector.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable auto-start on boot
sudo systemctl enable garbage-detector.service

# Start service now
sudo systemctl start garbage-detector.service

# Check status
sudo systemctl status garbage-detector.service

# View logs
sudo journalctl -u garbage-detector.service -f
```

## Internet Connectivity Options

### Option 1: Phone Hotspot (Easiest)
```bash
sudo raspi-config
# System Options -> Wireless LAN
# Enter your phone's hotspot SSID and password
```

### Option 2: USB 4G Dongle

Install PPP and configure according to your carrier's instructions.

### Option 3: Offline Mode + Batch Processing

Set `SAVE_DETECTIONS=true` in `.env`. Process when you return home with WiFi.

## Helmet Mounting

### Camera Mounting

1. Use GoPro-style mount or 3M adhesive mount
2. Position on helmet front/top
3. Angle 20-30° downward
4. Test field of view before riding

### Pi Mounting

1. Place in weatherproof case
2. Mount in backpack or belt pouch
3. Ensure ventilation for cooling
4. Secure all cables with zip ties

### Power Setup

1. Use 10,000+ mAh power bank
2. USB-C cable for Pi
3. Cable management to avoid tangles
4. Test battery life before long rides

## Optimizing for Battery Life
```bash
# In .env file:
CAPTURE_INTERVAL=30        # Instead of 15
IMAGE_WIDTH=1280          # Instead of 1920
IMAGE_HEIGHT=720          # Instead of 1080
IMAGE_QUALITY=70          # Instead of 85
```

## Testing Detection

1. Place some trash in front of camera
2. Wait for next capture interval
3. Check console output for detection
4. Verify email received
5. Check Google Maps link works

## Common Issues

### "No module named 'picamera2'"
```bash
sudo apt install python3-picamera2
```

### "Permission denied: '/dev/ttyUSB0'"
```bash
sudo usermod -a -G dialout $USER
sudo reboot
```

### "Authentication failed" (Gmail)
- Verify you're using app password, not regular password
- Check 2FA is enabled
- Generate new app password

### GPS not getting fix
- Go outside with clear sky view
- Wait 2-3 minutes
- Check antenna is properly connected

## Next Steps

1. Do a test ride around your neighborhood
2. Review detections in `./detections/` folder
3. Adjust `CONFIDENCE_THRESHOLD` based on results
4. Share your findings with local authorities

## Support

Open an issue on GitHub if you encounter problems!