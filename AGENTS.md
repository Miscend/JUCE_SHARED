# JUCE_SHARED Agent Notes

This repository is a JUCE fork used mainly by DeclarativeStyle/DSTYLE, especially for shared build infrastructure and WASM-oriented consumers.

## Documentation Sync Rule

When a change alters fork-specific behaviour, build integration, renderer behaviour, caching, allocation strategy, or platform support:
- update this file
- update the fork-specific sections in `README.md`
- keep the two files aligned so future work does not drift from the actual fork state

Do not rewrite upstream JUCE documentation unless the fork really changes the documented behaviour. Prefer adding short fork-specific sections over editing unrelated upstream copy.

## Current Fork-Specific Deltas

### Build and integration
- macOS consumers should set `CMAKE_OSX_DEPLOYMENT_TARGET` explicitly (DSTYLE uses 13.0) so builds made on Sequoia/Tahoe do not inherit the host OS as their minimum runtime version.
- `juce_add_module_bundle(...)` materializes concrete JUCE bundle targets so module sources compile once per real build context.
- Apple `.mm` exclusion policy for JUCE bundle sources lives in the shared helper layer.
- `juce::juceaide_icons` and `JUCEAIDE_ICONS_PATH` are exported so source-mode consumers can reuse a dedicated icon helper tool.
- Consumers may set both `JUCEAIDE_PATH` and `JUCEAIDE_ICONS_PATH` before `add_subdirectory(JUCE...)` to skip the recursive helper bootstrap.
- `examples/CMake/SiblingPluginConsumer/CMakeLists.txt` is the canonical sibling-repo example for the source-mode `add_subdirectory(JUCE_SHARED ...)` plus `juce_add_plugin(...)` flow.
- Plugin consumers inherit the upstream per-platform `JUCE_*_COPY_DIR` defaults, `JUCE_COPY_PLUGIN_AFTER_BUILD` remains opt-in/off by default, and `VST3_AUTO_MANIFEST` remains enabled by default unless the consumer overrides it.
- This fork does not add custom bypass-wrapper behaviour for plugins; consumers exposing `getBypassParameter()` still need to handle bypass inside `processBlock()` with any required smoothing and latency preservation.

### Runtime/performance adjustments
- `modules/juce_dsp/frequency/juce_FFT.cpp`
  Fallback real-only FFT reuses per-thread heap scratch for large FFT sizes instead of allocating a fresh heap buffer per call.
- `modules/juce_graphics/native/juce_RenderingHelpers.h`
  Software-renderer transparency layers skip offscreen buffering when opacity is `>= 1.0`, skip allocation when the clip is empty, and route exact-size ARGB layer reuse through a small per-thread pool.
- `modules/juce_graphics/native/juce_RenderingHelpers.h`
  Software-renderer glyph drawing caches the derived axis-aligned transformed `Font` per saved-state instead of rebuilding it for each glyph.
- `modules/juce_gui_basics/components/juce_Component.cpp`
  `StandardCachedComponentImage` consolidates fragmented `validArea` regions and falls back to full cache invalidation after a rectangle-count threshold to bound clip setup cost.
- `modules/juce_audio_utils/gui/juce_AudioThumbnail.cpp`
  Audio thumbnail waveform drawing reuses the cached window's rectangle list, and thumbnail block ingestion/background scanning route temporary storage through dedicated scratch buffers.
- `modules/juce_audio_basics/sources/juce_ResamplingAudioSource.cpp`
  Resampling pre-grows its internal ring buffer during `prepareToPlay()` and when `setResamplingRatio()` increases the expected demand, reducing audio-thread reallocations in `getNextAudioBlock()`.
- `modules/juce_dsp/frequency/juce_Convolution.cpp`
  The convolution background loader now uses thread wait/notify instead of 10 ms polling, and IR resampling avoids cloning the full impulse buffer before handing it to `MemoryAudioSource`.
