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

## Credits

Garden backdrop ([garden_nook](https://polyhaven.com/a/garden_nook)) and bark
([jolcham_oak_bark_01](https://polyhaven.com/a/jolcham_oak_bark_01)) are CC0 from Poly Haven.
