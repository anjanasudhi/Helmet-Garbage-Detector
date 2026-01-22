#!/bin/bash
# Quick setup script for Helmet Garbage Detector

echo "🚀 Setting up Helmet Garbage Detector..."

# Update system
echo "📦 Updating system..."
sudo apt update && sudo apt upgrade -y

# Install dependencies
echo "📦 Installing dependencies..."
sudo apt install -y python3-pip python3-picamera2 python3-serial python3-pil gpsd gpsd-clients

# Install Python packages
echo "🐍 Installing Python packages..."
pip3 install -r requirements.txt

# Create .env from example
if [ ! -f .env ]; then
    echo "⚙️  Creating .env file..."
    cp .env.example .env
    echo "✅ Please edit .env with your credentials:"
    echo "   nano .env"
else
    echo "⚠️  .env already exists, skipping..."
fi

# Create detections directory
mkdir -p detections

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env with your API keys: nano .env"
echo "2. Enable camera: sudo raspi-config (Interface Options -> Camera)"
echo "3. Reboot: sudo reboot"
echo "4. Run: python3 garbage_detector.py"