import socket
import time
from machine import UART, Pin

def crc16(data):
    crc = 0xFFFF
    for pos in data:
        crc ^= pos
        for _ in range(8):
            if (crc & 1) != 0:
                crc >>= 1
                crc ^= 0xA001
            else:
                crc >>= 1
    return crc.to_bytes(2, 'little')

class ModbusBridge:
    def __init__(self, uart_id=1, tx_pin=7, rx_pin=6, baudrate=9600, dir_pin=None):
        self.uart = UART(uart_id, baudrate=baudrate, tx=Pin(tx_pin), rx=Pin(rx_pin), timeout=50)
        self.dir_pin = None
        if dir_pin is not None:
            self.dir_pin = Pin(dir_pin, Pin.OUT, value=0)

    def set_tx_mode(self):
        if self.dir_pin is not None:
            self.dir_pin.value(1)
            time.sleep_ms(1)

    def set_rx_mode(self):
        if self.dir_pin is not None:
            time.sleep_ms(1)
            self.dir_pin.value(0)

    def start_server(self, host='0.0.0.0', port=502):
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((host, port))
        server_socket.listen(1)
        print('Modbus TCP server listening on {}:{}'.format(host, port))

        while True:
            try:
                client_socket, client_address = server_socket.accept()
                print('Connection from client: {}'.format(client_address))
                self.handle_client(client_socket)
            except Exception as e:
                print('Error accepting connection: {}'.format(e))
                time.sleep(1)

    def handle_client(self, client_socket):
        client_socket.settimeout(5.0)
        while True:
            try:
                header = client_socket.recv(7)
                if not header or len(header) < 7:
                    break

                transaction_id = header[0:2]
                protocol_id = header[2:4]
                length = int.from_bytes(header[4:6], 'big')
                unit_id = header[6:7]

                if protocol_id != b'\x00\x00':
                    print('Unsupported protocol ID in header')
                    break

                pdu_len = length - 1
                if pdu_len <= 0:
                    continue
                
                pdu = client_socket.recv(pdu_len)
                if not pdu or len(pdu) < pdu_len:
                    break

                rtu_req = unit_id + pdu
                rtu_req_with_crc = rtu_req + crc16(rtu_req)

                while self.uart.any():
                    self.uart.read()

                self.set_tx_mode()
                self.uart.write(rtu_req_with_crc)
                self.set_rx_mode()

                time.sleep_ms(10)
                rtu_res = self.uart.read()

                if rtu_res and len(rtu_res) >= 4:
                    received_crc = rtu_res[-2:]
                    calculated_crc = crc16(rtu_res[:-2])

                    if received_crc == calculated_crc:
                        res_pdu = rtu_res[1:-2]
                        res_unit_id = rtu_res[0:1]

                        res_len = len(res_pdu) + 1
                        res_len_bytes = res_len.to_bytes(2, 'big')

                        tcp_response = transaction_id + b'\x00\x00' + res_len_bytes + res_unit_id + res_pdu
                        client_socket.sendall(tcp_response)
                    else:
                        print('CRC mismatch in Modbus RTU response')
                else:
                    print('No response or incomplete response from RTU device')

            except socket.timeout:
                continue
            except Exception as e:
                print('Excepting handling client: {}'.format(e))
                break

        client_socket.close()
        print('Client disconnected')
