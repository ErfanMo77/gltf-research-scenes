# OpenPBR Shader Playground

![OpenPBR Shader Playground showing a green bottle airplane, paint supplies and MeetMAT on a child's desk](gltf/openpbr-shader-playground.png)

*Desk* · [Full cover, 1826 × 1022](gltf/openpbr-shader-playground.png) · [All eight camera views](#reference-renders)

OpenPBR Shader Playground Copyright 2024 Adobe. All rights reserved.

This glTF 2.0 adaptation of [OpenPBR Shader Playground](https://dpel.aswf.io/openpbr-shader-playground/) has eight cameras in one static scene. The green bottle airplane, mason jar and backlit paper drawings show how coatings, transmission and scattering interact under area lights.

The [source record and credits](source/provenance.yaml) identify the original OpenUSD scene, MaterialX materials and textures. The [ASWF Digital Assets License v1.1](source/LICENSE.md) governs use and redistribution. Include the copyright notice above when publishing images.

## Viewing the scene

Extract the entire `openpbr-shader-playground` folder from `gltf_research_scenes_openpbr-shader-playground.zip`. Both variants require `KHR_texture_basisu`. Keep the [shared geometry buffer](gltf/openpbr_shader_playground.bin) and [textures folder](gltf/textures/) beside the glTF files.

1. Open the [extended glTF](gltf/openpbr_shader_playground_extended.gltf) for the reference materials. The [core glTF](gltf/openpbr_shader_playground_core.gltf) uses the standard metallic-roughness material model.
2. Load the [HDR environment](gltf/openpbr_shader_playground_environment.hdr) at strength **1.0** with no additional rotation. The original dome rotation is baked into the image.
3. Enable direct sampling of emissive triangles. Four single-sided planes represent the rectangular lights. The spherical emitter behind MeetMAT stays visible to the camera and can appear as a bright spot beside the figure.
4. Choose camera **0** and a **4:3** viewport for the [full room](#room). Use **ACES** with an exposure multiplier of **1.15** and turn off automatic exposure.

Blender 5.3 can read the external KTX2 files. Its default importer expands a single 4K texture to 256 MiB of float pixels before packing, so the complete scene can require tens of GiB of memory. Check the color space of imported images. In the tested build, the importer labeled sRGB base colors as linear. Data maps such as roughness and normals should use Non-Color.

## Cameras

The cover uses a custom widescreen view of the desk. The eight cameras in the glTF retain the original **4:3** framing. Camera 0 corresponds to `renderCam_main` in USD.

| Index | glTF camera | Reference render |
| ---: | --- | --- |
| 0 | `Camera` | [Room](#room) |
| 1 | `renderCam_mainCU` | [Desk](#desk) |
| 2 | `renderCam_CU_scissors` | [Scissors](#scissors) |
| 3 | `renderCam_CU_planeTOP` | [Bottle and wings](#bottle-and-wings) |
| 4 | `renderCam_CU_paintBrushes` | [Paintbrushes](#paintbrushes) |
| 5 | `renderCam_CU_planeFrnt` | [Airplane nose](#airplane-nose) |
| 6 | `renderCam_CU_meetMATandTube` | [MeetMAT and paint tube](#meetmat-and-paint-tube) |
| 7 | `renderCam_CU_matAndJar` | [MeetMAT and mason jar](#meetmat-and-mason-jar) |

## Geometry and textures

| Shared data | Amount |
| --- | ---: |
| Meshes / primitives | 335 / 345 |
| Vertices / triangles including lights | 5,615,345 / 7,187,499 |
| Geometry buffer | 314.24 MiB |
| Unique KTX2 files | 150 (803.14 MiB) |
| 4096² / 2048² / 1024² textures | 126 / 23 / 1 |
| Textures referenced by core / extended | 133 / 146 |

The scene uses meters and Y up. The conversion bakes one level of Catmull–Clark subdivision into 176 meshes, including the green bottle. It honors explicit refinement overrides and otherwise uses the Arnold subdivision setting for Catmull–Clark meshes.

The mason jar and its liquid both specify a refinement level of zero. Subdividing them can change the bright reflection just below the liquid line. Look for it in the [mason jar close-up](#meetmat-and-mason-jar) or at the lower left of the [paintbrush view](#paintbrushes).

Each KTX2 image uses Basis Universal UASTC with rate-distortion optimization (RDO), Zstandard compression and a full mip chain. Maps used by both variants are stored once. There are no PNG texture fallbacks.

Textures retain their source dimensions up to 4096 pixels per side. The wings combine 2K opacity with 4K base color at 4K. The paper plans expand from 4090 × 4096 to 4096 × 4096 for block alignment. Color maps use sRGB, data maps use linear samples and normal maps are renormalized at each mip level. RDO uses lower lambda values for normal maps, anisotropy, transmission and base color with opacity to preserve detail.

## Material differences

The extended variant includes experimental coat and fuzz layers based on the [Adobe USD file format plug-in fields](https://github.com/adobe/USD-Fileformat-plugins/tree/58ef4833db8390cd7cf8beba41a4a22cd2a16103/gltf). Renderers should evaluate each layer once, choosing the experimental model or its fallback.

| Source feature | Extended glTF approximation |
| --- | --- |
| Coat | The bottle, lamp, ceramic mug, cord, mason jar glass and bubbles use `KHR_materials_coat`. The `KHR_materials_clearcoat` fallback approximates the base reflection under the coat. It cannot reproduce the full colored layer. |
| Fuzz | The towels, bottle, ceramic mug and bubbles in the mason jar use `KHR_materials_fuzz`. The `KHR_materials_sheen` fallback can change the brightness at grazing angles. |
| Bottle and glass jar | The specular weight changes the refractive IOR. The fallback adjusts base reflectance for the coat and splits the green tint between entry and exit. The jar's transmission mask preserves the paint. A renderer evaluating the draft coat may also tint the transmitted light. |
| Juice, paint and other scattering media | Draft `KHR_materials_scatter` represents transmission and subsurface scattering in one homogeneous volume. Their weights determine extinction. The scattering color accounts for competing absorption. The original independent lobes are approximate. |
| Paper | The drawings and paper plans use thin-walled `KHR_materials_scatter` with transmission and no volume. Viewers that ignore scatter can show overly transparent paper. |
| Other thin surfaces | Diffuse transmission approximates scattering through the straw and foam. Open tape, foam and inner ice use thin specular transmission. |
| Window masks and MeetMAT | Scalar opacity and roughness preserve the numeric texture samples. Color textures, including the jar's scattering map, use sRGB encoding. |
| Bubble film | **As authored** keeps the OpenPBR thin-film weight at its default of zero. Select **Bubble film at 400 nm** to experiment with iridescence on the two bubble meshes in the juice glass. The thickness is a test value and the effect is subtle at room scale. |

The [core glTF](gltf/openpbr_shader_playground_core.gltf) shares the geometry, cameras and texture folder. Clear glass uses alpha blending with 0.35 opacity at full transmission. The jar's mask keeps its painted details opaque. Core emission is limited to the unit range. Expect dimmer lighting and weaker bottle and jar silhouettes.

## Reference renders

The cover and all eight views use the extended glTF in `vk_gltf_renderer` with the supplied HDR at strength **1.0**, **ACES** tone mapping and a fixed exposure multiplier of **1.15**. Each render uses 1,024 samples per pixel, 24 bounces and OIDN. The tested renderer used the clearcoat and sheen fallbacks.

The [conversion report](gltf/conversion.yaml) records the custom cover under `reference_render` and the eight **1600 × 1200** camera views under `reference_render.frames`. Each entry includes the camera pose, field of view and clipping planes in `options`. The renders use pinhole cameras. The original focus distances are stored in the glTF camera metadata.

### Room

![Window light on the open drawer and the two chairs under the desk lamp](gltf/openpbr-shader-playground_main.png)

### Desk

![Green bottle airplane on paper between the glowing MeetMAT figure and a pencil mug](gltf/openpbr-shader-playground_mainCU.png)

### Scissors

![Scissors on a painted sheet beside the wheel, woven red cloth and ceramic mug](gltf/openpbr-shader-playground_scissors.png)

### Bottle and wings

![Light reflecting off the ridges of the green bottle between the cardboard wings](gltf/openpbr-shader-playground_planeTOP.png)

### Paintbrushes

![Paint-stained brushes hanging from the wooden chair](gltf/openpbr-shader-playground_paintBrushes.png)

### Airplane nose

![A red pacifier at the nose of the bottle airplane](gltf/openpbr-shader-playground_planeFrnt.png)

### MeetMAT and paint tube

![MeetMAT beside a squeezed paint tube and paint on paper](gltf/openpbr-shader-playground_meetMATandTube.png)

### MeetMAT and mason jar

![Light around MeetMAT shining through the glass and colored liquid in the mason jar](gltf/openpbr-shader-playground_matAndJar.png)
