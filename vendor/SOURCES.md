# Frontend dependency sources

Package downloads from the shell were unavailable in this session. These relative tarballs keep installation reproducible without depending on another desktop project's path.

- gsap 3.15.0: packed from the already installed official GSAP package; distribution code and license retained.
- lenis 1.3.26: official npm registry tarball downloaded through the browser. SHA-512 integrity: s/xTCZCxTFvHbAN1OzuhNaN5YPJH2ail0XAkctKW1b+RUAG4nUL5UHLXwNko1h8aEeT2jspBXegMgPJd8zcuag==.
- recharts 3.10.1: packed from an already installed official package, with its installed production dependencies and react-is 19.2.8 bundled. Code and licenses retained. Dev scripts/workspaces are omitted from the bundled manifest. React and React DOM remain the application's peer dependencies, not bundled copies.

Use `npm ci` for a normal network-enabled installation. The three frontend additions resolve from this directory through package-lock.json.

Documentation: [GSAP matchMedia](https://gsap.com/docs/v3/GSAP/gsap.matchMedia()), [ScrollTrigger](https://gsap.com/docs/v3/Plugins/ScrollTrigger/), [Recharts accessibility](https://github.com/recharts/recharts/wiki/Recharts-and-accessibility).
