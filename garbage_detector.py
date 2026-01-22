#!/usr/bin/env python3
"""
Garbage Dump Detection System for Raspberry Pi
Captures images, detects garbage dumps using Claude API, and sends email alerts

GitHub: https://github.com/yourusername/helmet-garbage-detector
License: MIT
"""

import os
import time
import base64
import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from datetime import datetime
from io import BytesIO
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from picamera2 import Picamera2
import serial
import pynmea2

# Load environment variables from .env file
load_dotenv()

# ==================== CONFIGURATION ====================
# Required: Set these in your .env file
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ALERT_EMAIL = os.getenv("ALERT_EMAIL")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD")

# Detection settings (can be overridden in .env)
CAPTURE_INTERVAL = int(os.getenv("CAPTURE_INTERVAL", "15"))
COOLDOWN_DISTANCE = int(os.getenv("COOLDOWN_DISTANCE", "50"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))

# GPS settings (can be overridden in .env)
GPS_PORT = os.getenv("GPS_PORT", "/dev/ttyUSB0")
GPS_BAUDRATE = int(os.getenv("GPS_BAUDRATE", "9600"))

# Image settings (can be overridden in .env)
IMAGE_WIDTH = int(os.getenv("IMAGE_WIDTH", "1920"))
IMAGE_HEIGHT = int(os.getenv("IMAGE_HEIGHT", "1080"))
IMAGE_QUALITY = int(os.getenv("IMAGE_QUALITY", "85"))

# Optional: Save images locally
SAVE_DETECTIONS = os.getenv("SAVE_DETECTIONS", "true").lower() == "true"
SAVE_PATH = os.getenv("SAVE_PATH", "./detections")

# ==================== GPS MODULE ====================
class GPSReader:
    def __init__(self, port=GPS_PORT, baudrate=GPS_BAUDRATE):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.last_position = None
        
    def connect(self):
        """Connect to GPS module"""
        try:
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1)
            print(f"✓ GPS connected on {self.port}")
            return True
        except Exception as e:
            print(f"✗ GPS connection failed: {e}")
            return False
    
    def get_position(self):
        """Get current GPS position"""
        if not self.serial_conn:
            return None
            
        try:
            line = self.serial_conn.readline().decode('ascii', errors='replace')
            if line.startswith('$GPGGA') or line.startswith('$GNGGA'):
                msg = pynmea2.parse(line)
                if msg.latitude and msg.longitude:
                    self.last_position = {
                        'lat': msg.latitude,
                        'lon': msg.longitude,
                        'timestamp': datetime.utcnow().isoformat()
                    }
                    return self.last_position
        except Exception as e:
            print(f"GPS read error: {e}")
        
        return self.last_position
    
    def close(self):
        """Close GPS connection"""
        if self.serial_conn:
            self.serial_conn.close()


# ==================== CAMERA MODULE ====================
class CameraHandler:
    def __init__(self):
        self.camera = None
        
    def initialize(self):
        """Initialize Raspberry Pi camera"""
        try:
            self.camera = Picamera2()
            config = self.camera.create_still_configuration(
                main={"size": (IMAGE_WIDTH, IMAGE_HEIGHT)}
            )
            self.camera.configure(config)
            self.camera.start()
            time.sleep(2)
            print("✓ Camera initialized")
            return True
        except Exception as e:
            print(f"✗ Camera initialization failed: {e}")
            return False
    
    def capture_image(self):
        """Capture image and return as bytes"""
        try:
            img_array = self.camera.capture_array()
            from PIL import Image
            img = Image.fromarray(img_array)
            
            buffer = BytesIO()
            img.save(buffer, format='JPEG', quality=IMAGE_QUALITY)
            return buffer.getvalue()
        except Exception as e:
            print(f"Capture error: {e}")
            return None
    
    def close(self):
        """Close camera"""
        if self.camera:
            self.camera.stop()
            self.camera.close()


