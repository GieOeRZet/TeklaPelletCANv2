idf_component_register(SRCS "main.cpp" "bus.cpp" "auth.cpp" "web.cpp" "ota.cpp" "net.cpp" "device.cpp" "ble.cpp"
  INCLUDE_DIRS "." REQUIRES tekla_core mcp2515 nvs_flash esp_wifi esp_netif esp_event esp_http_server esp_timer app_update json mbedtls esp_partition esp_http_client esp-tls bt)
# Wersja firmware z pliku VERSION w korzeniu repo (jedno zrodlo: ESP, Android, HA, wydania)
file(READ ${CMAKE_CURRENT_LIST_DIR}/../../VERSION TPC_FW_VER)
string(STRIP "${TPC_FW_VER}" TPC_FW_VER)
target_compile_definitions(${COMPONENT_LIB} PRIVATE TPC_FW_VERSION="${TPC_FW_VER}")
