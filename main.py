import _thread
import time
from wifi_conneciotn import connect_wifi, wifi_scan, available_wifi
from ble_uart import ESP32BLEUART
from led_control import LEDController

TZ_OFFSET = 2 * 3600

def get_current_time():
  try:
    current_time = time.localtime(time.time() + TZ_OFFSET)
    formatted_time = "{:02}:{:02}".format(current_time[3], current_time[4])
    return f"Time: {formatted_time}"
  except Exception as e:
    return f"Getting time error: {str(e)}"

ble = None
bridge_started = False
led_controller = LEDController()

def start_modbus_bridge():
    global bridge_started
    if bridge_started:
        return
    try:
        from modbus_bridge import ModbusBridge
        bridge = ModbusBridge(tx_pin=7, rx_pin=6, dir_pin=10)
        _thread.start_new_thread(bridge.start_server, ())
        print("Modbus TCP to RTU Bridge started in background!")
        bridge_started = True
    except Exception as e:
        print("Failed to start Modbus Bridge:", e)

def initial_wifi_connect():
    try:
        wlan = connect_wifi()
        if wlan and wlan.isconnected():
            print("Wifi connected!")
            print(available_wifi())
            start_modbus_bridge()
        else:
            print("Wifi connection skipped or failed.")
    except Exception as e:
        print("Initial wifi connection error:", e)

def wifi_connect_thread(ssid, password):
    """Background thread to connect to Wi-Fi without blocking BLE."""
    try:
        wlan = connect_wifi(ssid, password)
        if wlan and wlan.isconnected():
            ble.send(f"Connected to {ssid}! IP: {wlan.ifconfig()[0]}\r\n")
            start_modbus_bridge()
        else:
            ble.send(f"Failed to connect to {ssid}\r\n")
    except Exception as e:
        ble.send(f"Connection thread error: {e}\r\n")

def on_ble_message(message):
    print(f"[BLE Received] {message}")
    
    # Split the message to parse commands (e.g. "connect SSID PASSWORD")
    parts = message.split(None, 2)
    
    if len(parts) > 0 and parts[0].lower() == "connect":
        if len(parts) >= 2:
            ssid = parts[1]
            password = parts[2] if len(parts) == 3 else ""
            ble.send(f"Connecting to '{ssid}' in background...\r\n")
            # Start background thread to keep BLE active
            _thread.start_new_thread(wifi_connect_thread, (ssid, password))
        else:
            ble.send("Format error. Use: connect <ssid> [password]\r\n")
            
    elif message.lower() == "led":
        is_on = led_controller.toggle()
        state_str = "ON" if is_on else "OFF"
        ble.send(f"LED is now {state_str}\r\n")
            
    elif message.lower() == "scan":
        ble.send("Scanning for Wi-Fi networks...\r\n")
        try:
            scanned = wifi_scan()
            if scanned:
                ble.send("Available Networks:\r\n")
                for net in scanned:
                    ble.send(f" - {net['ssid']}: {net['signal']}%\r\n")
                    time.sleep_ms(50)
                ble.send("Scan complete.\r\n")
            else:
                ble.send("No networks found or error during scan.\r\n")
        except Exception as e:
            ble.send(f"Scan error: {e}\r\n")
            
    elif message.lower() == "time":
        current_time_str = get_current_time()
        ble.send(f"Current {current_time_str}\r\n")
        
    elif message.lower() == "hello":
        ble.send("Hello from ESP32-C3!\r\n")
        
    elif message.lower() == "help":
        ble.send("Available commands:\r\n")
        ble.send(" - help: Show this help message\r\n")
        ble.send(" - hello: Say hello\r\n")
        ble.send(" - led: Toggle the onboard LED (ON/OFF)\r\n")
        ble.send(" - scan: Scan for available Wi-Fi networks\r\n")
        ble.send(" - connect <ssid> [password]: Connect to Wi-Fi\r\n")
        ble.send(" - time: Show current system time\r\n")
        
    else:
        ble.send(f"Echo: {message}\r\n")

def start():
    global ble
    print("ESP32-C3-Mini program starting...")

    ble = ESP32BLEUART("ESP32-C3-BLE")
    ble.on_received(on_ble_message)
    ble.on_connect(lambda conn: ble.send("Welcome to ESP32-C3-Mini BLE Server!\r\n"))

    # Initial connection attempt with default credentials in a background thread
    _thread.start_new_thread(initial_wifi_connect, ())

    print("BLE server is running. Connect your phone!")
    while True:
        time.sleep(1)

start()
