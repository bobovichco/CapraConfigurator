# Capra Configurator

Interactive 3D headphone color configurator with responsive camera framing,
shareable colorways, downloads, filament matching, and light/dark themes. It
currently includes Capra Audio's Satyr 4, Satyr 3, Satyr 2, Ouroboros, and
Faunus v1.1, and Open-Omega, an independent
headphone designed by DMS that is not a Capra headphone.

The base URL currently opens Satyr 4. Each model also has a permanent,
static-host-compatible link: `/?model=satyr-4`, `/?model=satyr-3`,
`/?model=satyr-2`, `/?model=ouroboros`, `/?model=faunus`, and
`/?model=open-omega`.
`DEFAULT_PRODUCT_MODEL` controls what the base URL opens, so it can change
later without breaking either permanent model link. Shared colorway links add
the existing versioned `config` parameter alongside the model parameter.

## Development

Run the app from this folder with:

```sh
pnpm dev
```

Then open the local URL Vite prints, usually `http://localhost:5173/`.

For a production build:

```sh
pnpm build
pnpm preview
```

The deployable static site is generated in `dist/`. Host that directory at the
root of a domain or subdomain so the model and mask asset paths resolve correctly.

Do not open the source `index.html` directly from Finder/File Explorer; the browser will block the module and GLB assets when loaded with `file://`.

## Rebuilding models from print files

The Satyr 3, Satyr 2, and Ouroboros GLBs combine their print files with the
headband and screws (and, for the Satyrs, the driver) in the Satyr 4 GLB.
Unzip each Printables download, then run:

```sh
pip install numpy scipy trimesh lxml networkx pillow
python scripts/build_satyr_3_model.py <files> public/satyr-4-grouped.glb public/satyr-3-grouped.glb
python scripts/build_satyr_2_model.py <files> public/satyr-4-grouped.glb public/satyr-2-grouped.glb
python scripts/build_ouroboros_model.py <files> public/satyr-4-grouped.glb public/ouroboros-grouped.glb
python scripts/build_faunus_model.py <files> public/faunus-grouped.glb
```

After changing a model, refresh its fallback images, listing every customizable
solid:

```sh
python scripts/build_software_preview.py public/satyr-3-grouped.glb public --name satyr-3 --mask-prefix satyr-3- --solids S000,S001,...,S015
```

Bought parts without CAD are simplified: the round ear pads, the Ouroboros and
Faunus drivers, and the Faunus headband (a generic Koss-style steel band).

## Model credits

The headphone designs are by [Capra Audio](https://www.printables.com/@CapraAudio),
converted here from print files to GLB assemblies.

| Model | License |
| --- | --- |
| [Satyr 3](https://www.printables.com/model/1186855-satyr-3-diy-hifi-headphones) | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) |
| [Satyr 2](https://www.printables.com/model/908999-satyr-2-diy-hifi-headphones) | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| [Ouroboros](https://www.printables.com/model/891812-ouroboros-diy-hifi-headphones) | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| [Faunus v1.1](https://www.printables.com/model/910930-faunus-v11-diy-hifi-headphones) | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) |