- `modules/juce_graphics/contexts/juce_GraphicsContext.cpp`
  Glyph-arrangement caching now uses a per-thread cache with a larger capacity, avoiding the previous global cache lock and reducing cache churn in text-heavy views.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`
  macOS tiled image fills keep the fast CoreGraphics tiled-image path for positive axis-aligned scale transforms by folding scale into the tile rect instead of falling back to the manual per-tile draw loop.
- `modules/juce_graphics/images/juce_Image.cpp`
  `Image::rescaled()` uses the bundled `stb_image_resize2` v2.51 (`images/stb/`, MIT or public domain) with its Muratori filter for medium (the default) and high quality. Output is sharper and shrinking no longer aliases, but hard edges can overshoot by about 10 levels of 255. Low quality and live `Graphics` drawing are unchanged. SIMD is chosen at compile time: in the default SSE2 build it is about twice as fast as before when enlarging, level at 50%, and slower at 25%; compiling `juce_graphics` with AVX2 roughly halves its time. Set `JUCE_USE_STB_IMAGE_RESIZE=0` for the upstream behaviour.

### macOS compatibility
- macOS 15/26 SDK compatibility backports retain the existing deployment floor: strict-warning fixes cover text input, Objective-C runtime casts, legacy display links, and CoreText font registration; `SystemStats` recognises macOS 15 and 26; and mouse-cancel events are handled when compiling with the macOS 26 SDK.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`
  Cached `CGImage` creation snapshots pixels into immutable `CFData`. This costs one copy whenever the cached image is regenerated, but prevents CoreGraphics on Sequoia/Tahoe from reading storage while JUCE rewrites it.
- `modules/juce_gui_basics/native/juce_Windowing_mac.mm`
  Native-window snapshots return an empty image when `CGWindowListCreateImage()` fails, including when Screen Recording permission is unavailable, instead of constructing an image representation from null.

### Troubleshooting
- `modules/juce_dsp/frequency/juce_Convolution.cpp`
  If background IR loads stall or teardown hangs, inspect `BackgroundMessageQueue::push()` / `run()` wakeups first and confirm `Thread::notify()` still reaches the waiting thread. If resampled IR data looks wrong, temporarily restore the defensive `AudioBuffer<float>` copy before `MemoryAudioSource` to test whether the non-owning read path is involved.
- `modules/juce_dsp/frequency/juce_FFT.cpp`
  If large-window FFT workloads start allocating again, inspect the thread-local fallback scratch path rather than the small-FFT `alloca` path.
- `modules/juce_gui_basics/components/juce_Component.cpp`
  If cached components repaint too much after many small invalidations, inspect the `validArea` fragmentation threshold and whether the full-invalidating fallback is triggering too often.
- `modules/juce_graphics/contexts/juce_GraphicsContext.cpp`
  If text rendering work shifts between threads or cache hit rates fall, compare against a build that disables the per-thread glyph-arrangement cache and restores the previous shared-cache behaviour.
- `modules/juce_graphics/native/juce_RenderingHelpers.h`
  If software-renderer transparency layers still allocate heavily, inspect the layer-bounds match used by the per-thread image pool. If transformed glyph output changes, compare against a build that disables the per-state transformed-font cache.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`
  If tiled fills regress only on macOS under positive scale transforms, bypass the scale-folding fast path and confirm the manual fallback still behaves correctly for that transform.
- `modules/juce_graphics/native/juce_CoreGraphicsContext_mac.mm`
  If frequently changing native images regress in throughput, profile the immutable `CFData` snapshot copy before considering any alternative; sharing mutable pixel storage with `CGImage` is unsafe on Sequoia/Tahoe.
- `modules/juce_audio_basics/sources/juce_ResamplingAudioSource.cpp`
  If audio-thread reallocations return, log host block sizes and ratio changes to confirm `prepareToPlay()` / `setResamplingRatio()` still pre-grow the ring buffer ahead of `getNextAudioBlock()`.
- `modules/juce_audio_utils/gui/juce_AudioThumbnail.cpp`
  If thumbnail scans still show allocator churn, inspect `ensureScratchSpace()` and `AddBlockScratch::ensureSize()` first; the current `HeapBlock::malloc()` calls still free and reallocate storage on each resize request.
- `modules/juce_graphics/images/juce_Image.cpp`
  If rescaled images look too sharp, show halos or differ from upstream, build with `JUCE_USE_STB_IMAGE_RESIZE=0` to compare. If translucent edges show bright fringes, check the clamp in `resizeWithStb()` that keeps premultiplied colours at or below alpha. The "Image rescaling" unit tests cover both.

### MIDI guidance
- `modules/juce_audio_basics/midi/juce_MidiMessage.cpp`
  Large MIDI payloads still allocate owned storage in `MidiMessage`. Prefer mitigating long-sysex churn at higher-level ingestion points by preallocating `MidiBuffer`/`MidiMessageCollector` storage or using partial-sysex callbacks where available, rather than changing `MidiMessage` ownership semantics.

## Editing Guidance

- Preserve upstream JUCE structure and style where possible.
- Keep fork-specific deltas narrow and explicit.
- If a change is specific to DSTYLE/WASM consumers, say so in comments or docs instead of letting it look like unexplained upstream divergence.
- If you add another fork-specific optimisation, document the affected file and the behavioural tradeoff here and in `README.md`.
