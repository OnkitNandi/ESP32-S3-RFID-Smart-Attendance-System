/*
 * =====================================================================
 * SETUP & UPLOAD INSTRUCTIONS (ARDUINO IDE):
 * 1. Open this file in Arduino IDE and select your board (ESP32S3 Dev Module).
 * 2. Install required libraries via Library Manager:
 *    - MFRC522
 *    - Adafruit GFX Library
 *    - Adafruit SH110X
 *    - ArduinoJson
 * 3. Update 'ssid', 'password', and 'serverURL' (your PC's IPv4 address) below.
 * 4. Connect your ESP32-S3 via USB, select the correct COM Port, and click Upload.
 * =====================================================================
 */
#include <WiFi.h>
#include <HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SH110X.h>
#include <ArduinoJson.h>

// ================= WIFI & SERVER CONFIG =================
const char *ssid = "YOUR_WIFI_NAME";         // Enter your Wi-Fi SSID
const char *password = "YOUR_WIFI_PASSWORD"; // Enter your Wi-Fi Password

// Enter your Laptop/PC IPv4 address below
String serverURL = "http://YOUR_IPV4_ADDRESS:5000/scan";

// ================= PIN DEFINITIONS (Safe Pins) =================
// RFID RC522 Pins
#define SS_PIN 21
#define RST_PIN 14
#define SCK_PIN 47
#define MISO_PIN 45
#define MOSI_PIN 48

// 1.3" OLED I2C Pins
#define OLED_SDA 1
#define OLED_SCL 2
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1

// LEDs & Buzzer Pins
#define GREEN_LED 41
#define RED_LED 3
#define BUZZER_PIN 42

// Objects
MFRC522 rfid(SS_PIN, RST_PIN);
Adafruit_SH1106G display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

void setup()
{
    Serial.begin(115200);

    // Initialize LED and Buzzer pins
    pinMode(GREEN_LED, OUTPUT);
    pinMode(RED_LED, OUTPUT);
    pinMode(BUZZER_PIN, OUTPUT);
    digitalWrite(GREEN_LED, LOW);
    digitalWrite(RED_LED, LOW);
    digitalWrite(BUZZER_PIN, HIGH); // Buzzer OFF

    // 1. Initialize OLED display
    Wire.begin(OLED_SDA, OLED_SCL);
    if (!display.begin(0x3C, true))
    {
        Serial.println("OLED allocation failed");
    }
    showOLED("System Booting...", "Connecting Wi-Fi");

    // 2. Connect to Wi-Fi
    WiFi.begin(ssid, password);
    Serial.print("Connecting to WiFi");
    while (WiFi.status() != WL_CONNECTED)
    {
        delay(500);
        Serial.print(".");
    }
    Serial.println("\nWiFi Connected!");
    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());

    // 3. Initialize custom SPI bus for RC522
    SPI.begin(SCK_PIN, MISO_PIN, MOSI_PIN, SS_PIN);
    rfid.PCD_Init();
    Serial.println("RFID Reader Ready!");

    showOLED("READY TO SCAN", "Tap your RFID Card");
}

void loop()
{
    // Check for a new RFID card
    if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial())
    {
        return;
    }

    // Convert card UID to uppercase Hex string
    String cardUID = "";
    for (byte i = 0; i < rfid.uid.size; i++)
    {
        if (rfid.uid.uidByte[i] < 0x10)
        {
            cardUID += "0";
        }
        cardUID += String(rfid.uid.uidByte[i], HEX);
    }
    cardUID.toUpperCase();

    // Print scanned UID on Serial Monitor and OLED
    Serial.println("=================================");
    Serial.println("Scanned Card UID: " + cardUID);
    Serial.println("=================================");

    showOLED("Card Detected!", "UID: " + cardUID + "\nChecking...");

    // Send UID data to Python server via Wi-Fi
    if (WiFi.status() == WL_CONNECTED)
    {
        HTTPClient http;
        http.begin(serverURL);
        http.addHeader("Content-Type", "application/json");

        String jsonPayload = "{\"uid\":\"" + cardUID + "\"}";
        int httpResponseCode = http.POST(jsonPayload);

        if (httpResponseCode > 0)
        {
            String response = http.getString();
            Serial.println("Server Response: " + response);

            // Parse server JSON response
            StaticJsonDocument<256> doc;
            deserializeJson(doc, response);
            const char *status = doc["status"];

            if (String(status) == "VALID")
            {
                String studentName = doc["name"].as<String>();
                String rollNo = doc["roll"].as<String>();
                handleValidCard(studentName, rollNo);
            }
            else
            {
                handleInvalidCard(cardUID);
            }
        }
        else
        {
            Serial.print("HTTP Error: ");
            Serial.println(httpResponseCode);
            showOLED("Server Error!", "Check Laptop IP");
            delay(2000);
        }
        http.end();
    }
    else
    {
        showOLED("Wi-Fi Lost!", "Reconnecting...");
    }

    // Halt RFID card communication
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();

    delay(1500);
    showOLED("READY TO SCAN", "Tap your RFID Card");
}

// ================= HELPER FUNCTIONS =================

// Valid Card: Green LED + 1 Long Beep
void handleValidCard(String name, String roll)
{
    showOLED("ACCESS GRANTED", name + "\n" + roll);
    digitalWrite(GREEN_LED, HIGH);
    digitalWrite(BUZZER_PIN, LOW);
    delay(400); // 1 long beep
    digitalWrite(BUZZER_PIN, HIGH);
    delay(1500);
    digitalWrite(GREEN_LED, LOW);
}

// Invalid Card: Red LED + 2 Short Beeps
void handleInvalidCard(String uid)
{
    showOLED("INVALID CARD!", "UID: " + uid + "\nNot Registered");
    digitalWrite(RED_LED, HIGH);

    // Beep 1
    digitalWrite(BUZZER_PIN, LOW);
    delay(150);
    digitalWrite(BUZZER_PIN, HIGH);
    delay(150);

    // Beep 2
    digitalWrite(BUZZER_PIN, LOW);
    delay(150);
    digitalWrite(BUZZER_PIN, HIGH);

    delay(1500);
    digitalWrite(RED_LED, LOW);
}

// OLED Text Display Helper
void showOLED(String title, String body)
{
    display.clearDisplay();
    display.setTextColor(SH110X_WHITE);

    display.setTextSize(1);
    display.setCursor(0, 5);
    display.println(title);
    display.drawLine(0, 16, 128, 16, SH110X_WHITE);

    display.setCursor(0, 25);
    display.println(body);
    display.display();
}