# Swarm & Heat — Optimization Observatory

[Open the public simulation](https://swarm-heat-lab.vercel.app) — no login required.

An interactive comparison of Particle Swarm Optimization (PSO) and Simulated Annealing (SA). The browser runs both algorithms locally, with seeded randomness and equal objective-evaluation budgets.

## Run locally

Use Node.js 22 or newer:

```sh
npm ci
npm run build
npm test
python3 -m http.server 8765 --directory dist
```

Open http://localhost:8765. The built dist folder also works with any static HTTP host.

## Deploy on Vercel

Import this repository. Framework: Other. Build: `npm run build`. Output: `dist`.
The included vercel.json supplies these settings. Disable Vercel Authentication for production if the link should be publicly accessible.

## Features

- Editable 3D forest with shared start/goal, trees, rocks and safety margins.
- PSO and SA routes, convergence charts, step/replay/scrub controls and CSV export.
- Three.js landscapes for Sphere and Rastrigin with visible search candidates.
- A reproducible 120-run browser experiment and separately recorded Python results.
- Responsive desktop/mobile interface; no accounts or external APIs required.

The animated route markers are previews along the current best routes, not simulated vehicle physics. Collision checks use circular obstacle footprints plus a safety margin. Costs are measured by the numerical engine; the 3D scene is a visualization of those values.

`study/` includes the original Python code and run-level records. Full convergence histories and charts can be regenerated with the instructions in study/README.txt. Browser and Python random-number generators differ; their run results are not interchangeable.

Three.js is MIT-licensed; the build includes its license in dist/vendor/THREE-LICENSE.txt. fflate is MIT-licensed and is used only to package the downloadable study.
