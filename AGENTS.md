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
- `juce_add_module_bundle(...)` materializes concrete JUCE bundle targets so module sources compile once per real build context.
- Apple `.mm` exclusion policy for JUCE bundle sources lives in the shared helper layer.
- `juce::juceaide_icons` and `JUCEAIDE_ICONS_PATH` are exported so source-mode consumers can reuse a dedicated icon helper tool.
- Consumers may set both `JUCEAIDE_PATH` and `JUCEAIDE_ICONS_PATH` before `add_subdirectory(JUCE...)` to skip the recursive helper bootstrap.

### Runtime/performance adjustments
- `modules/juce_dsp/frequency/juce_FFT.cpp`
  Fallback real-only FFT reuses per-thread heap scratch for large FFT sizes instead of allocating a fresh heap buffer per call.
- `modules/juce_graphics/native/juce_RenderingHelpers.h`
  Software-renderer transparency layers skip offscreen buffering when opacity is `>= 1.0`, skip allocation when the clip is empty, and reuse exact-size ARGB layer images from a small per-thread pool.
- `modules/juce_graphics/native/juce_RenderingHelpers.h`
  Software-renderer glyph drawing caches the derived axis-aligned transformed `Font` per saved-state instead of rebuilding it for each glyph.
- `modules/juce_gui_basics/components/juce_Component.cpp`
  `StandardCachedComponentImage` consolidates fragmented `validArea` regions and falls back to full cache invalidation after a rectangle-count threshold to bound clip setup cost.

## Editing Guidance

- Preserve upstream JUCE structure and style where possible.
- Keep fork-specific deltas narrow and explicit.
- If a change is specific to DSTYLE/WASM consumers, say so in comments or docs instead of letting it look like unexplained upstream divergence.
- If you add another fork-specific optimisation, document the affected file and the behavioural tradeoff here and in `README.md`.
