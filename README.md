# Ratel R4

A small multiplayer desert buggy game built with Three.js. Drive an armed off-road buggy, jump on its rear rotary gun, and knock down pop-up targets and drones with friends.

**Play:** https://kappische.github.io/ratel-r4/

## Vehicles

- **Ratel R4**: the rotary-gun buggy (driver + gunner), long-travel suspension, all-wheel drive. Four of them on the map.
- **Vesper GT**: an original light-blue two-seat sports coupe (driver + passenger), low and stiff, rear-wheel drive, quicker and grippier on smooth ground but easy to beach on big bumps.

## Destruction

Red and blue fuel drums explode when shot (3 hits) or rammed; blasts throw nearby vehicles and players, knock over targets and set off drums close by. Crates splinter when shot or rammed. Cacti stop you at low speed but snap if you hit them hard. Everything respawns after a while and breakage is shared between all players.

## Desert
- Every wheel digs a continuous rut into the sand: a darker pressed groove with raised berms either side. Ruts get deeper when the wheel is loaded or spinning, and fade out after about a minute.
- The sand uses a custom shader: strong light/shade contrast on the dune faces, a warm glow along the edges, a soft sheen towards the sun and small glints up close. The outer desert has wind-swept dune ridges with sharp crests.

## How to play

- **On foot:** WASD move, Shift sprint, Space jump, E get into the nearest free seat
- **Passenger:** mouse to look around
- **Driver:** W/S gas and brake, A/D steer, Space handbrake, R flip upright
- **Gunner:** mouse aim, hold left click to fire (the first round leaves on the click, and the rate climbs from 9 to 15 rounds/s as the barrels spin up), right click to zoom
- **Anywhere:** Q swaps seats, E gets out, M mutes

Click the view to capture the mouse; Esc frees it.

### Phones and tablets

Touch controls appear automatically (landscape works best; FULL goes fullscreen where the browser allows it).

- **Left stick:** walk (push all the way to sprint), or gas/brake and steer when driving. In the gun or passenger seat it also turns the view.
- **Drag anywhere else on the screen:** look around and aim. Works at the same time as the stick and buttons.
- **Buttons:** JUMP / BRAKE / FIRE (changes with your seat), GET IN / OUT, GUN / SEAT / DRIVE to swap seats, FLIP (driver) or ZOOM (gunner), and SND to mute.

## Performance

- **Auto quality:** the game measures your display's refresh rate when it loads, then adjusts resolution, bloom and shadow size to hold it (up to 144 fps, so 120 fps on a 120 Hz screen). It steps down quickly when frames are missed and creeps back up when there is headroom.
- **F3** (or the backtick key) shows a frame-rate readout: fps, frame time, quality level, render scale and the detected refresh rate. Add `?fps` to the URL to show it from the start.
- **G** switches to fixed quality and cycles through the levels, from 0 (sharpest, with bloom) to 5 (fastest); after level 5 it goes back to auto. Add `?q=0` … `?q=5` to the URL to pin a level.
- **Draw batching:** rocks, props, cacti, targets and vehicle parts that share a model and material are drawn as one instanced batch. Anything off-screen, and too far away to cast a shadow into view, is skipped. That cut draw calls from about 700 to about 200 per frame.
- **Terrain tiles:** the ground is split into 16 tiles that share one set of vertex buffers, so tiles behind the camera are skipped. Shadows use cheaper 4-tap filtering.
- **Input latency:** input is read at the start of the frame it arrives in. Your own car is drawn where it is at that moment (extrapolated past the last 120 Hz physics step, not blended a step behind). The turret mesh takes the new aim before the frame is drawn and before any round is fired.
- **Chase camera:** the camera orbits rigidly around a pivot, so mouse look is exact and the car never swims on screen. The pivot follows the car exactly along the ground but rides out suspension bounce vertically. The lift that keeps the camera above the dunes is eased, and the shadow map is snapped to whole texels so shadow edges don't crawl while driving.
- **Low-latency canvas:** on a hardware GPU the game asks Chrome/Edge for a `desynchronized` canvas, which skips the page compositor (about one frame less delay). It is never used with software rendering. If a session with it ever stalls, it switches itself off on the next load. `?lowlat=0` forces it off and `?lowlat=1` forces it on.
- **GPU queue watch:** a fence is placed after every frame. If the GPU is still busy with the frame from two frames ago, frames are queueing up, which adds delay, so the auto quality steps down even if the frame rate still looks fine. The F3 readout shows this as `gpu-queue`.

## Multiplayer

The opening screen is a public lobby listing every running game. Create a game and your browser hosts it; others join from the list, by its five-character code, or through the invite link shown in the top-right corner while you play.

Players connect over WebRTC using [PeerJS](https://peerjs.com/). PeerJS's free cloud service only introduces the browsers. Each browser first tries a direct connection (NAT punch-through via STUN); when a router or mobile network blocks that, traffic goes through the free public [Open Relay](https://www.metered.ca/tools/openrelay/) TURN server instead. The lobby shows a quick network check, and in a game the top-left status says whether you are connected directly or via the relay.

For a dedicated relay quota, sign up for a free Metered Open Relay account and paste your credentials URL into `METERED_TURN_URL` near the networking code in `index.html`.

### Netcode

- Each buggy is simulated by its driver's browser. Everyone else runs the same physics locally on that buggy, using the driver's latest controls: every update is timestamped on a clock shared with the host, fast-forwarded by its age, and simulated between updates, so wheels and suspension follow the terrain instead of gliding between points.
- Dead reckoning on the sender: the driver keeps a hidden ghost of its buggy, simulated exactly the way others predict it from the last update sent. A new update goes out only when the real buggy drifts from the ghost (more than 5 cm or about 1 degree), when the driver's inputs change (sent three times in case of loss), or on a 0.3 s heartbeat (1 s when parked). Players on foot and the gunner's aim use the same idea.
- Updates are binary: positions to the centimetre in 16-bit integers, rotation packed into 4 bytes ("smallest three"), suspension in single bytes, and a 1-byte slot instead of the peer id. A driver's update is about 38 bytes, on a separate unreliable, unordered data channel so nothing is ever resent or waited for. Names, colours, seats, scores and hits travel separately and only when they change.
- Corrections fade in through a critically damped spring; rendering interpolates between 120 Hz physics steps, and physics always catches up on real time after a slow frame.
- Measured with two players (weaving over bumps, handbrake drifts): about 6 to 7 updates a second at roughly 0.25 to 0.3 KB/s per driver; remote buggies drawn at their present position with a median error of 6 to 8 cm and at worst about 0.27 m, on both a 50 ms and a 200 ms connection with 5% packet loss.

## Models

Every 3D model (the buggy, the Vesper GT, wheels, rotary gun, drivers, rocks, cacti, props, targets and drone) is built from scratch by a Blender Python script, `tools/make_assets.py`, which exports `models/assets.glb`. To rebuild them: `pip install bpy` then `python3 tools/make_assets.py models/assets.glb`. If the model file is missing, the game falls back to simple built-in shapes.

## Running it yourself

It is a single `index.html` plus `models/assets.glb`, with no build step. Serve it from any static host, or open it locally through a simple web server (for example `npx serve .`).
