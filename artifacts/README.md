# PEPE RUN · Night Worlds

Production background atlas with three original pixel scenery sets: willow-and-lily marsh, restrained neon rooftops, and a ruined hilltop observatory. All raster pixels are drawn on an integer grid without antialiasing. The dark lower scene is deliberate: foreground actors should dominate.

## Delivery / actual asset URLs

These are real repository-relative asset URLs; no hosted deployment URL is claimed. All complete SHA-256 values, byte lengths, and image dimensions are in [result.json](result.json). The production game needs only the atlas and cell map.

| Asset URL (from repository root) | Purpose | Dimensions / format |
| --- | --- | --- |
| [artifacts/backgrounds.png](backgrounds.png) | Final nine-cell atlas | 960 × 384, PNG RGBA8 |
| [artifacts/backgrounds.json](backgrounds.json) | Cell rectangles, world distances, scroll ratios | JSON |
| [artifacts/backgrounds.source.svg](backgrounds.source.svg) | Editable vector original, nine named pixel-run groups | 960 × 384, SVG |
| [artifacts/build-atlas.py](build-atlas.py) | Editable geometry, palettes, rasterizer and exporters | Python 3; standard library only |
| [artifacts/preview.png](preview.png) | Two exact horizontal repeats per world, composited far→mid→near | 1920 × 1152, PNG RGBA8, 3× nearest neighbor |
| [artifacts/readability-preview.png](readability-preview.png) | Proxy frog/gold/violet review at camera phases 0 and 137 | 1920 × 1152, PNG RGBA8, 3× nearest neighbor |
| [artifacts/checks.json](checks.json) | Measured structural and contrast results | JSON |
| [artifacts/check-atlas.py](check-atlas.py) | Independent on-disk PNG/SVG checks | Python 3; standard library only |
| [artifacts/concept.png](concept.png) | Generated art-direction study; not the production atlas | 1536 × 1024, PNG |

Atlas SHA-256: `84d044cf05e95e67aa3d8aaa4734e77a049350f2e382a245bd4ebd16854ac18d`.

## Cell map and integration

Coordinates have a top-left origin; each rectangle is 320 × 128 with exclusive right/bottom bounds.

| Row / world | Far sky | Mid skyline | Near scenery | Suggested start |
| --- | --- | --- | --- | --- |
| Lily Marsh | (0, 0) | (320, 0) | (640, 0) | 0 m |
| Neon Rooftops | (0, 128) | (320, 128) | (640, 128) | 400 m |
| Ruined Observatory | (0, 256) | (320, 256) | (640, 256) | 1000 m |

Draw far, then mid, then near, then gameplay actors. Scroll ratios are **0.12 / 0.38 / 0.72**. Ground is **cell-local y=104** (atlas y=104/232/360), with opaque near ground through y=127. Empty mid scenery is preserved for y=104–127. Wrap each extracted cell horizontally at 320 pixels, rather than wrapping the entire atlas. Use nearest sampling and integer screen placement; disable mipmaps. If an engine requires linear filtering, extract/extrude cell gutters separately to avoid adjacent-cell sampling.

Transitions change art only. Keep the same actor coordinates, collision world, speed, jump/gravity, and ground line. At a suggested distance, switch or blend corresponding world layers with their existing scroll phases. The JSON is descriptive asset metadata, not executable gameplay logic. No game code or physics is modified by this delivery.

## Checks and visual findings

`python3 artifacts/build-atlas.py` regenerates the atlas, SVG, map and both production previews offline. `python3 artifacts/check-atlas.py` validates the written bytes and writes `checks.json`. A second rebuild reproduced all five generated outputs byte-for-byte. Nothing needs installation or network access.

Checks passed: PNG signatures, chunk CRCs and RGBA8 headers; all nine rectangles and parallax ratios; all far pixels opaque; mid/near binary alpha with clean transparent RGB; mid clear below the ground; near ground continuous across every x; all nine first/last pixel columns exactly equal, including alpha; nine editable SVG groups reconstruct the PNG exactly; preview pixels equal the two-repeat composite at 3× nearest sampling. The pinned reference hash also passed. Matching boundary pixels is a structural check, not a universal perceptual proof.

The atlas, repeated composite, and proxy preview were visually inspected. Willows and reeds, windows and ventilation units, and arches/dome/armillary identify the three worlds. No obvious horizontal seam was seen in the repeated composite. Skyline signage and moons stay above the darker gameplay corridor. The frog proxy, gold diamond, and violet spike are visually distinct at both reviewed scroll phases. These proxies are newly drawn review markers; they are not supplied PEPE RUN sprites and do not appear in the atlas.

Minimum solid-fill contrast against the union of opaque scenery colors at y=64–103 (a conservative bound over independent horizontal layer phases):

| World | Green #79df62 | Gold #ffd05a | Violet #ad79ff |
| --- | --- | --- | --- |
| Lily Marsh | 6.155:1 | 7.076:1 | 3.413:1 |
| Neon Rooftops | 6.176:1 | 7.101:1 | 3.425:1 |
| Ruined Observatory | 6.212:1 | 7.141:1 | 3.444:1 |

The lower corridor has a scenery relative-luminance cap of 0.052. These measurements use the WCAG luminance formula as a diagnostic; they do not certify sprite recognition or game accessibility. Contrast higher in the sky is weaker: whole-cell violet minima are 1.024:1, 1.284:1, and 1.056:1 because of bright moons/signage. If actors enter those heights, their outlines and motion need review.

**Known unmet structural requirements: none. Unverified visual requirements:** actual game-sprite readability in motion, transition blending inside the game, and subjective approval of “premium” art quality. Actual actor sprites/runtime were not supplied. The chosen final approval step is an in-game owner review at native and target display scales, including jumps, gold/violet overlaps, and both transition distances; this delivery does not claim that review occurred.

## Provenance and rights limits

The supplied reference was downloaded and verified against the brief's SHA-256:

- [Pinned PNG](https://raw.githubusercontent.com/identity-md-launches/goal-3502-build-audit-deploy-pepe/c37a47850e3f6605a39c8b6259248c9424a4e47a/media/backgrounds/backgrounds.png): `d24147eec6cf88190af0e4a84bae74409ad440e32b1786a0cf8ef5a447a23a69`.
- [Adjacent JSON](https://raw.githubusercontent.com/identity-md-launches/goal-3502-build-audit-deploy-pepe/c37a47850e3f6605a39c8b6259248c9424a4e47a/media/backgrounds/backgrounds.json) and [adjacent source](https://raw.githubusercontent.com/identity-md-launches/goal-3502-build-audit-deploy-pepe/c37a47850e3f6605a39c8b6259248c9424a4e47a/media/backgrounds/atlas_source.py) were read as reference data. Local copies under `reference/` retain their bytes; the source has a `.txt` extension and was not executed. Only the PNG was content-pinned by the brief; the other downloaded files have recorded hashes but no supplied authenticity pin.

The reference supplied the layout, palette mood, and world concepts. The final pixel geometry and Python/SVG source were constructed for this assignment; no reference raster pixels were copied into the final atlas. The installed image tool generated `concept.png` as a visual study, which informed the theme and was not downsampled or composited into the final art. The deterministic source rebuilds all production images without an image service.

No stock fonts, external textures, third-party code packages, or network runtime dependencies are used. Reference licensing and PEPE/name/character rights were not established by this assignment; retaining reference material for provenance does not grant redistribution or trademark rights. Generated concept art may be nonexclusive. No third-party rights clearance, exclusivity, or legal warranty is claimed. Keep the reference and concept files outside the game's runtime asset bundle unless their use is separately approved.
