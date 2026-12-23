![alt text](https://assets.juce.com/juce/JUCE_banner_github.png "JUCE")

JUCE is an open-source cross-platform C++ application framework for creating high quality
desktop and mobile applications, including VST, VST3, AU, AUv3, AAX and LV2 audio plug-ins
and plug-in hosts. JUCE can be easily integrated with existing projects via CMake, or can
be used as a project generation tool via the [Projucer](#the-projucer), which supports
exporting projects for Xcode (macOS and iOS), Visual Studio, Android Studio, Code::Blocks
and Linux Makefiles as well as containing a source code editor.

## Getting Started

The JUCE repository contains a [master](https://github.com/juce-framework/JUCE/tree/master)
and [develop](https://github.com/juce-framework/JUCE/tree/develop) branch. The develop branch
contains the latest bugfixes and features and is periodically merged into the master
branch in stable [tagged releases](https://github.com/juce-framework/JUCE/releases)
(the latest release containing pre-built binaries can be also downloaded from the
[JUCE website](https://juce.com/get-juce)).

JUCE projects can be managed with either the Projucer (JUCE's own project-configuration
tool) or with CMake.

### The Projucer

The repository doesn't contain a pre-built Projucer so you will need to build it
for your platform - Xcode, Visual Studio and Linux Makefile projects are located in
[extras/Projucer/Builds](/extras/Projucer/Builds)
(the minimum system requirements are listed in the __System Requirements__ section below).
The Projucer can then be used to create new JUCE projects, view tutorials and run examples.
It is also possible to include the JUCE modules source code in an existing project directly,
or build them into a static or dynamic library which can be linked into a project.

For further help getting started, please refer to the JUCE
[documentation](https://juce.com/learn/documentation) and
[tutorials](https://juce.com/learn/tutorials).

### CMake

Version 3.22 or higher is required. To use CMake, you will need to install it,
either from your system package manager or from the [official download
page](https://cmake.org/download/). For comprehensive documentation on JUCE's
CMake API, see the [JUCE CMake documentation](/docs/CMake%20API.md). For
examples which may be useful as starting points for new CMake projects, see the
[CMake examples directory](/examples/CMake).

#### Building Examples

To use CMake to build the examples and extras bundled with JUCE, simply clone
JUCE and then run the following commands, replacing "DemoRunner" with the name
of the target you wish to build.

    cd /path/to/JUCE
    cmake . -B cmake-build -DJUCE_BUILD_EXAMPLES=ON -DJUCE_BUILD_EXTRAS=ON
    cmake --build cmake-build --target DemoRunner

#### Local Integration Notes

This repository is a JUCE fork used primarily by DeclarativeStyle/DSTYLE, with particular focus on WASM builds and shared build infrastructure consumed by sibling repos.

This shared tree also carries DeclarativeStyle/AVML build-graph support:
- macOS consumers should set `CMAKE_OSX_DEPLOYMENT_TARGET` explicitly (DSTYLE uses 13.0) so builds made on Sequoia/Tahoe remain loadable on the intended older macOS versions.
- `juce_add_module_bundle(...)` materializes concrete JUCE bundle targets so module sources compile once per real build context.
- Apple `.mm` exclusion policy for JUCE bundle sources lives in the shared helper layer.
- `juce::juceaide` remains the compatibility/default helper tool target.
- `juce::juceaide_icons` and `JUCEAIDE_ICONS_PATH` are exported for icon-generation workflows that need a dedicated tool surface.
- Source-mode consumers can set both `JUCEAIDE_PATH` and `JUCEAIDE_ICONS_PATH` before `add_subdirectory(JUCE...)` to reuse prebuilt helper binaries and skip the recursive configure/build bootstrap.

#### Fork-Specific Plugin Consumer Notes

- [`examples/CMake/SiblingPluginConsumer/CMakeLists.txt`](/examples/CMake/SiblingPluginConsumer/CMakeLists.txt) shows the intended sibling-repo source-mode flow: set optional `JUCEAIDE_PATH` / `JUCEAIDE_ICONS_PATH`, call `add_subdirectory(JUCE_SHARED ...)`, then call `juce_add_plugin(...)`.
- `juce_add_plugin(...)` keeps `COPY_PLUGIN_AFTER_BUILD` opt-in. `JUCE_COPY_PLUGIN_AFTER_BUILD` defaults to `OFF`, and per-format copy directories still fall back to the upstream platform defaults in `extras/Build/CMake/JUCEUtils.cmake`.
- Default copy directories are:
  - macOS: `~/Library/Audio/Plug-Ins/VST`, `~/Library/Audio/Plug-Ins/VST3`, `~/Library/Audio/Plug-Ins/Components`, `~/Library/Audio/Plug-Ins/LV2`, `~/Library/Audio/Plug-Ins/Unity`
  - Windows: `%ProgramW6432%/Steinberg/Vstplugins` or `%ProgramFiles(x86)%/Steinberg/Vstplugins`, `%CommonProgramFiles%/VST3`, `%CommonProgramFiles%/Avid/Audio/Plug-Ins`, `%APPDATA%/LV2`, `%APPDATA%/Unity`
  - Linux/BSD: `~/.vst`, `~/.vst3`, `~/.lv2`, `~/.unity`
- `VST3_AUTO_MANIFEST` still defaults to `TRUE`. Override it only when a consumer's packaging or signing flow needs manual manifest generation.
- This fork does not change JUCE's bypass contract for plugin consumers. If a plugin exposes `getBypassParameter()`, handle bypass in the consumer's `processBlock()` with any required smoothing and latency preservation.

#### Fork-Specific Runtime Notes

Recent fork-only maintenance changes intended to reduce allocator churn and clip-management overhead in common DSTYLE/UI paths:
- `modules/juce_dsp/frequency/juce_FFT.cpp`: fallback real-only FFT now reuses per-thread heap scratch for large FFT sizes instead of allocating a fresh `HeapBlock` on each call.
- `modules/juce_graphics/native/juce_RenderingHelpers.h`: software-renderer transparency layers now skip offscreen buffering for opacity `>= 1.0`, skip allocation for empty clips, and route exact-size ARGB layer reuse through a small per-thread pool.
- `modules/juce_graphics/native/juce_RenderingHelpers.h`: software-renderer glyph drawing now caches the derived axis-aligned transformed `Font` per saved-state instead of rebuilding it per glyph.
- `modules/juce_gui_basics/components/juce_Component.cpp`: `StandardCachedComponentImage` now consolidates fragmented cached-valid regions and falls back to a full cache repaint once rectangle fragmentation crosses a threshold.
- `modules/juce_audio_utils/gui/juce_AudioThumbnail.cpp`: waveform drawing now reuses the cached window's `RectangleList<float>`, and thumbnail block ingestion/background scanning route temporary storage through dedicated scratch buffers.
- `modules/juce_audio_basics/sources/juce_ResamplingAudioSource.cpp`: resampling now pre-grows its internal buffer during `prepareToPlay()` and when `setResamplingRatio()` increases demand, reducing reallocations in `getNextAudioBlock()`.
- `modules/juce_dsp/frequency/juce_Convolution.cpp`: the convolution background loader now uses thread wait/notify instead of 10 ms polling, and IR resampling avoids cloning the entire impulse buffer before streaming it through `MemoryAudioSource`.
- `modules/juce_graphics/contexts/juce_GraphicsContext.cpp`: glyph-arrangement caching now uses a per-thread cache and a larger capacity, avoiding the previous global cache lock and reducing layout churn in text-dense views.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`: tiled CoreGraphics image fills now keep the fast tiled-image path for positive axis-aligned scale transforms by folding scale into the tile rect instead of forcing the manual per-tile draw loop.
- `modules/juce_graphics/images/juce_Image.cpp`: `Image::rescaled()` uses the bundled `stb_image_resize2` v2.51 (`images/stb/`, MIT or public domain) with its Muratori filter for medium (the default) and high quality. Output is sharper and shrinking no longer aliases, but hard edges can overshoot by about 10 levels of 255. Low quality and live `Graphics` drawing are unchanged. SIMD is chosen at compile time: in the default SSE2 build it is about twice as fast as before when enlarging, level at 50%, and slower at 25%; compiling `juce_graphics` with AVX2 roughly halves its time. Set `JUCE_USE_STB_IMAGE_RESIZE=0` for the upstream behaviour.

#### Fork-Specific macOS Compatibility

- macOS 15 and macOS 26 are recognised by `SystemStats`, and SDK compatibility backports cover the macOS 26 mouse-cancel event plus strict-warning fixes for text input, Objective-C runtime casts, legacy display links, and CoreText font registration without raising the deployment floor.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`: cached `CGImage` creation snapshots pixels into immutable `CFData`. The copy occurs when the cached image is regenerated and prevents Sequoia/Tahoe CoreGraphics from reading storage while JUCE rewrites it.
- `modules/juce_gui_basics/native/juce_Windowing_mac.mm`: native-window snapshots now return an empty image if `CGWindowListCreateImage()` fails, including when Screen Recording permission is unavailable.

#### Fork Troubleshooting

If one of the fork-only hot-path changes regresses, check the narrow fork delta first before widening the search:
- `modules/juce_dsp/frequency/juce_Convolution.cpp`: if background IR loads stall or shutdown hangs, inspect `BackgroundMessageQueue::push()` / `run()` wakeups and confirm `Thread::notify()` still reaches the waiting thread. If resampled IR data looks wrong, temporarily restore the defensive `AudioBuffer<float>` copy before constructing `MemoryAudioSource` to rule out buffer-lifetime assumptions.
- `modules/juce_dsp/frequency/juce_FFT.cpp`: if large-window FFT workloads start allocating again, inspect the thread-local fallback scratch path rather than the small-FFT `alloca` path.
- `modules/juce_gui_basics/components/juce_Component.cpp`: if cached components suddenly repaint too much, inspect the `validArea` fragmentation threshold and whether the fallback full invalidation is firing more often than expected.
- `modules/juce_graphics/contexts/juce_GraphicsContext.cpp` and `modules/juce_graphics/native/juce_RenderingHelpers.h`: if text rendering changes or software-renderer output diverges, compare against a build that disables the per-thread glyph caches. If transparency-layer allocations do not drop, inspect the layer-bounds match used by the software-renderer image pool.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`: if tiled image fills regress only on macOS under positive scale transforms, bypass the scale-folding fast path and confirm the manual tiling fallback still behaves correctly for that asset/transform pair.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`: if frequently changing native images lose throughput, profile the immutable `CFData` snapshot copy before considering alternatives; sharing mutable pixels with a cached `CGImage` is unsafe on Sequoia/Tahoe.
- `modules/juce_audio_basics/sources/juce_ResamplingAudioSource.cpp`: if audio-thread reallocations return, log host block sizes and ratio changes to confirm `prepareToPlay()` and `setResamplingRatio()` still pre-grow the ring buffer before `getNextAudioBlock()`.
- `modules/juce_audio_utils/gui/juce_AudioThumbnail.cpp`: if thumbnail scans still show allocator churn, inspect `ensureScratchSpace()` and `AddBlockScratch::ensureSize()` first; the current `HeapBlock::malloc()` calls still free and reallocate storage on each resize request.
- `modules/juce_graphics/images/juce_Image.cpp`: If rescaled images look too sharp, show halos or differ from upstream, build with `JUCE_USE_STB_IMAGE_RESIZE=0` to compare. If translucent edges show bright fringes, check the clamp in `resizeWithStb()` that keeps premultiplied colours at or below alpha. The "Image rescaling" unit tests cover both.

#### MIDI Ingestion Guidance

`MidiMessage` still heap-allocates message storage when payloads exceed its inline bytes, so high-frequency long sysex traffic should be handled by preallocating higher-level buffers (`MidiBuffer::ensureSize`, `MidiMessageCollector::ensureStorageAllocated`) or by preferring partial-sysex callback paths where the backend supports them.

When these behaviours change, update both this README section and `AGENTS.md` so fork-specific documentation stays in sync.

## Minimum System Requirements

#### Building JUCE Projects

- __C++ Standard__: 17+
- __macOS/iOS__: Xcode 10.1 (macOS 10.13.6)
- __Windows__: Windows 8.1 and Visual Studio 2017
- __Linux__: g++ 7.0 or Clang 6.0 (for a full list of dependencies, see
[here](/docs/Linux%20Dependencies.md)).
- __Android__: Android Studio on Windows, macOS or Linux

#### Deployment Targets

- __macOS__: macOS 10.9
- __Windows__: Windows Vista
- __Linux__: Mainstream Linux distributions
- __iOS__: iOS 9.0
- __Android__: Jelly Bean (API 16)

## Contributing

Please see our [contribution guidelines](.github/contributing.md).

## Licensing

The core JUCE modules (juce_audio_basics, juce_audio_devices, juce_core and juce_events)
are permissively licensed under the terms of the
[ISC license](http://www.isc.org/downloads/software-support-policy/isc-license/).
Other modules are covered by a
[GPL](https://www.gnu.org/licenses/gpl-3.0.en.html)/Commercial license.

There are multiple commercial licensing tiers for JUCE, with different terms for each:
- JUCE Personal (developers or startup businesses with revenue under 50K USD) - free
- JUCE Indie (small businesses with revenue under 500K USD) - $40/month or $800 perpetual
- JUCE Pro (no revenue limit) - $130/month or $2600 perpetual
- JUCE Educational (no revenue limit) - free for bona fide educational institutes

For full terms see [LICENSE.md](LICENSE.md).

The JUCE framework contains the following dependencies:
- [Oboe](modules/juce_audio_devices/native/oboe/) ([Apache 2.0](modules/juce_audio_devices/native/oboe/LICENSE))
- [FLAC](modules/juce_audio_formats/codecs/flac/) ([BSD](modules/juce_audio_formats/codecs/flac/Flac%20Licence.txt))
- [Ogg Vorbis](modules/juce_audio_formats/codecs/oggvorbis/) ([BSD](modules/juce_audio_formats/codecs/oggvorbis/Ogg%20Vorbis%20Licence.txt))
- [AudioUnitSDK](modules/juce_audio_plugin_client/AU/AudioUnitSDK/) ([Apache 2.0](modules/juce_audio_plugin_client/AU/AudioUnitSDK/LICENSE.txt))
- [AUResources.r](modules/juce_audio_plugin_client/AUResources.r) ([Apple](modules/juce_audio_plugin_client/AUResources.r))
- [LV2](modules/juce_audio_processors/format_types/LV2_SDK/) ([ISC](modules/juce_audio_processors/format_types/LV2_SDK/lv2/COPYING))
- [pslextensions](modules/juce_audio_processors/format_types/pslextensions/ipslcontextinfo.h) ([Public domain](modules/juce_audio_processors/format_types/pslextensions/ipslcontextinfo.h))
- [VST3](modules/juce_audio_processors/format_types/VST3_SDK/) ([Proprietary Steinberg VST3/GPLv3](modules/juce_audio_processors/format_types/VST3_SDK/LICENSE.txt))
- [zlib](modules/juce_core/zip/zlib/) ([zlib](modules/juce_core/zip/zlib/README))
- [Box2D](modules/juce_box2d/box2d/) ([zlib](modules/juce_box2d/box2d/Box2D.h))
- [jpeglib](modules/juce_graphics/image_formats/jpglib/) ([Independent JPEG Group License](modules/juce_graphics/image_formats/jpglib/README))
- [pnglib](modules/juce_graphics/image_formats/pnglib/) ([zlib](modules/juce_graphics/image_formats/pnglib/LICENSE))
- [GLEW](modules/juce_opengl/opengl/juce_gl.h) ([BSD](modules/juce_opengl/opengl/juce_gl.h)), including [Mesa](modules/juce_opengl/opengl/juce_gl.h) ([MIT](modules/juce_opengl/opengl/juce_gl.h)) and [Khronos](modules/juce_opengl/opengl/juce_gl.h) ([MIT](modules/juce_opengl/opengl/juce_gl.h))

The JUCE examples are licensed under the terms of the
[ISC license](http://www.isc.org/downloads/software-support-policy/isc-license/).

Dependencies in the examples:
- [reaper-sdk](examples/Plugins/extern/) ([zlib](examples/Plugins/extern/LICENSE.md))

Dependencies in the bundled applications:
- [Projucer icons](extras/Projucer/Source/Utility/UI/jucer_Icons.cpp) ([MIT](extras/Projucer/Source/Utility/UI/jucer_Icons.cpp))

Dependencies in the build system:
- [Android Gradle](examples/DemoRunner/Builds/Android/gradle/wrapper/LICENSE-for-gradlewrapper.txt) ([Apache 2.0](examples/DemoRunner/Builds/Android/gradle/wrapper/LICENSE-for-gradlewrapper.txt))
