# ESP32-C3 Mini — BLE-Configured Wi-Fi & Modbus TCP↔RTU Bridge

A MicroPython firmware project for the **ESP32-C3-Mini** that turns the board into a
**BLE-controlled gateway**: configure Wi-Fi over Bluetooth from your phone, then let the
board bridge **Modbus TCP** requests (from a PC/SCADA on the network) to a
**Modbus RTU** device wired to its UART.

---

## ✨ Features

- 📶 **BLE UART console** — a Nordic UART Service (NUS)-compatible GATT server for
  sending text commands from any BLE serial terminal app (e.g. *Serial Bluetooth Terminal*,
  *nRF Connect*).
- 🌐 **Wi-Fi provisioning over BLE** — scan networks and connect to Wi-Fi without ever
  touching the board's source code or a serial cable.
- 🔁 **Modbus TCP → RTU bridge** — exposes a Modbus TCP server (port `502`) and forwards
  requests to a Modbus RTU slave over UART/RS-485, returning the response back over TCP.
- 💡 **Onboard LED control** — toggle the status LED remotely via BLE.
- 🕒 **NTP time sync** — automatically synchronizes system time once Wi-Fi connects.
- 🧵 **Non-blocking design** — Wi-Fi connection and network scans run on background
  threads so the BLE link never freezes.

---

## 🗂️ Project Structure

| File                   | Responsibility                                                            |
|------------------------|----------------------------------------------------------------------------|
| `main.py`              | Entry point — wires BLE, Wi-Fi, LED and Modbus bridge together; command router |
| `boot.py`              | MicroPython boot script (runs on every power-up / wake)                   |
| `ble_uart.py`          | `ESP32BLEUART` class — BLE GATT server implementing the Nordic UART Service |
| `wifi_conneciotn.py`   | Wi-Fi helpers: scanning, connecting, reconnecting, NTP time sync           |
| `led_control.py`       | `LEDController` class — simple active-low GPIO LED driver                 |
| `modbus_bridge.py`     | `ModbusBridge` class — Modbus TCP server that relays frames to RTU over UART |

---

## 🔌 Hardware

- **Board:** ESP32-C3-Mini (or compatible ESP32-C3 module) running MicroPython.
- **Onboard LED:** GPIO `8` (active-low).
- **RS-485 / Modbus RTU UART:** UART1 — `TX = GPIO 7`, `RX = GPIO 6`, `DIR (DE/RE) = GPIO 10`.
- An RS-485 transceiver module is expected between the ESP32 UART and the Modbus RTU
  slave device, with the direction pin controlling transmit/receive switching.

---

## 🚀 Getting Started

### 1. Flash MicroPython

Flash the latest MicroPython firmware for ESP32-C3 to the board (e.g. with `esptool.py`).

### 2. Upload the project files

Copy all `.py` files to the board's filesystem, for example with
[`mpremote`](https://docs.micropython.org/en/latest/reference/mpremote.html) or
[`ampy`](https://github.com/scientifichackers/ampy):

```bash
mpremote connect <PORT> fs cp boot.py main.py ble_uart.py wifi_conneciotn.py led_control.py modbus_bridge.py :
```

### 3. Power up the board

On boot, `main.py` starts automatically:

- Starts BLE advertising as **`ESP32-C3-BLE`**.
- Attempts to connect to Wi-Fi with default credentials in the background.
- Starts the Modbus TCP↔RTU bridge once Wi-Fi is connected.

### 4. Connect over BLE

Pair with a BLE UART terminal app and connect to the **`ESP32-C3-BLE`** device
(Nordic UART Service UUID `6E400001-B5A3-F393-E0A9-E50E24DCCA9E`).

---

## 💬 BLE Command Reference

Send these commands as plain text over the BLE UART RX characteristic:

| Command                        | Description                                    |
|---------------------------------|------------------------------------------------|
| `help`                          | Show the list of available commands            |
| `hello`                         | Simple connectivity check                       |
| `led`                            | Toggle the onboard LED ON/OFF                   |
| `scan`                           | Scan and list nearby Wi-Fi networks with signal strength |
| `connect <ssid> [password]`     | Connect the board to a Wi-Fi network            |
| `time`                           | Show the current synchronized time              |
| *(anything else)*               | Echoed back for debugging                       |

**Example:**

```
> connect MyHomeNetwork MyPassword123
< Connecting to 'MyHomeNetwork' in background...
< Connected to MyHomeNetwork! IP: 192.168.1.42
```

---

## 🔄 Modbus TCP↔RTU Bridge

Once Wi-Fi is connected, the board listens on **TCP port `502`** and:

1. Accepts a Modbus TCP (MBAP) frame from a client (PLC, SCADA, `pymodbus`, etc.).
2. Strips the MBAP header and appends a CRC16 to form a Modbus RTU frame.
3. Transmits the RTU frame over UART (with RS-485 direction control).
4. Waits for the RTU slave's response, validates its CRC.
5. Repackages the response as a Modbus TCP frame and returns it to the client.

This lets standard Modbus TCP masters talk transparently to RTU-only field devices.

---

## ⚠️ Notes

- Default Wi-Fi credentials in `wifi_conneciotn.py` are placeholders for initial
  bring-up — replace them with your own network's SSID/password, or configure the
  device over BLE using the `connect` command instead of hardcoding secrets.
- The Modbus TCP server currently handles **one client connection at a time**.