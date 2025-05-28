# hidden constants
import math


_RTD_0 = 100
_RTD_A = 3.9083e-3
_RTD_B = -5.775e-7


def temperature(resistance):
    raw = resistance
    Z1 = -_RTD_A
    Z2 = _RTD_A * _RTD_A - (4 * _RTD_B)
    Z3 = (4 * _RTD_B) / _RTD_0
    Z4 = 2 * _RTD_B

    temp = Z2 + (Z3 * raw)
    temp = (math.sqrt(temp) + Z1) / Z4

    if temp >= 0:
        return temp

    raw /= _RTD_0
    raw *= 100  # normalize to 100 ohms )

    rpoly = raw
    temp = -242.02
    temp += 2.2228 * rpoly
    rpoly *= raw  # square
    temp += 2.5859e-3 * rpoly
    rpoly *= raw  # ^3
    temp -= 4.8260e-6 * rpoly
    rpoly *= raw  # ^4
    temp -= 2.8183e-8 * rpoly
    rpoly *= raw  # ^5
    temp += 1.5243e-10 * rpoly

    return temp


print(temperature(217))
print(temperature(149.4))
print(temperature(50.1))
print(temperature(99))
print(temperature(19.9))
