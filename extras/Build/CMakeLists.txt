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

juce_add_module(juce_build_tools ALIAS_NAMESPACE juce)

add_library(juce_build_tools_core INTERFACE)
target_link_libraries(juce_build_tools_core INTERFACE juce::juce_build_tools)
add_library(juce::juce_build_tools_core ALIAS juce_build_tools_core)

add_library(juce_build_tools_icons INTERFACE)
target_link_libraries(juce_build_tools_icons INTERFACE juce::juce_build_tools)
add_library(juce::juce_build_tools_icons ALIAS juce_build_tools_icons)

add_subdirectory(juceaide)

