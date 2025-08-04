import time
from machine import Pin


class PinTimer:
    def __init__(self, pin_number, active_on_high=True, debounce_ms=10, offset_ms=0):
        self.start_time = None
        self.total_time = 0
        self.is_running = False

        self.irq = None

        self.debounce_ms = debounce_ms
        self.last_interrupt_time = 0
        self.active_value = 1 if active_on_high else 0
        self.pin = Pin(
            pin_number, Pin.IN, Pin.PULL_DOWN if active_on_high else Pin.PULL_UP
        )
        self.pin.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._pin_isr)

        self.offset_ms = offset_ms

    def _pin_isr(self, pin):
        """Interrupt service routine for pin state changes with anti-bounce"""
        current_time = time.ticks_ms()

        # Check if enough time has passed since last interrupt (debounce)
        if time.ticks_diff(current_time, self.last_interrupt_time) < self.debounce_ms:
            return

        # Valid state change detected
        self.last_interrupt_time = current_time
        self._handle_pin_state(current_time, pin.value())

    def _handle_pin_state(self, current_time, current_state):
        if not self.is_running and current_state == self.active_value:
            self.is_running = True
            self.start_time = current_time
        elif self.is_running and current_state != self.active_value:
            self.is_running = False
            elapsed_time = time.ticks_diff(current_time, self.start_time)
            self.total_time += elapsed_time
            self.start_time = None

    def set_offset(self, offset_ms):
        """Set an offset to the total time"""
        self.offset_ms = offset_ms

    def clear(self, reset_offset=False):
        self.total_time = 0
        self.start_time = None
        self.is_running = False
        if reset_offset:
            self.offset_ms = 0

    def value(self):
        # to handle inconsistent pin states
        expected_running_state = (
            True if self.pin.value() == self.active_value else False
        )
        if self.is_running != expected_running_state:
            self._handle_pin_state(time.ticks_ms(), self.pin.value())

        val = self.total_time
        if self.is_running:
            val += time.ticks_diff(time.ticks_ms(), self.start_time)

        return val + self.offset_ms
