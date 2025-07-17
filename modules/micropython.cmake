# This top-level micropython.cmake is responsible for listing
# the individual modules we want to include.
# Paths are absolute, and ${CMAKE_CURRENT_LIST_DIR} can be
# used to prefix subdirectories.

# Add the C example.
include(${CMAKE_CURRENT_LIST_DIR}/enc28j60/micropython.cmake)
include(${CMAKE_CURRENT_LIST_DIR}/fft/micropython.cmake)
include(${CMAKE_CURRENT_LIST_DIR}/pcnt/micropython.cmake)
include(${CMAKE_CURRENT_LIST_DIR}/ulab/code/micropython.cmake)