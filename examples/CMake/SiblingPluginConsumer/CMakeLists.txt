# Example sibling-consumer Audio Plugin CMakeLists.txt

cmake_minimum_required(VERSION 3.22)

project(SIBLING_PLUGIN_CONSUMER VERSION 0.0.1)

# This example models the intended source-mode layout for sibling repos:
# parent/
#   JUCE_SHARED/
#   MyPlugin/
#
# Adjust JUCE_SHARED_DIR if you copy this example outside the JUCE_SHARED tree.
get_filename_component(JUCE_SHARED_DIR "${CMAKE_CURRENT_LIST_DIR}/../../.." ABSOLUTE)

# Optional: point these at prebuilt helper tools from another JUCE_SHARED build
# to skip the recursive helper bootstrap when consuming this fork in source mode.
# set(JUCEAIDE_PATH "/absolute/path/to/juceaide")
# set(JUCEAIDE_ICONS_PATH "/absolute/path/to/juceaide_icons")

add_subdirectory("${JUCE_SHARED_DIR}" "${CMAKE_CURRENT_BINARY_DIR}/JUCE_SHARED")

juce_add_plugin(SiblingConsumerPlugin
    COMPANY_NAME "DeclarativeStyle"
    BUNDLE_ID "com.declarativestyle.siblingconsumer"
    PLUGIN_MANUFACTURER_CODE Dstl
    PLUGIN_CODE Scpl
    FORMATS Standalone VST3
    PRODUCT_NAME "Sibling Consumer Plugin"

    # Plugin copying remains opt-in. Override JUCE_VST3_COPY_DIR / JUCE_AU_COPY_DIR
    # with directory or target properties when the consuming repo needs custom paths.
    COPY_PLUGIN_AFTER_BUILD FALSE

    # This matches the default in JUCEUtils.cmake and is shown explicitly here so
    # sibling consumers do not accidentally drift into a manual manifest flow.
    VST3_AUTO_MANIFEST TRUE)

target_sources(SiblingConsumerPlugin
    PRIVATE
        PluginProcessor.cpp
        PluginProcessor.h)

target_compile_definitions(SiblingConsumerPlugin
    PUBLIC
        JUCE_WEB_BROWSER=0
        JUCE_USE_CURL=0
        JUCE_VST3_CAN_REPLACE_VST2=0)

target_link_libraries(SiblingConsumerPlugin
    PRIVATE
        juce::juce_audio_utils
    PUBLIC
        juce::juce_recommended_config_flags
        juce::juce_recommended_lto_flags
        juce::juce_recommended_warning_flags)
