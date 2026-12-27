# Leaping Cat Bird Feeder

**A tabby that catches birds, and feeds them**

![A marble cat hanging from a branch in a garden, paws raised to catch two sparrows by the tail](renders/garden-wide.jpg)

A hanging bird feeder, half a metre tall, in the spirit of Barbara Hepworth. It was sculpted entirely in Python code,
which generates STL files for 3D printing. The garden pictures are computer renders in a marble finish;
**nothing has been test-printed yet**.

[Make one](#make-one) · [Work on the design](#work-on-the-design) · [The prompts behind it](#the-prompts-behind-it)

## How it was built

This story is also a [one-file web page](how-it-was-built.html) with a small interactive demo. GitHub shows only its
source, so download it and open it in a browser.

### The animals hold each other up

<img src="renders/garden-hero.jpg" width="520" alt="The whole sculpture: a leaping cat holding two sparrows by the tail, their wings overlapping a third sparrow on the cord">

The brief was a cat leaping at three sparrows. The puzzle was what joins them, since everything has to hang from one
string.

Here, nothing extra does. Each front paw has just caught a sparrow by the tail. Those two birds spread their wings over
the wings of a third, and the third carries the string.

Together they form a ring around open air. Hepworth made her first pierced sculpture in 1932, and the hole became her
signature. This piece has two: the ring, and the hollow where the birds feed.

### The first version had a post in disguise

In the first design, the cat's tail grew into a branch that carried the birds. It worked, but it looked like plumbing,
and its evenly spaced rings looked machined. The second version removed the branch, rebuilt the anatomy, and let the
stripes taper, break and fork.

| First version: a tail that doubles as a branch | Final version: paws, tails and wings do the work |
| --- | --- |
| ![Early model with a thick ringed tail rising into a branch that holds three birds](renders/first-version.png) | ![Final model with the cat's paws linked directly to the sparrows](renders/cad-three-quarter.png) |

### Shapes that melt together

Most 3D models are built from triangles. This one starts as distances: for any point in space, the code knows how far
it is from the surface.

Blend two distances and the shapes flow into each other, like clay pressed together. That is how a thigh becomes a hip
without a seam. The stripes, eyes and feathers are then carved in the same way. Triangles come last, for the printer.

### A face worth looking at

<img src="renders/garden-detail.jpg" width="520" alt="Close view of the marble cat's upturned face between its raised paws, with the three sparrows above">

The cat gazes up past its paws. Brow, cheeks, whisker pads and chin are separate forms, blended, with almond eyes set
into carved sockets.

The stripes follow each limb's own direction and fade towards the belly, as they do on a mackerel tabby. They are
grooves up to 2 mm deep, so they show in any single material and can be painted.

| The carved surface | The same surface as triangles: 666,000 in the whole model |
| --- | --- |
| ![CAD close-up of the cat's face](renders/cad-face.png) | ![The same view with the triangle mesh drawn on](renders/cad-mesh.png) |

### Dinner is inside the cat

<img src="renders/garden-feeding.jpg" width="520" alt="The oval hollow through the cat's body with a bowl of seed, and the tail curling beneath it">

An oval hollow runs right through the body, so the cat is its own roof and birds can see out both ways. The tail curls
round beneath the opening as a perch.

The seed sits in a small, curved bowl with three drains. It is small on purpose. The British Trust for Ornithology
[notes a halt to sales of flat-surface feeders](https://www.bto.org/sites/default/files/bt125-23-25_0.pdf) amid research
into feeders and disease, so this one holds only a day or two of food and is easy to wipe clean.

Everything else is one closed solid. Birds and insects cannot get in.

### Could wingtips really hold a cat?

That was the risk in this design, so it was simulated before it was accepted. The model was split into small cubes, held
at the forearms and pulled upwards at the string with a force of 5 kg, about six times its loaded weight.

| Calculated | Result |
| --- | --- |
| Peak stress, against a 10 MPa design limit | 6 MPa |
| Weight, printed with light infill | 0.7 kg |
| Lean from upright when hung | 0.4° |
| Seed in the bowl | 75 ml |

![Dimensioned front, side, back and top views: 500 mm tall, 223 mm wide, 217 mm deep](renders/cad-sheet.png)

### Three parts, one sculpture

<img src="renders/cad-exploded.png" width="480" alt="Exploded view of the three printed parts: birds with forearms, body, and legs, with four pins between them">

There is one file for a large printer, and a three-part set for a home printer. Four hidden pins line up the joints.
The upper cut passes through the forearms and steps around the head, so no seam ever crosses the face.

### What the checks caught

- **A bowl with no lip.** The hollow had cut below its rim, so seed would have rolled out.
- **A wall that was too thin.** The front of the bowl was under 5 mm thick.
- **Stray threads.** A smoothing step pulled a few points out into hair-thin spikes.
- **A sliver of tail on the wrong part.** It showed up in the exploded drawing, and now has its own test.

## Make one

The STL files are not stored here. Generate them with [uv](https://docs.astral.sh/uv/):

```sh
uv run python -m feeder.build    # writes the STLs to models/, in about a minute
```

| You have | Print |
| --- | --- |
| A large printer or a print service | `cat-feeder-master.stl` |
| A printer with 250 mm in each direction | The three `part` files and four copies of `cat-feeder-pin.stl` |

Read the **[printing, assembly and care guide](docs/PRINTING.md)** before you start. It covers material, supports,
glue, load-testing and cleaning.

## Work on the design

```sh
uv run pytest                    # checks the STLs and the write-up, in about 4 minutes
uv run python -m feeder.render   # CAD images
uv run python scripts/build_page.py   # rebuilds the write-up
```

- Dimensions and forms are in [feeder/design.py](feeder/design.py). Always rebuild before testing.
- Requirements and decisions are in [docs/PRD.md](docs/PRD.md); the feature list is [docs/SPEC.json](docs/SPEC.json).
- The garden renders need Blender's Python package, which `uv` fetches, and five free files from Poly Haven. See the
  top of [scripts/garden_render.py](scripts/garden_render.py).

## The prompts behind it

The feeder was made in one Claude Code session. These are the prompts that shaped it, word for word and in order.

**1. The brief**

> capture state through docs as you work
>
> create a stl file for a bird feeder shaped like a domestic cat jumping up in the air with birds flying away above
> it. Cat is a tabby, make the birds three sparrows flying away from the cat up in the air. I want it to have an
> enclosed space for the bird feed to sit and the birds to perch, the birds and bugs can't get into the rest of the
> sculpture. It should assemble as a single piece, and hang from a piece of string from a tree. Use the style of
> Barbara Hepworth.
>
> approx 50cm tall total. clear?

Claude replied with four multiple-choice questions. The answers were:

| Question | Choice |
| --- | --- |
| How should the STL be delivered? | One STL + split parts |
| Where should the birds feed? | Pierced hollow in the cat |
| How should the tabby markings appear? | Carved grooves |
| Start from the agents-starter template? | No, lean docs only |

This led to the first version, with the cat's tail as a branch.

**2. Renders and write-up**

> when you've finished create some rendered snapshots in both standard CAD rendering and a rendered version of one in
> shiny stone finish hanging from a tree in a garden. Bokeh background effect. Readme write-up and elegant html page
> write-up of how it was built with images and concise explanations. one file html

**3. The redesign** (sent while the renders were being set up)

> make the link between the cat and the bird more organic and natural, perhaps linking the animals rather than visible
> links. and make it look much more natural and organic. work hard to make it look very professional and arty

**4. The finish** (sent during the redesign)

> make it look very very professional. something a discerning customer would pay for

**5. This section**

> show the chain of prompt inputs from me in the readme

## Credits

- Garden backdrop ([garden_nook](https://polyhaven.com/a/garden_nook)) and bark
  ([jolcham_oak_bark_01](https://polyhaven.com/a/jolcham_oak_bark_01)): CC0 from Poly Haven. The scenes were path-traced
  in Blender's Cycles.
- Hepworth reference: [National Galleries of Scotland](https://www.nationalgalleries.org/art-and-artists/artists/dame-barbara-hepworth).
