# CHHK Notifier — BOM & Build Notes

Hardware for the ESP32-C3 SuperMini CHHK notifier (see `notify.ino`).
All parts are Amazon-sourced.

## Parts List

| # | Part | Amazon item (search) | Price (USD) |
|---|------|----------------------|-------------|
| 1 | ESP32-C3 SuperMini board | "ESP32-C3 SuperMini" | $5.99 |
| 2 | SSD1306 I2C OLED display, 128x32 | "SSD1306 OLED 128x32 I2C" | $6.99 |
| 3 | Jumper wires (4x) | "Jumper wires" | $1.99 |

**Total: $14.97** (under $15)

## Wiring Notes

- **SDA (I2C data)**: ESP32-C3 GPIO4 → OLED SDA
- **SCL (I2C clock)**: ESP32-C3 GPIO5 → OLED SCL
- **VCC**: 3.3V → OLED VCC
- **GND**: GND → OLED GND
- **Onboard LED**: GPIO16 (built into SuperMini, no wiring needed)

## Flashing Instructions

1. Install the **Arduino IDE** (https://arduino.cc/en/software).
2. Add the ESP32 board package:
   - Go to **File → Preferences** (or **Arduino → Preferences** on macOS).
   - Add this to the **Additional Boards Manager URLs** field:
     ```
     https://raw.githubusercontent.com/espressif/arduino-esp/main/packages/esp32/index.json
     ```
   - Go to **Tools → Board → Boards Manager**, search for "esp32", and install the **ESP32** package.
3. Connect the ESP32-C3 SuperMini via USB-C.
4. In the Arduino IDE:
   - **Tools → Board → ESP32 → ESP32C3 Dev Module**
   - **Tools → Port** → select the COM port (Windows) or `/dev/cu.*` (macOS)
   - **Tools → Serial Monitor** → set to 115200
5. Open `notify.ino`, edit the config section at the top with your WiFi credentials and CHHK node URL.
6. Click **Upload** to flash the sketch.

## Note on Hardware Validation

Hardware validation is a future task — the loop cannot touch physical parts in this environment. The deliverable is the sketch + BOM compiling cleanly per syntax review.
