# PRD: Leaping Cat Bird Feeder

## Vision

A domestic tabby leaps into the air; three sparrows escape above it. Garden birds feed in a hollow through
the cat's body. It hangs from a tree on string.

## Requirements

- About 50 cm tall in total, including the birds and the hanging eyelet.
- One connected sculpture: cat, three sparrows and eyelet.
- An enclosed feed space with somewhere to perch.
- Birds and insects cannot get into the rest of the sculpture.
- Hangs upright from a single string.
- Style of Barbara Hepworth: smooth ovoid masses, a pierced form, incised lines.
- The cat and birds link directly and naturally, with no visible post or stem.
- Professional finish: something a discerning customer would pay for.
- Presentation: CAD images, a polished-stone garden render with bokeh, a README and a one-file HTML write-up.

## Decisions (agreed 2026-12-27)

| Decision | Choice | Why |
| --- | --- | --- |
| Delivery | One master STL and a split set for a ~25 cm printer | Works with a print service or at home |
| Feed space | Hollow pierced through the torso | Hepworth's signature device; the body is the roof |
| Tabby | Carved grooves | STL has no colour; reads in one material |
| Docs | Lean docs, no agents-starter template | User choice |

## Design choices made while building

- **The animals carry the load.** Each paw holds a sparrow's tail, and those birds' wings overlap the lead bird's,
  which holds the eyelet. This replaced a first version where the cat's tail became a branch.
- **The tail is the perch**, on the left side only. The right side has a rounded lip.
- **The strength limit is 10 MPa at 5 kg.** Fused wings are the weak point, so `feeder/strength.py` simulates them.
- **The upper cut goes through the forearms**, so no seam crosses the face.
- **The sculpture is one closed solid** with no internal void. The slicer's infill sits behind closed walls.
- **The seed bowl is small, curved and drained.** BTO notes a halt to sales of flat-surface feeders over disease risk.

## Exclusions

No colour data, no separate stripe parts, no squirrel-proofing, no removable seed tray.

## Sources

- Pierced forms from 1932: https://www.nationalgalleries.org/art-and-artists/artists/dame-barbara-hepworth
- Hepworth's open interiors: https://www.thehistoryofart.org/barbara-hepworth/pierced-forms-and-string-construction/
- Flat-surface feeders and disease: https://www.bto.org/sites/default/files/bt125-23-25_0.pdf
- Drainage: https://www.homesandgardens.com/gardens/how-to-find-a-bird-feeder-that-limits-infection
- ASA vs PETG outdoors (filament vendor): https://qidi3d.com/blogs/print-lab/asa-vs-petg-filament-direct-sunlight

No authoritative perch-diameter figure was found; the 16 mm tail perch is a judgement call.
