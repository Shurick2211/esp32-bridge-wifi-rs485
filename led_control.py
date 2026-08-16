from machine import Pin

class LEDController:
    def __init__(self, pin_no=8):
        self.pin = Pin(pin_no, Pin.OUT, value=1)

    def on(self):
        self.pin.value(0)

    def off(self):
        self.pin.value(1)

    def toggle(self):
        current_val = self.pin.value()
        new_val = 1 - current_val
        self.pin.value(new_val)
        return self.is_on()

    def is_on(self):
        return self.pin.value() == 0
