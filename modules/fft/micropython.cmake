# Create an INTERFACE library for our C module.
add_library(usermod_fft INTERFACE)

# Add our source files to the lib
# Use file(GLOB...) to find all C source files in the directory
file(GLOB FFT_SOURCES ${CMAKE_CURRENT_LIST_DIR}/*.c)

# Add all source files to the lib
target_sources(usermod_fft INTERFACE
    ${FFT_SOURCES}
)

# Add the current directory as an include directory.
target_include_directories(usermod_fft INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
)

# Link our INTERFACE library to the usermod target.
target_link_libraries(usermod INTERFACE usermod_fft)
