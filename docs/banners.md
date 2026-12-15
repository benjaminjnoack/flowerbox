# README banners

flowerbox's README opens with a picture, [flowerbox.svg](flowerbox.svg),
and a pedal can have one of its own in the same style. Each is a single
hand-written SVG made by a short Python script. No drawing program is
involved.

## The style

A soft crayon look, like a picture book:

- **Pastel colours** with plum outlines (`#5b4170`), never black. Sky
  gradient `#bfe6f7` → `#fbf6d8`, hills `#d6efc4`/`#a9de8c` with polka-dot
  patterns, puffy white clouds outlined in `#9cc9e6`, a striped yellow sun.
- **The daisy character**: 12 white petals around a yellow centre, oval
  eyes with a white glint, a smile, and pink cheeks. Faces are separate
  `<g>`s (open smile, closed smile, happy closed eyes, wink) laid over the
  `#daisy` symbol with `<use>`.
- **Crayon lines**: each group goes through the `#crayon` filter
  (`feTurbulence` + `feDisplacementMap`, scale about 3.5), which makes the
  edges wobble like a hand-drawn line. A light `#grain` filter over the whole
  picture (opacity 0.18) gives it paper texture.

## How to make one

1. Copy [`tools/banner/flowerbox_banner.py`](../tools/banner/flowerbox_banner.py)
   into the pedal and keep its `<defs>` (filters, patterns, `#daisy`, faces,
   `#cloud`). Replace the scene. Use a `viewBox` of 1200×400.
2. Draw in painter's order: sky, sun and clouds, hills, ground, the scene,
   then the grain on top.
3. For a scene in perspective (a road, a vehicle), project 3D points with a
   pinhole camera, `x = cx + f·X/Z`, `y = cy − f·(Y − h)/Z`. Build the shapes
   from the projected corners, rounding the corners with quadratic curves so
   they stay cartoonish, and draw far before near. Keep character heads
   flat and facing the viewer, and scale them up beyond true size so the
   face reads.
4. Show motion with dust puffs, pale streaks pointing back along the path,
   a scarf blowing back and loose petals. Keep them clear of the face.
5. Preview with `rsvg-convert in.svg -o out.png` and look at it, including
   a 2× crop of the edges.
6. Save the SVG in the repository (`docs/` in flowerbox, a folder such as
   `images/` in a pedal), with the script next to it so it can be redrawn.
   Put it first in the README:

   ```html
   <p align="center"><img src="images/<pedal>.svg" alt="<what it shows>" width="100%"></p>
   ```

## Pitfalls

- **Edges**: the displacement filter samples outside the canvas, which leaves
  a pale, uneven line along any edge where filtered shapes meet it. Put an
  unfiltered plain shape of the same colour underneath (see "ground" in the
  script).
- **No text**: GitHub shows the SVG as an image, so fonts are whatever the
  viewer has. The README heading carries the name instead.
- **Filters on transformed `<use>`**: keep the filter region in
  `objectBoundingBox` units (the default). A `userSpaceOnUse` region is
  measured in the element's own scaled coordinates and clips it.
- Use original characters and settings. A game's or show's look can inspire
  the style, but don't copy its characters or scenes.
