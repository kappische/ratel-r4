# Ratel R4

A small multiplayer desert buggy game built with Three.js. Drive an armed off-road buggy, jump on its rear rotary gun, and knock down pop-up targets and drones with friends.

**Play:** https://kappische.github.io/ratel-r4/

## How to play

- **On foot:** WASD move, Shift sprint, Space jump, E get into the nearest free seat
- **Driver:** W/S gas and brake, A/D steer, Space handbrake, R flip upright
- **Gunner:** mouse aim, hold left click to spin up and fire, right click to zoom
- **Anywhere:** Q swaps seats, E gets out, M mutes

Click the view to capture the mouse; Esc frees it. Keyboard and mouse only.

## Multiplayer

The opening screen is a public lobby listing every running game. Create a game and your browser hosts it; others join from the list, by its five-character code, or through the invite link shown in the top-right corner while you play.

Players connect over WebRTC using [PeerJS](https://peerjs.com/). PeerJS's free cloud service only introduces the browsers. Each browser first tries a direct connection (NAT punch-through via STUN); when a router or mobile network blocks that, traffic goes through the free public [Open Relay](https://www.metered.ca/tools/openrelay/) TURN server instead. The lobby shows a quick network check, and in a game the top-left status says whether you are connected directly or via the relay.

For a dedicated relay quota, sign up for a free Metered Open Relay account and paste your credentials URL into `METERED_TURN_URL` near the networking code in `index.html`.

### Netcode

- Each buggy is simulated by its driver's browser. Everyone else runs the same physics locally on that buggy, using the driver's latest controls: every update is timestamped on a clock shared with the host, fast-forwarded by its age, and simulated between updates, so wheels and suspension follow the terrain instead of gliding between points.
- Motion goes out as tiny packed arrays (about 150 bytes) on a separate unreliable, unordered data channel, so a lost packet is never resent or waited for: 30 updates a second while moving, instantly when a driver's inputs change, and a few per second when idle. Names, colours, seats, scores and hits travel separately, only when they change.
- Corrections fade in through a critically damped spring; only big teleports snap. Rendering interpolates between 120 Hz physics steps, and physics always catches up on real time after a slow frame.
- Players on foot are predicted from their velocity and kept planted on the ground.
- Measured with two players (weaving over bumps, handbrake drifts): remote buggies are drawn at their present position (effective delay about 0 ms) with a median error of 7 to 9 cm, on both a 50 ms and a 200 ms connection with 5% loss, using about 4 KB/s per driver.

## Models

Every 3D model (the buggy, wheels, rotary gun, drivers, rocks, cacti, props, targets and drone) is built from scratch by a Blender Python script, `tools/make_assets.py`, which exports `models/assets.glb`. To rebuild them: `pip install bpy` then `python3 tools/make_assets.py models/assets.glb`. If the model file is missing, the game falls back to simple built-in shapes.

## Running it yourself

It is a single `index.html` plus `models/assets.glb`, with no build step. Serve it from any static host, or open it locally through a simple web server (for example `npx serve .`).
