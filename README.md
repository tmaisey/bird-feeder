# Leaping Cat Bird Feeder

![A marble cat hanging from a branch, catching two sparrows by the tail](renders/garden-hero.jpg)

A hanging bird feeder, 50 cm tall, in the spirit of Barbara Hepworth. A leaping tabby has just caught two
sparrows by the tail; their wings overlap a third, which carries the string. No post or branch joins them.
Birds feed from a bowl in the hollow through the cat's body, and its curled tail is the perch.

The sculpture is Python code that generates 3D-printable STL files. The garden image is a computer render;
**nothing has been test-printed yet**.

**[How it was built](docs/how-it-was-built.html)** is an illustrated, one-file write-up. Open it in a browser.

## Make one

```sh
uv run python -m feeder.build    # writes the STLs to models/, in about a minute
```

| You have | Print |
| --- | --- |
| A large printer or a print service | `cat-feeder-master.stl` |
| A printer with 250 mm in each direction | The three `part` files and four copies of `cat-feeder-pin.stl` |

Read the **[printing, assembly and care guide](docs/PRINTING.md)** before you start. It covers material, supports,
glue, load-testing and cleaning.

![Dimensioned views of the feeder](renders/cad-sheet.png)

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

The feeder was made in one Claude Code session. These are the prompts, word for word and in order.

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

Garden backdrop ([garden_nook](https://polyhaven.com/a/garden_nook)) and bark
([jolcham_oak_bark_01](https://polyhaven.com/a/jolcham_oak_bark_01)) are CC0 from Poly Haven.
