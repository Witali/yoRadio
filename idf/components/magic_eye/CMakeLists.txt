set(magic_eye_sources "")
if(CONFIG_YORADIO_MAGIC_EYE)
  list(APPEND magic_eye_sources "magic_eye_service.c" "magic_eye_core.c")
endif()
idf_component_register(
  SRCS ${magic_eye_sources}
  INCLUDE_DIRS "." "../../../yoRadio/src/displays/tools"
  REQUIRES nvs_flash)
if(CONFIG_YORADIO_MAGIC_EYE)
  target_compile_options(${COMPONENT_LIB} PRIVATE -O2)
endif()
