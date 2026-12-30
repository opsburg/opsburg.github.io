<p align="center"><img src="public/logo.png" alt="Opsburg" width="96"></p>

# Opsburg website

Source of [opsburg.dev](https://opsburg.dev), the public site of Opsburg, the platform that builds and ships your apps and AI agents and turns keeping your cloud up into a city-builder game. Next.js 16 static export, Tailwind v4, React 19.

## Develop

```bash
pnpm install
pnpm dev      # http://localhost:3020
```

## Build

```bash
pnpm build    # static export to ./out, with sitemap.xml and robots.txt
```

## Deploy

Pushing to `main` runs `.github/workflows/deploy.yml`, which builds the site and publishes `./out` to GitHub Pages. Pull requests run the build without deploying. On the free plan GitHub Pages needs the repository to be public.

## The 3D city

The buildings, the islands, the airship and the automaton are modelled in Blender by code, not by hand. `blender/kit.py` holds the modelling helpers, `blender/assets.py` one function per model, and `blender/build.py` puts them together, bakes the soft shadows into the vertex colours and writes `public/models/opsburg.glb`. The file is committed, so building the site doesn't need Blender.

To change a model, edit `blender/assets.py` and build the file again (Blender 5.x):

```bash
blender --background --factory-startup --python blender/build.py -- --out public/models/opsburg.glb
# add --preview <folder> to also render still images of the hero, by day and by night
# add --sheet clocktower,vault to render a sheet of single models
```

The scenes find the parts they animate by name: the clock hands, the gears, the chimney tops for the steam. A child called `hand_hour` under `clocktower` is exported as `clocktower__hand_hour`, and `part()` in `src/components/scene/kit.ts` looks it up. Colours stay in the site: the models only name their materials (`brass`, `roof`, `window`...), and `createStage` in `kit.ts` paints them, so day and night keep working.

## Where things live

- `src/lib/site.ts`: name, URLs, tagline and the map from city buildings to real infrastructure
- `src/app/page.tsx`: home page
- `src/app/gamified-devops/page.tsx`: why gamified DevOps, with the streak scene (`src/components/StreakScene.tsx`)
- `src/app/vibe-coding/page.tsx`: vibe coding for everyone, governed, with the workshop scene (`src/components/WorkshopScene.tsx`)
- `src/app/faq/page.tsx`: FAQ
- `src/app/not-found.tsx` (exported as `404.html`, served by GitHub Pages for any missing path), `src/app/error.tsx`, `src/app/global-error.tsx`: the error pages, on `src/components/ErrorScreen.tsx`
- `src/components/HeroScene.tsx`: the 3D home hero; `src/components/scene/`: the pieces the page scenes share
- `public/models/opsburg.glb`: the 3D models of the city, built with Blender from `blender/` (see below); `src/components/scene/models.ts` loads the file once for all three scenes
- `src/components/SkyCity.tsx`: the SVG city, used when WebGL is missing
- `public/logo.png`, `src/app/icon.png`, `src/app/apple-icon.png`: the logo (generated with Gemini)
