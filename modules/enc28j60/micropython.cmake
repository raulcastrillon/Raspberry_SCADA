add_library(usermod_enc28j60 INTERFACE)

target_sources(usermod_enc28j60 INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}/modenc28j60.c
)

target_include_directories(usermod_enc28j60 INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
)

target_link_libraries(usermod INTERFACE usermod_enc28j60)