# ==================== GARBAGE DETECTOR ====================
class GarbageDetector:
    def __init__(self, api_key):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.recent_detections = []
        
    def analyze_image(self, image_bytes):
        """Send image to Claude API for garbage detection"""
        try:
            image_b64 = base64.b64encode(image_bytes).decode('utf-8')
            
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": image_b64
                                }
                            },
                            {
                                "type": "text",
                                "text": """Analyze this image for garbage dumps or illegal waste dumping. 
                                
Look for:
- Piles of garbage/trash on roadsides or public spaces
- Overflowing dumpsters or bins
- Illegal dumping sites
- Scattered waste in inappropriate locations

Respond ONLY with a JSON object (no markdown formatting):
{
    "garbage_detected": true/false,
    "confidence": 0.0-1.0,
    "description": "brief description of what you see",
    "severity": "low/medium/high"
}"""
                            }
                        ]
                    }
                ]
            )
            
            response_text = message.content[0].text.strip()
            if response_text.startswith('```'):
                response_text = response_text.split('\n', 1)[1].rsplit('\n', 1)[0]
            
            result = json.loads(response_text)
            return result
            
        except Exception as e:
            print(f"Detection error: {e}")
            return None
    
    def should_alert(self, current_location):
        """Check if we should alert based on location cooldown"""
        if not current_location:
            return True
            
        current_lat = current_location['lat']
        current_lon = current_location['lon']
        
        for detection in self.recent_detections:
            dist = self._calculate_distance(
                current_lat, current_lon,
                detection['lat'], detection['lon']
            )
            if dist < COOLDOWN_DISTANCE:
                return False
        
        self.recent_detections.append({
            'lat': current_lat,
            'lon': current_lon,
            'time': time.time()
        })
        
        self.recent_detections = [
            d for d in self.recent_detections 
            if time.time() - d['time'] < 3600
        ]
        
        return True
    
    @staticmethod
    def _calculate_distance(lat1, lon1, lat2, lon2):
        """Calculate distance between two GPS coordinates in meters"""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371000
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c


# ==================== EMAIL NOTIFICATION ====================
class EmailNotifier:
    def __init__(self, sender_email, sender_password):
        self.sender_email = sender_email
        self.sender_password = sender_password
        
    def send_alert(self, recipient, image_bytes, location, detection_info):
        """Send email alert with image and location"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = recipient
            msg['Subject'] = f"🚨 Garbage Dump Detected - {detection_info.get('severity', 'unknown').upper()}"
            
            if location:
                maps_link = f"https://www.google.com/maps?q={location['lat']},{location['lon']}"
                body = f"""
Garbage dump detected while monitoring!

Detection Details:
------------------
Confidence: {detection_info.get('confidence', 0) * 100:.1f}%
Severity: {detection_info.get('severity', 'unknown').upper()}
Description: {detection_info.get('description', 'N/A')}

Location:
---------
Latitude: {location['lat']:.6f}
Longitude: {location['lon']:.6f}
Timestamp: {location['timestamp']}

View on Google Maps:
{maps_link}

Please take appropriate action to clean up this location.

---
Automated Garbage Detection System
"""
            else:
                body = f"""
Garbage dump detected (GPS unavailable)

Detection Details:
------------------
Confidence: {detection_info.get('confidence', 0) * 100:.1f}%
Severity: {detection_info.get('severity', 'unknown').upper()}
Description: {detection_info.get('description', 'N/A')}

Location: GPS coordinates not available

