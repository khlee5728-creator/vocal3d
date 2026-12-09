# Articulation in 3D

An interactive 3D model of the vocal tract for learning how English speech sounds are made.

**Open it:** https://khlee5728-creator.github.io/vocal3d/

- **Explore**: pick a consonant or vowel and watch the lips, tongue, velum and vocal cords. Rotate the head, cut it open, switch on labels or X-ray.
- **Practice**: "Which sound is this?" The model makes a sound without naming it; choose from four. Three game types (Classic, Time attack, Survival) and five levels (Place, Manner, Voicing, Vowels, Mixed).

No sign-in. Progress (rank, badges, looks) is stored only in the visitor's own browser.

## Link options

Add these to the address to open a particular screen:

| Option | Values | Example |
|---|---|---|
| `mode` | `practice` | `?mode=practice` |
| `level` | `place` `manner` `voicing` `vowels` `mixed` | `?mode=practice&level=voicing` |
| `game` | `classic` `time` `survival` | `?mode=practice&game=time` |
| `tab` | `consonants` `vowels` `view` | `?tab=vowels` |
| `s` | a sound symbol, to open Explore on that sound | `?s=k` |

## Notes

- The model is schematic: shapes are idealized to show place, manner, voicing and lip rounding.
- Made with AI. The code and the 3D model were written with an AI coding assistant (Claude Code).
  The badge, host-character and result art was generated with an AI image model (Nano Banana Pro, through Higgsfield). The page says so in its footer and next to the artwork in Practice.
- **Listen** reads the example word with the browser's built-in speech synthesis, so the voice depends on the device.
- Built as a single HTML file with [three.js](https://threejs.org/) loaded from a CDN. The hair, clothes, ears and accessories are a separate model file (`assets/v3d-blender/`, made with Blender scripts); if it cannot be loaded, the page falls back to a simpler look drawn in code.
- To open a downloaded copy by double-clicking `index.html`, keep the `.glb.js` file next to the `.glb` file: browsers do not let a local page read the `.glb` directly.

## For maintainers

The scripts that rebuild the character model (Blender) and check the page are in [`tools/`](tools/README.md).

## License

Free for classroom and personal use. The code and the 3D model are licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/); the character, badge and result artwork (`assets/badges/`, `assets/host/`, `assets/results/`) is not licensed for reuse. See [LICENSE.md](LICENSE.md).
