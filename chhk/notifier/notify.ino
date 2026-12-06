// CHHK notifier: ESP32-C3 SuperMini + SSD1306 128x32 I2C OLED
// Connects to configured WiFi, polls a configured CHHK node status URL
// every 60s, parses JSON {"pending": N}, flashes the onboard LED when the
// new-message count changes, renders "CHHK: N new" on the OLED, and
// deep-sleeps 60s between polls.
#include <Wire.h>
#include <WiFi.h>
#include <WiFiClient.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 32
#define OLED_RESET -1
#define POLL_INTERVAL_MS 60000UL
#define LED_PIN 16                  // onboard LED on ESP32-C3 SuperMini

// ---- Config: edit these for your deployment ----
const char* WIFI_SSID     = "YOUR_SSID";
const char* WIFI_PASSWORD = "YOUR_PASS";
const char* STATUS_HOST   = "192.168.1.10";   // CHHK node on your LAN
const int   STATUS_PORT   = 8001;
const char* STATUS_PATH   = "/status";        // returns {"pending": N}

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
int lastCount = -1;

// Render "CHHK: N new" on the OLED.
void renderDisplay(int n) {
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(2);
  display.setCursor(0, 8);
  display.print("CHHK: ");
  display.print(n);
  display.print(" new");
  display.display();
}

// Poll the CHHK node status URL and parse {"pending": N}.
void pollStatus() {
  WiFiClient client;
  if (!client.connect(STATUS_HOST, STATUS_PORT)) return;
  client.print(String("GET ") + STATUS_PATH + " HTTP/1.1\r\n"
               "Host: " + String(STATUS_HOST) + "\r\n"
               "Connection: close\r\n\r\n");
  String body = "";
  while (client.available()) body += (char)client.read();
  client.stop();
  int idx = body.indexOf("\"pending\":");
  if (idx < 0) return;
  int n = body.substring(idx + 10).toInt();
  if (n != lastCount) {
    lastCount = n;
    // Flash the onboard LED on new-message count change.
    for (int i = 0; i < 3; i++) {
      digitalWrite(LED_PIN, HIGH);
      delay(150);
      digitalWrite(LED_PIN, LOW);
      delay(150);
    }
    renderDisplay(n);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  Wire.begin(4, 5);            // SDA=GPIO4, SCL=GPIO5 (SuperMini friendly)
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(2);
  display.setCursor(0, 8);
  display.print("CHHK...");
  display.display();
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("WiFi connected, IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("WiFi failed, retrying on next poll");
  }
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    pollStatus();
  }
  // Deep-sleep 60s between polls.
  esp_deep_sleep_start(POLL_INTERVAL_MS);
}