---
Automated Garbage Detection System
"""
            
            msg.attach(MIMEText(body, 'plain'))
            
            image = MIMEImage(image_bytes)
            image.add_header('Content-Disposition', 'attachment', filename='garbage_dump.jpg')
            msg.attach(image)
            
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            print(f"✓ Alert email sent to {recipient}")
            return True
            
        except Exception as e:
            print(f"✗ Email send failed: {e}")
            return False


# ==================== MAIN APPLICATION ====================
class GarbageDumpMonitor:
    def __init__(self):
        self.camera = CameraHandler()
        self.gps = GPSReader()
        self.detector = GarbageDetector(ANTHROPIC_API_KEY)
        self.notifier = EmailNotifier(SENDER_EMAIL, SENDER_PASSWORD)
        self.running = False
        
        if SAVE_DETECTIONS:
            Path(SAVE_PATH).mkdir(parents=True, exist_ok=True)
        
    def initialize(self):
        """Initialize all components"""
        print("Initializing Garbage Dump Detection System...")
        print("=" * 50)
        
        if not self.camera.initialize():
            return False
        
        if not self.gps.connect():
            print("⚠ GPS not available - will operate without location data")
        
        print("=" * 50)
        print("✓ System ready!")
        return True
    
    def save_detection(self, image_bytes, location, detection_info):
        """Save detection image and metadata locally"""
        if not SAVE_DETECTIONS:
            return
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            img_path = Path(SAVE_PATH) / f"{timestamp}.jpg"
            with open(img_path, 'wb') as f:
                f.write(image_bytes)
            
            meta_path = Path(SAVE_PATH) / f"{timestamp}.json"
            metadata = {
                'timestamp': timestamp,
                'location': location,
                'detection': detection_info
            }
            with open(meta_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"💾 Saved to {img_path}")
            
        except Exception as e:
            print(f"Save error: {e}")
    
    def run(self):
        """Main monitoring loop"""
        self.running = True
        print(f"\n🔍 Monitoring started - capturing every {CAPTURE_INTERVAL} seconds")
        print("Press Ctrl+C to stop\n")
        
        try:
            while self.running:
                cycle_start = time.time()
                
                location = self.gps.get_position()
                if location:
                    print(f"📍 GPS: {location['lat']:.6f}, {location['lon']:.6f}")
                
                print("📷 Capturing image...", end=" ")
                image_bytes = self.camera.capture_image()
                
                if not image_bytes:
                    print("failed!")
                    time.sleep(CAPTURE_INTERVAL)
                    continue
                print("done")
                
                print("🤖 Analyzing with Claude...", end=" ")
                result = self.detector.analyze_image(image_bytes)
                
                if not result:
                    print("failed!")
                    time.sleep(CAPTURE_INTERVAL)
                    continue
                print("done")
                
                if result.get('garbage_detected') and result.get('confidence', 0) >= CONFIDENCE_THRESHOLD:
                    print(f"⚠ GARBAGE DETECTED! Confidence: {result['confidence']*100:.1f}%")
                    print(f"   Severity: {result.get('severity', 'unknown')}")
                    print(f"   Description: {result.get('description', 'N/A')}")
                    
                    self.save_detection(image_bytes, location, result)
                    
                    if self.detector.should_alert(location):
                        print("📧 Sending alert email...", end=" ")
                        if self.notifier.send_alert(ALERT_EMAIL, image_bytes, location, result):
                            print("done!")
                        else:
                            print("failed!")
                    else:
                        print("⏸ Skipping alert (too close to recent detection)")
                else:
                    print(f"✓ No garbage detected (confidence: {result.get('confidence', 0)*100:.1f}%)")
                
                elapsed = time.time() - cycle_start
                wait_time = max(0, CAPTURE_INTERVAL - elapsed)
                if wait_time > 0:
                    print(f"⏳ Waiting {wait_time:.1f}s until next capture...\n")
                    time.sleep(wait_time)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Stopping monitor...")
            self.running = False
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        print("Cleaning up...")
        self.camera.close()
        self.gps.close()
        print("✓ Shutdown complete")


# ==================== ENTRY POINT ====================
def validate_config():
    """Validate required configuration"""
    missing = []
    
    if not ANTHROPIC_API_KEY:
        missing.append("ANTHROPIC_API_KEY")
    if not ALERT_EMAIL:
        missing.append("ALERT_EMAIL")
    if not SENDER_EMAIL:
        missing.append("SENDER_EMAIL")
    if not SENDER_PASSWORD:
        missing.append("SENDER_PASSWORD")
    
    if missing:
        print("⚠ ERROR: Missing required environment variables:")
        for var in missing:
            print(f"   - {var}")
        print("\nPlease create a .env file with these variables.")
        print("See .env.example for template.")
        return False
    
    return True


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════╗
║   Garbage Dump Detection System for Helmet      ║
║              Powered by Claude AI                ║
╚══════════════════════════════════════════════════╝
    """)
    
    if not validate_config():
        exit(1)
    
    monitor = GarbageDumpMonitor()
    if monitor.initialize():
        monitor.run()
    else:
        print("✗ Failed to initialize system")
        exit(1)