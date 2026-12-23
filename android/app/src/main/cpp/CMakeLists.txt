cmake_minimum_required(VERSION 3.22.1)
project(gridlock LANGUAGES CXX C)

# The whole game (engine + Android platform layer) lives in the single
# gridlock.cpp at the repository root. It is built as a shared library and
# loaded by ANativeActivity.
add_library(native_app_glue STATIC
    ${ANDROID_NDK}/sources/android/native_app_glue/android_native_app_glue.c)

add_library(gridlock SHARED
    ${CMAKE_CURRENT_SOURCE_DIR}/../../../../../gridlock.cpp)

target_compile_definitions(gridlock PRIVATE __ANDROID__)
target_compile_options(gridlock PRIVATE
    -O3 -ffast-math -fvisibility=hidden -DNDEBUG)
target_include_directories(gridlock PRIVATE
    ${ANDROID_NDK}/sources/android/native_app_glue
    ${CMAKE_CURRENT_SOURCE_DIR}/../../../../..)
target_link_libraries(gridlock
    native_app_glue
    android
    log
    EGL
    GLESv3
    aaudio)

set_target_properties(gridlock PROPERTIES
    CXX_STANDARD 17
    CXX_STANDARD_REQUIRED ON)
