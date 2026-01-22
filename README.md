# 🗑️ Helmet-Mounted Garbage Dump Detection System

AI-powered garbage detection system for Raspberry Pi that can be mounted on a helmet while riding. Automatically detects illegal dumping sites and garbage accumulation, then sends email alerts with GPS coordinates.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi-red.svg)

## 🌟 Features

- **Real-time Detection**: Uses Claude AI to identify garbage dumps from camera feed
- **GPS Tracking**: Records exact location of each detection
- **Email Alerts**: Sends notifications with images and Google Maps links
- **Smart Cooldown**: Prevents duplicate alerts for the same location
- **Severity Classification**: Categorizes dumps as low/medium/high severity
- **Local Storage**: Optionally saves all detections for later review
- **Power Efficient**: Configurable capture intervals to optimize battery life

## 🎯 Use Cases

- Municipal monitoring of illegal dumping
- Environmental activism and documentation
- Community clean-up initiatives
- Research on waste distribution patterns
- Supporting waste management departments

## 🛠️ Hardware Requirements

- Raspberry Pi 4 or 5 (4GB+ RAM recommended)
- Raspberry Pi Camera Module v3 (or compatible)
- USB GPS Module (U-blox, VK-162, or similar)
- Power Bank (10,000+ mAh, 5V 3A output)
- MicroSD Card (32GB+ Class 10)
- Weatherproof case for Raspberry Pi
- Optional: 4G USB dongle for mobile internet

**Estimated Cost**: $150-200 USD

## 📦 Installation

### 1. Setup Raspberry Pi OS
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install system dependencies
sudo apt install -y python3-pip python3-picamera2 python3-serial python3-pil

# Enable camera
sudo raspi-config
# Navigate to: Interface Options -> Camera -> Enable
sudo reboot
```

### 2. Clone Repository
```bash
git clone https://github.com/yourusername/helmet-garbage-detector.git
cd helmet-garbage-detector
```

### 3. Install Python Dependencies
```bash
pip3 install -r requirements.txt
```

### 4. Configure Environment
```bash
# Copy example environment file
cp .env.example .env

# Edit with your credentials
nano .env
```

Required configuration:
- `ANTHROPIC_API_KEY`: Get from [Anthropic Console](https://console.anthropic.com)
- `ALERT_EMAIL`: Email address to receive alerts
- `SENDER_EMAIL`: Your Gmail address
- `SENDER_PASSWORD`: Gmail [app password](https://support.google.com/accounts/answer/185833) (not regular password)

### 5. Test GPS Module
```bash
# Find your GPS device
ls /dev/ttyUSB* /dev/ttyACM*

# Test GPS (needs clear sky view)
sudo apt install gpsd gpsd-clients
sudo gpsd /dev/ttyUSB0 -F /var/run/gpsd.sock
cgps -s
```

## 🚀 Usage

### Manual Run
```bash
python3 garbage_detector.py
```

### Auto-Start on Boot
```bash
# Create systemd service
sudo nano /etc/systemd/system/garbage-detector.service
```

Add:
```ini
[Unit]
Description=Garbage Dump Detection System
After=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/helmet-garbage-detector
ExecStart=/usr/bin/python3 /home/pi/helmet-garbage-detector/garbage_detector.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable:
```bash
sudo systemctl enable garbage-detector.service
sudo systemctl start garbage-detector.service
```

## ⚙️ Configuration

Edit `.env` file to customize:
```bash
# Capture every 30 seconds instead of 15
CAPTURE_INTERVAL=30

# Alert only if dumps are 100m apart
COOLDOWN_DISTANCE=100

# Higher confidence threshold (less false positives)
CONFIDENCE_THRESHOLD=0.8

# Lower resolution to save bandwidth
IMAGE_WIDTH=1280
IMAGE_HEIGHT=720
```

## 💰 Cost Estimate

**Hardware**: ~$150-200 (one-time)

**Claude API** (per image): ~$0.003
- 1 hour ride @ 15s intervals = 240 images = $0.72
- Daily usage: ~$20-25/month
- Adjust `CAPTURE_INTERVAL` to reduce costs

**Mobile Data**: ~100-200KB per image upload

## 🏍️ Helmet Mounting Tips

1. **Camera Position**:
   - Mount on front/top of helmet
   - Angle 20-30° downward
   - Ensure clear field of view

2. **Pi Placement**:
   - Backpack or belt pouch
   - Use weatherproof case
   - Ensure good ventilation

3. **Power Management**:
   - 10,000mAh = 4-6 hours runtime
   - Consider portable solar panel for long rides

4. **Internet Connection**:
   - Phone hotspot (easiest)
   - USB 4G dongle
   - Or batch process when you get home

## 📊 Output Example

When garbage is detected, you'll receive an email like: