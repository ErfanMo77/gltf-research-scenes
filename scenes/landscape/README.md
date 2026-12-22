# Landscape

![A path through the meadow between two birches](gltf/landscape.png)

*view-0* · [Main glTF reference, 1920 × 1080](gltf/landscape.png) · [All five views](#reference-renders)

Jan-Walter Schliep, Burak Kahraman and Timm Dapper of [Laubwerk](http://www.laubwerk.com) created this meadow, pond and lake. The glTF has five cameras and 30,034 plant and meadow instances in **one static scene**. There are no animations.

The full PBRT scene is **1.36 GB**, so it’s too large to include here. You can download it from the [PBRT v4 scene collection](https://github.com/mmp/pbrt-v4-scenes/tree/30cf4a0346ae5a80a2d7a530a3ef7d0fa4f70572/landscape). This repository includes the [license](source/LICENSE.txt), [source details](source/provenance.yaml) and [original render](source/view-0.png).

## Loading the scene

Download `gltf_research_scenes_landscape.zip` from the [releases page](https://github.com/ErfanMo77/gltf-research-scenes/releases) and extract the whole `landscape` folder. Both variants require `EXT_mesh_gpu_instancing` and share the 737 MB `landscape.bin` buffer. Keep the buffers beside the glTF files.

| File in `gltf/` | When to use it |
| --- | --- |
| [landscape_extended.gltf](gltf/landscape_extended.gltf) | Use this for refractive water, clearcoat and diffuse transmission through foliage. It references the optional micromaps in `landscape_omm.bin`. |
| [landscape_core.gltf](gltf/landscape_core.gltf) | Use this when the viewer lacks material extensions. It keeps reflected leaf color and uses alpha blending for water. Instancing is its only extension. |
| [landscape_environment.hdr](gltf/landscape_environment.hdr) | Load this equirectangular sky at intensity **3** with no extra rotation. It is the only light source. |

Select **Camera** for **view-0**. The other cameras are named **view-1** through **view-4**. World distances and camera clipping distances are in metres. A root scale of 0.01 converts the mesh coordinates, placements and camera positions from centimetres.

### Importing into Blender

Landscape relies heavily on instancing. In [Blender 4.0 and later](https://developer.blender.org/docs/release_notes/4.0/add_ons/#gltf-20), use **File → Import → glTF 2.0**. The built-in importer reads `EXT_mesh_gpu_instancing` automatically.

On **Blender 3.6 or earlier**, upgrade Blender or install a compatible add-on that explicitly supports **importing** `EXT_mesh_gpu_instancing`. Both Landscape variants require this extension.

## Reference renders

These five views show the extended glTF rendered in `vk_gltf_renderer` at **1920 × 1080** with the supplied HDR at intensity 3. All use a maximum of five bounces, opacity micromaps and a 9,000 K white balance. DLSS and denoising were off.

The renders follow each PBRT camera's framing, lens radius, focus distance, ISO and sample count. **view-3** uses 2,048 samples per pixel for its shallow depth of field. The other four views use 512. The renderer's **Clip** mode matches the original PBRT image's sRGB conversion.

The [conversion report](gltf/conversion.yaml) lists all five images and their camera settings under `reference_render.frames`, starting with **view-0**. For **view-3**, the recorded options roll the camera 180° to prevent stretched background blur. Rotate that render 180° to restore the original framing.

### view-0

![The meadow path at eye level](gltf/landscape.png)

### view-1

![The path leading to the pond, seen from above the birches](gltf/landscape_view-1.png)

### view-2

![Aerial view of the meadow, fence and pond](gltf/landscape_view-2.png)

### view-3

![Sunlit grass seed heads in focus against blurred trees](gltf/landscape_view-3.png)

### view-4

![A wooden dock among reeds at the end of the meadow path](gltf/landscape_view-4.png)

## Geometry

The glTF stores **14.8 million triangles**. Trees and patches of meadow reuse the same meshes, so each copy needs only a position, rotation and scale. Counting every copy brings the total to **4.13 billion triangles**.

| Count | PBRT source | glTF |
| --- | ---: | ---: |
| Shapes or primitives | 370 shapes | 310 primitives in 100 meshes |
| Object instances | 30,259 | 30,034 on 28 nodes |
| Stored triangles | 27,885,845 | 14,794,683 |
| Triangles after placement | 4,330,850,339 | 4,134,709,304 |
| Stored vertices | 24,609,092 | 13,933,093 |

PBRT defines 32 objects. Two are never placed, and two are empty. Skipping the empty objects removes 225 placements. The remaining 28 objects use GPU instancing. Another 100 shapes, including the pond and lake, have their own nodes.

Sharing identical geometry saves **8.8 million stored triangles**. Removing 65,863 fully transparent triangles from the plant meshes eliminates **183 million triangles** across all their copies.

<details>
<summary>Triangle counts and conversion checks</summary>

The stored count includes each mesh once. The count after placement includes every copy in the scene. That’s why trimming a few triangles from a plant mesh can remove millions of triangles across the meadow.

| Conversion step | Change in stored triangles | Change after placement |
| --- | ---: | ---: |
| Exclude unplaced definitions | −1,835,752 | 0 |
| Share identical geometry | −8,798,273 | 0 |
| Remove zero-area triangles | −136,225 | −7,223,659 |
| Remove triangles fully below the alpha cutoff | −65,863 | −182,786,855 |
| Simplify water, trunks, terrain and paths | −2,272,163 | −6,147,635 |
| Close the lake and pond | +17,114 | +17,114 |

The [conversion report](gltf/conversion.yaml) starts after the first step. Excluding the two unused PBRT objects leaves 358 shapes, 26,050,093 triangles and 22,871,532 vertices.

- **Placement.** Of the 258 parts in the reusable objects, 167 have their own position, rotation or scale. The converter applies these to the vertices before placing each object. Among the 30,034 instances, 802 scale by different amounts along different axes. None need shear or mirroring.
- **Missing data.** The converter repaired 67,044 zero-length normals. One bark mesh had neither normals nor texture coordinates, so it uses flat shading and PBRT’s default UVs.

</details>

### Simplification

Simplifying the water, tree trunks, terrain and paths removed **2.27 million stored triangles**. The pond surface uses 86% fewer triangles and the birch trunk uses 47% fewer. The simplifier skips leaves and grass with alpha masks.

The **0.5 mm error limit** helps preserve small ripples and bark detail. In the birch close-up, the shading normal changed by more than 5° at 0.09% of pixels. With a looser 2 mm limit, that rose to 3.73%.

The images show the meshes **before simplification on the left** and **after on the right**. The middle row enlarges the same patch of water. Both columns use the same cameras, lighting, materials and closed water volumes.

![Pond, pond detail and birch trunk with unsimplified and release geometry](images/landscape-simplification-comparison.png)

## Textures

Both variants share **131 embedded PNGs** in `landscape.bin`. Together they occupy 127.4 MB of the 737 MB buffer. The original PBRT scene references 191 PNG files.

| Image type | Count | Stored size | Use |
| --- | ---: | ---: | --- |
| 8-bit RGB | 39 | 77.1 MB | Base color |
| 8-bit RGBA | 92 | 50.3 MB | Base color with an alpha mask for cutouts |

The textures range from **98 × 166** pixels to a **2,000 × 8,192** birch bark map. They use sRGB for color and linear alpha for coverage. A renderer that expands them all to RGBA8 needs about 419 MiB for the base levels or 558 MiB with full mip chains, before allocation overhead.

The sky is a separate **2,048 × 1,024** Radiance HDR file (3.55 MB). It is excluded from the PNG totals.

## Materials

- **Water** — Both meshes have rippled surfaces, vertical walls and flat floors below the terrain. Each floor lies 400 mesh units (4 m) below the highest point of its surface. The extended glTF requires `KHR_materials_volume` with `thicknessFactor` 400, `KHR_materials_transmission` with factor 1 and `KHR_materials_ior` with IOR 1.3. Water has zero roughness. Only these closed volumes in the extended variant are single-sided.
- **Coated surfaces** — Both variants correct 67 base color textures and two constant colors for internal reflection. The mapping in linear RGB is `c × (1 − F) / (1 − F × c)` with `F ≈ 0.59635`. The extended glTF adds `KHR_materials_clearcoat` with factor 1 and converted roughness. Its fixed IOR of 1.5 approximates PBRT's 68 coats at 1.333 and one at 1.25. The clearcoat makes the meadow path in **view-0** visibly brighter than in PBRT.
- **Diffuse transmission** — All 66 PBRT materials of this type use the same texture for reflection and transmission. PBRT clamps each lobe separately. The extended glTF splits one color equally between the lobes via `KHR_materials_diffuse_transmission`. The texture for each of the 49 materials with scale 0.8 gets a gain of 1.6 before the split. Linear channels above 0.625 clip, limiting each lobe to 0.5. The core variant shares the texture and keeps only reflection. The largest clipped fraction among the three color channels averages 0.4% across these materials and reaches 10% in the worst case.
- **Cutouts** — 92 materials use `MASK`. PBRT uses stochastic alpha. The glTF stores linear alpha and applies a fixed cutoff of 0.5, equivalent to 188/255 for an 8-bit sRGB mask. A viewer that ignores diffuse transmission can also make the extended foliage too bright.
- **Bump textures** — The source references are retained in metadata. The glTF has no baked bump detail.

## Opacity micromaps

The 191 masked primitives account for 5,905,904 triangles before placement and 2,539,853,691 after placement (61.43%). The extended glTF uses the [draft EXT_mesh_opacity_micromap extension](https://github.com/KhronosGroup/glTF/pull/2623) to skip many alpha lookups. A viewer can ignore this optional extension and use the original masks.

The release uses **four states, maximum level 6 and a target edge of 2 texels**. The bake reads the base color alpha, its factor and the cutoff with bilinear filtering and repeat wrapping. It shares 16,083 micromap records. The 24.9 MB buffer includes 11.8 MB of 16-bit indices. About 8.13% of the masked area remains unknown when weighted by placement count. Unknown regions fall back to the material test.

### Release benchmark

The table shows **GPU time for path tracing** on a GeForce RTX 4060 Laptop GPU (8 GB). The extended scene ran at native **1920 × 1080**, one sample per pixel per frame and a maximum depth of 12, with the supplied HDR at intensity 3. DLSS and denoising were off. The timer excludes scene loading, acceleration structure builds and post-processing.

| Traversal | Micromaps off | Micromaps on | Speedup |
| --- | ---: | ---: | ---: |
| Ray-tracing pipeline | 135.3 ms | 85.3 ms | 1.59× |
| Ray queries | 155.5 ms | 94.7 ms | 1.64× |

Each result averages two passes through all five views, with 28 timed frames per view per pass. Micromaps added 21.7 MiB of scene memory.

### Choosing a micromap setting

**Level 6 with a 2-texel target** balances file size and coverage. Level 5 saves 9.3 MB but leaves 13.3% of the masked area unresolved, up from 8.13%. Level 8 brings that down to 4.57% for an extra 11 MB. Timings varied more between runs than between settings, so there was no clear speed winner.

### Reading the debug views

Each row shows the render, then the debug view with micromaps off and on. Black edges mark resolved hits. Yellow edges indicate any-hit shader calls, which can include water.

![Views 0 and 2 with path tracing, micromaps off and micromaps on](images/landscape-omm-debug.png)

## Renderer optimization for repeated meshes

**This is an important optimization tip:**

A renderer can group each repeated mesh into one bottom-level acceleration structure (BLAS) and keep separate materials and opacity settings for its primitives. Applying this optimization to the 24 meshes that contain multiple primitives would reduce the number of TLAS entries from **407,566 to 30,134** (92.6% fewer).

## Source and licenses

- The [original PBRT image](source/view-0.png) is preserved at its source resolution for comparison. Its film settings are under `render` in the [conversion report](gltf/conversion.yaml).
- The [scene license](source/LICENSE.txt) is CC-BY-4.0. [Provenance](source/provenance.yaml) identifies the PBRT checkout, source hashes and original reference. The full PBRT geometry and textures remain upstream.
- [Qwantani (Pure Sky)](https://polyhaven.com/a/qwantani_puresky) by Greg Zaal, with sky edits by Jarod Guest, is [CC0-1.0](gltf/landscape_environment_LICENSE.txt). The included HDR has the PBRT light transform and world reflection baked in.
