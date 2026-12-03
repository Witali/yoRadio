# Diagnostic-only full application: keep production task/core/watchdog settings.
include("${CMAKE_CURRENT_LIST_DIR}/../cyd_full_app_openeth_qemu/attach.cmake")

function(cyd_attach_httpd_lifecycle)
  idf_component_get_property(app main COMPONENT_LIB)
  target_sources(${app} PRIVATE "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/lifecycle.c")
  target_link_options(${app} INTERFACE "-Wl,--wrap=web_service_start"
    "-Wl,--wrap=httpd_start" "-Wl,--wrap=httpd_stop"
    "-Wl,--wrap=httpd_req_async_handler_begin" "-Wl,--wrap=httpd_req_async_handler_complete"
    "-Wl,--wrap=web_static_quiesce")
endfunction()
cmake_language(DEFER CALL cyd_attach_httpd_lifecycle)
