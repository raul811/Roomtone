# Publishing checklist (GitHub)

1. Create a **public** repo named `ha-roomtone`, with a short description: "Schedule volume and music for every room (Home Assistant)".
2. Upload everything in this folder, keeping the structure (the `custom_components` folder must be at the repo root).
3. Replace `YOUR-USERNAME` in `README.md` and `custom_components/roomtone/manifest.json`, and `YOUR NAME` in `LICENSE`.
4. Add topics: `home-assistant`, `hacs`, `custom-component`, `music-assistant`, `media-player`, `volume`.
5. Settings → General → Social preview: upload `docs/social-preview.png`.
6. Create a release tagged `v2.0.0` (HACS installs from releases).
7. Check the **Validate** workflow in the Actions tab is green.
8. Optional: submit to the HACS default list later, or share on the Home Assistant community forum.

Delete this file before publishing if you prefer.
