# Leaping Cat Bird Feeder

A 3D-printable hanging bird feeder: a leaping tabby cat and three sparrows that hold each other up, in the style of
Barbara Hepworth. The geometry is Python code (signed distance fields); STLs are generated, never hand-edited.

## Workflow

TDD is the default: SPEC entry (`passes: false`) → failing test → implement → `passes: true` → commit.
Tests check the generated STLs, so **always rebuild before testing**:

```sh
uv run python -m feeder.build    # writes models/*.stl
uv run pytest
uv run python -m feeder.render   # writes renders/cad-*.png
uv run --script scripts/garden_render.py ASSET_DIR   # writes renders/garden-*.jpg (see its docstring)
uv run python scripts/build_page.py   # writes how-it-was-built.html
```

Tests cannot judge looks. After any shape change, render and **look at the images**.

## Project index

After every edit, walk this table and update any doc whose "When to Use" matches the change.

| Path | Description | When to Use |
| --- | --- | --- |
| `README.md` | Public introduction and quick start | **Must** be updated when commands, files or the concept change. It tells the same story as `docs/page.template.html`: change both together |
| `docs/PRD.md` | Requirements, decisions, exclusions, sources | Read before changing the design. **Must** be updated when a requirement or decision changes |
| `docs/SPEC.json` | Feature and test backlog | Update **before** writing any code, and again when tests pass |
| `docs/PRINTING.md` | Print, assembly, hanging and cleaning guide | **Must** be updated when parts, joints, drains, eyelet or weight change |
| `docs/page.template.html` | Source of the write-up | Edit when the design story or any quoted figure changes, then run `build_page.py` |
| `how-it-was-built.html` | Generated one-file write-up | Never edit; rebuild it after new renders |
| `feeder/sdf.py` | Shape primitives and voxel field | Edit to add a new kind of primitive |
| `feeder/design.py` | All dimensions and the sculpture itself | Edit to change the shape |
| `feeder/build.py` | Meshing, splitting, STL export | Run to generate STLs; edit for part or joint changes |
| `feeder/strength.py` | Stress simulation of the paw, tail and wing links | Run after changing the arms or birds |
| `feeder/render.py` | CAD images | Run after every shape change |
| `scripts/garden_render.py` | Marble garden renders (Blender) | Run after shape changes that show; edit for materials or cameras |
| `scripts/package.sh` | Makes `bird-feeder.zip` (git-ignored): tracked files plus STLs | Run to share the project; rerun after any change |
| `scripts/build_page.py` | Embeds images into the write-up | Run after changing the template or renders |
| `tests/test_presentation.py` | Checks images, README and write-up | Run after rebuilding the write-up |
| `tests/test_models.py` | Checks on the generated STLs | Run after every build |
| `models/` | Generated STLs (git-ignored) | Send to the slicer; never edit |
| `renders/` | CAD and garden images; `first-version.png` is kept for the write-up | Look here to review the design |
