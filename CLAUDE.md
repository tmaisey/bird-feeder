# Leaping Cat Bird Feeder

A 3D-printable hanging bird feeder: a leaping tabby cat and three escaping sparrows, in the style of
Barbara Hepworth. The geometry is Python code (signed distance fields); STLs are generated, never hand-edited.

## Workflow

TDD is the default: SPEC entry (`passes: false`) → failing test → implement → `passes: true` → commit.
Tests check the generated STLs, so **always rebuild before testing**:

```sh
uv run python -m feeder.build    # writes models/*.stl
uv run pytest
uv run python -m feeder.render   # writes renders/*.png
```

Tests cannot judge looks. After any shape change, render and **look at the images**.

## Project index

After every edit, walk this table and update any doc whose "When to Use" matches the change.

| Path | Description | When to Use |
| --- | --- | --- |
| `docs/PRD.md` | Requirements, decisions, exclusions, sources | Read before changing the design. **Must** be updated when a requirement or decision changes |
| `docs/SPEC.json` | Feature and test backlog | Update **before** writing any code, and again when tests pass |
| `docs/PRINTING.md` | Print, assembly, hanging and cleaning guide | **Must** be updated when parts, joints, drains, eyelet or weight change |
| `feeder/sdf.py` | Shape primitives and voxel field | Edit to add a new kind of primitive |
| `feeder/design.py` | All dimensions and the sculpture itself | Edit to change the shape |
| `feeder/build.py` | Meshing, splitting, STL export | Run to generate STLs; edit for part or joint changes |
| `feeder/render.py` | Preview images | Run after every shape change |
| `tests/test_models.py` | Checks on the generated STLs | Run after every build |
| `models/` | Generated STLs (git-ignored) | Send to the slicer; never edit |
| `renders/` | Preview images | Look here to review the design |
