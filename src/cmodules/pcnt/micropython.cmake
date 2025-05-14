
add_library(usermod_pcnt INTERFACE)

target_sources(usermod_pcnt INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}/modpcnt.c
)

target_include_directories(usermod_pcnt INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
)

target_link_libraries(usermod INTERFACE usermod_pcnt)