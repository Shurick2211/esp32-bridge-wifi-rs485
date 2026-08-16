import bluetooth
import struct

_UART_UUID = bluetooth.UUID('6E400001-B5A3-F393-E0A9-E50E24DCCA9E')
_UART_TX = (
    bluetooth.UUID('6E400003-B5A3-F393-E0A9-E50E24DCCA9E'),
    bluetooth.FLAG_NOTIFY,
)
_UART_RX = (
    bluetooth.UUID('6E400002-B5A3-F393-E0A9-E50E24DCCA9E'),
    bluetooth.FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE,
)
_UART_SERVICE = (
    _UART_UUID,
    (_UART_TX, _UART_RX),
)

_IRQ_CENTRAL_CONNECT = 1
_IRQ_CENTRAL_DISCONNECT = 2
_IRQ_GATTS_WRITE = 3

class ESP32BLEUART:
    def __init__(self, name="ESP32-C3-BLE"):
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        self._ble.irq(self._irq)
        ((self._tx_handle, self._rx_handle),) = self._ble.gatts_register_services((_UART_SERVICE,))
        self._connections = set()
        self._write_callback = None
        self._connect_callback = None
        self._disconnect_callback = None
        self._name = name
        
        # Build payloads to stay under the 31-byte BLE limit
        self._payload = self._advertising_payload(limited_discoverable=True, services=[_UART_UUID])
        self._scan_resp = self._advertising_payload(limited_discoverable=False, name=self._name)
        
        self.start_advertising()

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data
            self._connections.add(conn_handle)
            print(f"[{self._name}] Client connected: {conn_handle}")
            if self._connect_callback:
                self._connect_callback(conn_handle)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data
            if conn_handle in self._connections:
                self._connections.remove(conn_handle)
            print(f"[{self._name}] Client disconnected: {conn_handle}")
            if self._disconnect_callback:
                self._disconnect_callback(conn_handle)
            self.start_advertising()
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, value_handle = data
            if value_handle == self._rx_handle:
                received_data = self._ble.gatts_read(self._rx_handle)
                try:
                    text = received_data.decode("utf-8").strip()
                except UnicodeError:
                    text = str(received_data)
                if self._write_callback:
                    self._write_callback(text)

    def is_connected(self):
        return len(self._connections) > 0

    def send(self, data):
        if not self.is_connected():
            return False
        if isinstance(data, str):
            data = data.encode("utf-8")
        for conn_handle in self._connections:
            try:
                self._ble.gatts_notify(conn_handle, self._tx_handle, data)
            except Exception as e:
                print(f"Error sending data: {e}")
        return True

    def start_advertising(self):
        print(f"[{self._name}] Starting BLE advertising...")
        # Use resp_data to pass the scan response containing the name
        self._ble.gap_advertise(100000, adv_data=self._payload, resp_data=self._scan_resp)

    def stop_advertising(self):
        self._ble.gap_advertise(None)

    def on_received(self, callback):
        self._write_callback = callback

    def on_connect(self, callback):
        self._connect_callback = callback

    def on_disconnect(self, callback):
        self._disconnect_callback = callback

    def _advertising_payload(self, limited_discoverable=True, br_edr_supported=False, name=None, services=None):
        payload = bytearray()
        def _append(adv_type, value):
            nonlocal payload
            payload.append(len(value) + 1)
            payload.append(adv_type)
            payload.extend(value)
            
        # Append flags only for primary advertising payload
        if services is not None or limited_discoverable:
            flags = (0x01 if limited_discoverable else 0x02) | (0 if br_edr_supported else 0x04)
            _append(0x01, struct.pack("B", flags))
            
        if name:
            _append(0x09, name.encode("utf-8"))
            
        if services:
            for uuid in services:
                b = bytes(uuid)
                if len(b) == 2:
                    _append(0x03, b)
                elif len(b) == 4:
                    _append(0x05, b)
                elif len(b) == 16:
                    _append(0x07, b)
        return payload
