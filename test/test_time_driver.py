from src.core.drivers.time_driver import TimeDriver
from time import sleep


class MockDriver:
    def __init__(self):
        self.value = 0

    def read(self):
        return self.value

    def set_value(self, value):
        self.value = value


if __name__ == "__main__":
    driver = MockDriver()
    td = TimeDriver(driver, 10.0, "test_data", 5)
    driver.set_value(42)
    for _ in range(30):
        td.read()
        sleep(1)
    print(f"Elapsed time (should be > 30s): {td.get_elapsed_time_ms()}")
    driver.set_value(5)
    for _ in range(10):
        td.read()
        sleep(1)
    print(f"Elapsed time (should be > 30s): {td.get_elapsed_time_ms()}")
    driver.set_value(15)

    for _ in range(30):
        td.read()
        sleep(1)
    driver.set_value(0)
    print(f"Final elapsed time: {td.get_elapsed_time_ms()}")
    td.read()
    print(f"Final elapsed time: {td.get_elapsed_time_ms()}")
