# The Blender pipeline findings - the render loop's own gate
## 2026-12-14. The same rigor as the Sculta loop, applied to the
## Blender presentation.

## The technical findings (the pipeline)
1. **EEVEE headless renders BLACK on this machine** (the GPU
   context unavailable in the background mode with the model
   servers wiring the GPU). CYCLES is the working engine (the
   red-cube probe proved it).
2. **The glb import is LAZY**: the mesh data loads after the
   import call returns - the polygon-count filter captured an
   empty list in the early rounds (the materials never
   assigned). Capture the objects, not the data.
3. **`materials.clear()` does not exist** in Blender 5.2 (the
   AttributeError). The assignment pattern: append + the polygon
   material_index.
4. **The metal needs the environment**: the metallic BSDF
   reflects the world - the near-black world makes the metal
   invisible. The brightened world (0.35) gives the metal
   something to reflect.
5. **The family scene has no accent objects** (the buttons live
   in the individual device files, not the genE scene export) -
   the accent coloring needs the genE export to include them.

## The creative findings (the critique arc)
- The round-1: black frames (the engine + the scale)
- The round-2: the geometry visible, the clay look (the
  materials not landing)
- The round-3: the environment response appears (the tower
  picks up the world), the shadows ground the objects - a solid
  mid-stage clay/material-test render
- The gap to the product shot: the HDRI contrast, the accent
  objects in the scene export, the color story

## The standard going forward
Every Blender presentation runs the SAME gate as the Sculta
designs: the render -> the vision critique -> the findings
recorded -> the fix -> the re-render. No one-shot shipping. The
first-round verdicts are honest even when the answer is "not a
product shot yet."
