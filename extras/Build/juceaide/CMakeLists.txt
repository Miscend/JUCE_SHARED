# ==============================================================================
#
#  This file is part of the JUCE library.
#  Copyright (c) 2022 - Raw Material Software Limited
#
#  JUCE is an open source library subject to commercial or open-source
#  licensing.
#
#  By using JUCE, you agree to the terms of both the JUCE 7 End-User License
#  Agreement and JUCE Privacy Policy.
#
#  End User License Agreement: www.juce.com/juce-7-licence
#  Privacy Policy: www.juce.com/juce-privacy-policy
#
#  Or: You may also use this code under the terms of the GPL v3 (see
#  www.gnu.org/licenses).
#
#  JUCE IS PROVIDED "AS IS" WITHOUT ANY WARRANTY, AND ALL WARRANTIES, WHETHER
#  EXPRESSED OR IMPLIED, INCLUDING MERCHANTABILITY AND FITNESS FOR PURPOSE, ARE
#  DISCLAIMED.
#
# ==============================================================================

# The juceaide program generates intermediate build files including BinaryData sources, icons, and
# plists. To ensure that we always build it for the host system, and not for, say, a device or
# simulator if we're targeting iOS or Android, we reinvoke cmake here and build juceaide during the
# configuration stage of the outer project.

