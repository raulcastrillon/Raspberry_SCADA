RV3028_ADDR = 0x52
REG_SECONDS = 0x00
REG_MINUTES = 0x01
REG_HOURS = 0x02
REG_WEEKDAY = 0x03
REG_DATE = 0x04
REG_MONTH = 0x05
REG_YEAR = 0x06


def bcd2bin(val):
    return (val & 0x0F) + ((val >> 4) * 10)


def bin2bcd(val):
    return ((val // 10) << 4) | (val % 10)


class RV3028:
    def __init__(self, i2c, addr=RV3028_ADDR):
        self.i2c = i2c
        self.addr = addr

    def _read_reg(self, reg, n=1):
        return self.i2c.readfrom_mem(self.addr, reg, n)

    def _write_reg(self, reg, data):
        if isinstance(data, int):
            data = bytes([data])
        self.i2c.writeto_mem(self.addr, reg, data)

    def datetime(self, dt=None):
        if dt is None:
            data = self._read_reg(REG_SECONDS, 7)
            return (
                2000 + bcd2bin(data[6]),  # year
                bcd2bin(data[5] & 0x1F),  # month
                bcd2bin(data[4]),  # day
                bcd2bin(data[3]),  # weekday
                bcd2bin(data[2]),  # hour
                bcd2bin(data[1]),  # minute
                bcd2bin(data[0]),  # second
                0,  # subseconds
            )
        else:
            year, month, day, weekday, hour, minute, second = dt[:7]
            data = bytes(
                [
                    bin2bcd(second),
                    bin2bcd(minute),
                    bin2bcd(hour),
                    bin2bcd(weekday),
                    bin2bcd(day),
                    bin2bcd(month),
                    bin2bcd(year % 100),
                ]
            )
            self._write_reg(REG_SECONDS, data)
