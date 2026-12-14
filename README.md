# ESP32-S3 RFID Smart Attendance System

A wireless IoT-based attendance tracking system built with the **ESP32-S3 N16R8 CAM**, **MFRC522 RFID Reader**, **1.3" I2C OLED Display**, **Python (Flask)** backend, and **MySQL** database with a live web dashboard.

---

## System Workflow

1. **Card Scan:** User taps an RFID card/tag on the RC522 reader.
2. **Wireless Verification:** ESP32-S3 sends the card UID over Wi-Fi (`HTTP POST`) to the Python Flask backend.
3. **Database Validation:**
   - **Valid Card:** Entry is logged into MySQL (`attendance_logs`), OLED displays the student's name and roll number, **Green LED** turns ON, and the buzzer sounds **1 long beep**.
   - **Invalid Card:** No record is saved, OLED displays `"INVALID CARD!"`, **Red LED** turns ON, and the buzzer sounds **2 short beeps**.
4. **Live Dashboard:** Web interface auto-refreshes to display real-time attendance logs and allows registering new RFID cards.

---

## Hardware Components

- **Microcontroller:** ESP32-S3 N16R8 CAM Development Board
- **RFID Module:** MFRC522 (13.56 MHz SPI)
- **Display:** 1.3-inch I2C OLED Display (SH1106 / SSD1306)
- **Audio:** 3-Pin Active-LOW Buzzer Module
- **Indicators:** 3x LEDs (White, Green, Red) + 3x 330Ω Resistors
- **Power:** USB Cable / 5V Powerbank (for portable wireless operation)

---

## Circuit Diagram & Safe Pinout (Camera & PSRAM Conflict-Free)

On the ESP32-S3 N16R8 CAM board, **GPIO 4–18** (Camera), **GPIO 19–20** (Native USB), **GPIO 35–37** (Octal PSRAM), and **GPIO 38–40** (MicroSD) are reserved. The wiring below uses safe GPIOs so Wi-Fi and camera peripherals remain unaffected.

### 1. Power Rails

| ESP32-S3 Pin | Breadboard Rail          |
| :----------- | :----------------------- |
| `3V3`        | Positive (`+`) 3.3V Rail |
| `GND`        | Negative (`-`) GND Rail  |

### 2. MFRC522 RFID Reader (SPI)

| RC522 Pin  | ESP32-S3 / Rail | Notes              |
| :--------- | :-------------- | :----------------- |
| `3.3V`     | 3.3V Rail       | Strictly 3.3V only |
| `GND`      | GND Rail        | Common Ground      |
| `SDA (SS)` | **GPIO 21**     | Chip Select        |
| `SCK`      | **GPIO 47**     | SPI Clock          |
| `MOSI`     | **GPIO 48**     | SPI Master Out     |
| `MISO`     | **GPIO 45**     | SPI Master In      |
| `RST`      | **GPIO 14**     | Reset              |
| `IRQ`      | _Not Connected_ | Unused             |

### 3. 1.3" OLED Display (I2C)

| OLED Pin | ESP32-S3 / Rail | Notes            |
| :------- | :-------------- | :--------------- |
| `VCC`    | 3.3V Rail       | Power            |
| `GND`    | GND Rail        | Common Ground    |
| `SDA`    | **GPIO 1**      | Custom I2C Data  |
| `SCL`    | **GPIO 2**      | Custom I2C Clock |

### 4. Buzzer & Status LEDs

| Component        | Pin / Leg              | Connect To                       | Function                     |
| :--------------- | :--------------------- | :------------------------------- | :--------------------------- |
| **3-Pin Buzzer** | `VCC` / `GND` / `I/O`  | `3.3V` / `GND` / **GPIO 42**     | Active-LOW audio alert       |
| **White LED**    | Anode (`+`) via `330Ω` | **3.3V Rail** (Cathode to `GND`) | Always-ON Power Indicator    |
| **Green LED**    | Anode (`+`) via `330Ω` | **GPIO 41** (Cathode to `GND`)   | Valid Card / Access Granted  |
| **Red LED**      | Anode (`+`) via `330Ω` | **GPIO 40** (Cathode to `GND`)   | Invalid Card / Access Denied |

---

## Setup & Installation Guide

### Step 1: Database Setup (XAMPP)

1. Start **Apache** and **MySQL** in XAMPP Control Panel.
2. Open `http://localhost/phpmyadmin` and import `database/rfid_attendance.sql`.

### Step 2: Backend Server Setup

1. Navigate to the `backend` folder:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