function(_juce_configure_juceaide_target target_name build_tools_target)
    juce_add_console_app(${target_name} _NO_RESOURCERC)

    target_sources(${target_name} PRIVATE Main.cpp)

    target_compile_definitions(${target_name} PRIVATE
        JUCE_DISABLE_JUCE_VERSION_PRINTING=1
        JUCE_USE_CURL=0
        # This is a temporary workaround to allow builds to complete on Xcode 15.
        # Add -Wl,-ld_classic to the OTHER_LDFLAGS build setting if you need to
        # deploy to older versions of macOS.
        JUCE_SILENCE_XCODE_15_LINKER_WARNING=1)

    target_link_libraries(${target_name} PRIVATE
        ${build_tools_target}
        juce::juce_recommended_config_flags
        juce::juce_recommended_lto_flags
        juce::juce_recommended_warning_flags)

    set_target_properties(${target_name} PROPERTIES
        MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
endfunction()

function(_juce_import_prebuilt_helper_tool imported_target alias_target executable_path)
    add_executable(${imported_target} IMPORTED GLOBAL)
    set_target_properties(${imported_target} PROPERTIES IMPORTED_LOCATION "${executable_path}")
    add_executable(${alias_target} ALIAS ${imported_target})
endfunction()

function(_juce_activate_prebuilt_helper_tools)
    if(NOT JUCEAIDE_PATH OR NOT JUCEAIDE_ICONS_PATH)
        message(FATAL_ERROR
            "JUCEAIDE_PATH and JUCEAIDE_ICONS_PATH must both be set when reusing prebuilt JUCE helper tools.")
    endif()

    if(NOT EXISTS "${JUCEAIDE_PATH}")
        message(FATAL_ERROR "JUCEAIDE_PATH does not exist: ${JUCEAIDE_PATH}")
    endif()

    if(NOT EXISTS "${JUCEAIDE_ICONS_PATH}")
        message(FATAL_ERROR "JUCEAIDE_ICONS_PATH does not exist: ${JUCEAIDE_ICONS_PATH}")
    endif()

    message(STATUS "Using prebuilt juceaide tools")

    _juce_import_prebuilt_helper_tool(juceaide juce::juceaide "${JUCEAIDE_PATH}")
    _juce_import_prebuilt_helper_tool(juceaide_icons juce::juceaide_icons "${JUCEAIDE_ICONS_PATH}")

    set(JUCE_TOOL_INSTALL_DIR "bin/JUCE-${JUCE_VERSION}" CACHE STRING
        "The location, relative to the install prefix, where JUCE helper tools will be installed")

    install(PROGRAMS "${JUCEAIDE_PATH}" "${JUCEAIDE_ICONS_PATH}" DESTINATION "${JUCE_TOOL_INSTALL_DIR}")

    get_filename_component(binary_name "${JUCEAIDE_PATH}" NAME)
    set(JUCE_JUCEAIDE_NAME "${binary_name}" CACHE INTERNAL "The name of the juceaide program")
    get_filename_component(icons_binary_name "${JUCEAIDE_ICONS_PATH}" NAME)
    set(JUCE_JUCEAIDE_ICONS_NAME "${icons_binary_name}" CACHE INTERNAL "The name of the juceaide_icons program")
endfunction()

set(_juce_have_prebuilt_helper_tools FALSE)
if(DEFINED JUCEAIDE_PATH OR DEFINED JUCEAIDE_ICONS_PATH)
    set(_juce_have_prebuilt_helper_tools TRUE)
endif()

if(JUCE_BUILD_HELPER_TOOLS)
    # Build the tools for the current system
    _juce_configure_juceaide_target(juceaide juce::juce_build_tools_core)
    _juce_configure_juceaide_target(juceaide_icons juce::juce_build_tools_icons)

    export(TARGETS juceaide juceaide_icons
           NAMESPACE juce_tools::
           FILE "${JUCE_BINARY_DIR}/JUCEToolsExport.cmake")
elseif(_juce_have_prebuilt_helper_tools)
    _juce_activate_prebuilt_helper_tools()
else()
    message(STATUS "Configuring juceaide")

    if(CMAKE_CROSSCOMPILING)
        unset(ENV{ADDR2LINE})
        unset(ENV{AR})
        unset(ENV{ASM})
        unset(ENV{AS})
        unset(ENV{CC})
        unset(ENV{CPP})
        unset(ENV{CXXFILT})
        unset(ENV{CXX})
        unset(ENV{DLLTOOL})
        unset(ENV{DLLWRAP})
        unset(ENV{ELFEDIT})
        unset(ENV{GCC})
        unset(ENV{GCOV_DUMP})
        unset(ENV{GCOV_TOOL})
        unset(ENV{GCOV})
        unset(ENV{GPROF})
        unset(ENV{GXX})
        unset(ENV{LDFLAGS})
        unset(ENV{LD_BFD})
        unset(ENV{LD})
        unset(ENV{LTO_DUMP})
        unset(ENV{NM})
        unset(ENV{OBJCOPY})
        unset(ENV{OBJDUMP})
        unset(ENV{PKG_CONFIG_LIBDIR})
        unset(ENV{PKG_CONFIG})
        unset(ENV{RANLIB})
        unset(ENV{RC})
        unset(ENV{READELF})
        unset(ENV{SIZE})
        unset(ENV{STRINGS})
        unset(ENV{STRIP})
        unset(ENV{WIDL})
        unset(ENV{WINDMC})
        unset(ENV{WINDRES})

        if(DEFINED ENV{PATH_ORIG})
            set(ENV{PATH} "$ENV{PATH_ORIG}")
        endif()
    endif()

    # Generator platform is only supported on specific generators
    if(CMAKE_GENERATOR MATCHES "^Visual Studio.*$")
        set(ENV{CMAKE_GENERATOR_PLATFORM} "${CMAKE_HOST_SYSTEM_PROCESSOR}")
    endif()

    # Looks like we're bootstrapping, reinvoke CMake
    execute_process(COMMAND "${CMAKE_COMMAND}"
            "."
            "-B${JUCE_BINARY_DIR}/tools"
            "-G${CMAKE_GENERATOR}"
            "-DCMAKE_MAKE_PROGRAM=${CMAKE_MAKE_PROGRAM}"
            "-DCMAKE_BUILD_TYPE=Debug"
            "-DJUCE_BUILD_HELPER_TOOLS=ON"
            "-DCMAKE_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}"
            ${extra_compiler_flag_arguments}
        WORKING_DIRECTORY "${JUCE_SOURCE_DIR}"
        OUTPUT_VARIABLE command_output
        ERROR_VARIABLE command_output
        RESULT_VARIABLE result_variable)

    if(result_variable)
        message(FATAL_ERROR "Failed to configure juceaide\n${command_output}")
    endif()

    message(STATUS "Building juceaide tools")

    execute_process(COMMAND "${CMAKE_COMMAND}"
            --build "${JUCE_BINARY_DIR}/tools"
            --config Debug
        OUTPUT_VARIABLE command_output
        ERROR_VARIABLE command_output
        RESULT_VARIABLE result_variable)

    if(result_variable)
        message(FATAL_ERROR "Failed to build juceaide\n${command_output}")
    endif()

    message(STATUS "Exporting juceaide tools")

    # This will be generated by the recursive invocation of CMake (above)
    include("${JUCE_BINARY_DIR}/tools/JUCEToolsExport.cmake")

    add_executable(juceaide IMPORTED GLOBAL)
    get_target_property(imported_location juce_tools::juceaide IMPORTED_LOCATION_DEBUG)
    set_target_properties(juceaide PROPERTIES IMPORTED_LOCATION "${imported_location}")
    add_executable(juce::juceaide ALIAS juceaide)

    add_executable(juceaide_icons IMPORTED GLOBAL)
    get_target_property(imported_icons_location juce_tools::juceaide_icons IMPORTED_LOCATION_DEBUG)
    set_target_properties(juceaide_icons PROPERTIES IMPORTED_LOCATION "${imported_icons_location}")
    add_executable(juce::juceaide_icons ALIAS juceaide_icons)

    set(JUCE_TOOL_INSTALL_DIR "bin/JUCE-${JUCE_VERSION}" CACHE STRING
        "The location, relative to the install prefix, where JUCE helper tools will be installed")

    install(PROGRAMS "${imported_location}" "${imported_icons_location}" DESTINATION "${JUCE_TOOL_INSTALL_DIR}")

    get_filename_component(binary_name "${imported_location}" NAME)
    set(JUCE_JUCEAIDE_NAME "${binary_name}" CACHE INTERNAL "The name of the juceaide program")
    get_filename_component(icons_binary_name "${imported_icons_location}" NAME)
    set(JUCE_JUCEAIDE_ICONS_NAME "${icons_binary_name}" CACHE INTERNAL "The name of the juceaide_icons program")
endif()
