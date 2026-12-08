cmake_minimum_required(VERSION 3.16)
set(EXTRA_COMPONENT_DIRS components)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# gesty styl jednolinijkowcow: ostrzezenie misleading-indentation nie jest bledem
idf_build_set_property(COMPILE_OPTIONS "-Wno-misleading-indentation" APPEND)
file(READ ${CMAKE_CURRENT_LIST_DIR}/../versions/firmware PROJECT_VER)
string(STRIP "${PROJECT_VER}" PROJECT_VER)
project(tekla_pellet)
