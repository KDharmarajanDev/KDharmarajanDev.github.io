# Interactive 3D Research Showcase — Architecture & Implementation Plan

> **Branch:** `exp/interactive-research-3d`  
> **Status** — The inline tour is ready for local review. The original routing and camera proposals below are retained for historical context.
> **Inspiration:** [The Movement Lab @ Stanford (`tml.stanford.edu`)](https://tml.stanford.edu/) — adapted to Karthik Dharmarajan's static personal website, realistic robot rollout assets, and fast-first loading requirement.

---

## Current implementation

The **3D Tour** button in Publications replaces the paper list with the viewer. The first visit starts in **List**. The browser remembers the last view selected on this device. Restoring the tour preserves page position and keyboard focus, and loads Three.js and the models as Publications approaches the viewport. Direct links to papers and experiments override the saved view for that visit.

The full-width overview places all four experiments around a single orbit. The transparent canvas shows the homepage background in both themes. Scroll to approach an experiment, advance its motion and continue to its neighbor. Scroll back to reverse the path. Selecting a robot jumps to its experiment. **Play tour** and **Play** continue from the current scroll position, including between experiments. Scrolling pauses playback. With reduced motion enabled, playback stays within the selected experiment. **List** restores all 15 publications in the same section.

The four stops are research areas. The benches face nearly the same direction. The camera moves directly between neighbors at working height. Selecting a station or using an arrow skips intervening scenes with a short fade. Select the area name for a brief research summary and the papers in that area. The eye control hides the annotations where available. Scroll or press **Play** to advance. A silent clip loads automatically if the 3D viewer is unavailable.

| Research area | Graphical abstract | Papers |
| --- | --- | --- |
| Interactive imitation learning | The camera frames the plate and bowl together. A wrist marker shows when the operator corrects the R1 Pro’s reach before it transfers the bread. | I3L, Fleet-DAgger |
| Video generation for open-world manipulation | The camera moves closer to the opening drawer. Tracked points illustrate how motion in a generated video can guide a Franka. | Dream2Flow, CHORD |
| Cross-embodiment transfer | RoVi-Aug varies the robot and camera angle in images from Franka demonstrations. A policy trained on the augmented demonstrations transfers to the UR5 for the drawer pull. | RoVi-Aug, Mirage |
| Surgical robotics | Two dVRK arms perform autonomous suturing. The stitch plays without on-screen captions or annotations. | STITCH, ORBIT-Surgical, AVSI |

See [scene provenance and verification](scripts/3d/README.md) for reconstruction limits and local preview instructions.

## 1. Original design decisions

### Locked-In Choices
1. **Entry Triggers (Both):**
   - **Primary trigger:** Segmented view switch (`List | ◈ 3D Tour ↗`) in the `#publications` section header.
   - **Secondary trigger:** Quiet `3D Tour` link in the sticky top navigation bar (`.section-nav-links`), styled subtly alongside `About · News · Publications`.
2. **Routing:** **Dedicated static route** at `/research-3d/index.html`, with a clear `← Standard View` exit back to `/#publications`.
3. **Curated Research Scope (4 Clusters · 9 Featured Visual Projects):**
   - Focus strictly on the four robotics themes with strong, visually legible 3D manipulation rollouts (dropping Cloud/Fog, BOMP, and overlapping surgical framework papers from the 3D tour while linking back to all 15 publications on `/#publications`):
     1. **Open-World Robot Manipulation with Video Generation Models** (*Dream2Flow*, *CHORD*)
     2. **Cross-Embodiment Transfer of Robot Policies** (*RoVi-Aug*, *Mirage*)
     3. **Interactive Imitation Learning** (*I3L*, *Fleet-DAgger*)
     4. **Surgical Robotics** (*STITCH*, *ORBIT-Surgical*, *AVSI*)
4. **Visual Fidelity & Smoothness:**
   - Use **realistic 3D robot URDFs and video-reconstructed task scenes** (authored offline from Karthik's rollout videos + robot URDFs via Astra / Real2Sim / Blender), aggressively optimized into compact **baked `.glb` + trajectory bundles** so scrolling remains silky smooth at 60–120 FPS.

### Hard Requirements
- **Fast, informative default on every load:** Loading `/` (`index.html`) must **always** render the existing lightweight, semantic static homepage immediately. **0 bytes** of Three.js, WebGL shaders, URDFs, meshes, or rollout trajectories are fetched, parsed, or initialized on `/`.
- **No sticky auto-boot into 3D:** Reloading or visiting `/` never redirects to `/research-3d/` (no `localStorage` override).
- **Zero framework regression:** Stay aligned with [`Agents.md`](./Agents.md) — pure static files served directly from GitHub Pages (`.nojekyll`, previewable via `python3 -m http.server`), with **no React, CRA, Redux, MUI, or runtime bundler**.
- **Single source of truth for publications:** Every featured paper in `research-3d/clusters-data.js` is validated against `index.html` by `scripts/check-site.py` so titles, venues, and links never drift.

---

## 2. Inspiration Analysis: What to Borrow vs. Change from `tml.stanford.edu`

| Dimension | `tml.stanford.edu` | Our Plan (`kdharmarajan.com`) |
| --- | --- | --- |
| **Default Entry** | Heavy 3D stage loads first (~50 initial requests behind a progress bar), with an opt-out `⚡ Lite Mode` button. | **Inverted:** Fast, informative static HTML loads first (`0 B` of 3D overhead). Interactive 3D is strictly **opt-in** at `/research-3d/`. |
| **Scroll Coupling** | Scroll drives a damped camera around a circular plinth (`4100vh`) while character clips mostly loop autonomously. | **Dwell-and-Scrub:** Scroll both moves the virtual camera *between* the 4 clusters and deterministically scrubs each robot's **task rollout time `t = 0 → 1`** forward/backward. |
| **Tech Stack & Asset Weight** | React + React Three Fiber + Drei + 37 `.gltf/.bin/.glb/.obj` files. | **Vanilla ES Modules + self-hosted Three.js** (`~170 KB` gz) + **4 Meshopt/Draco-compressed realistic `.glb` scenes** (`<= 1.5 MB` each) streamed progressively. |
| **Visual Language** | Stanford crimson (`#af1414`), extruded 3D hero typography, obsidian dark room. | **Matches existing `styles.css` dark tokens:** deep slate (`#10151c`), blueprint grid, electric cyan (`#64d8ff`), surgical teal (`#5eead4`), generative violet (`#9b74ff`), `Inter` + monospace telemetry. |
| **UI & Edge Cases** | Right drawer clips on mid-widths (`~992px`), footer overlaps fixed buttons, rapid scroll triggers aborted card video fetches, no `prefers-reduced-motion` rules. | Responsive right drawer (desktop) → collapsible bottom sheet (mobile/tablet), non-overlapping HUD safe zones, active-cluster-only media previews, full `prefers-reduced-motion` chapter-stepping mode. |

---

## 3. Where & How Interactive Mode Is Triggered (UX & Routing Sketch)

### 3.1 Trigger Placement on the Default Page (`index.html`)

Both triggers are plain semantic `<a>` links to `/research-3d/` — adding `< 400 bytes` of HTML/CSS and **zero JavaScript** to `index.html`:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Karthik Dharmarajan    About   News   Publications   ◈ 3D Tour    [◐]   │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  Karthik Dharmarajan                                     ┌───────────┐  │
│  PhD student at UC Berkeley advised by Sergey Levine...  │  Portrait │  │
│  [LinkedIn] [GitHub] [Scholar] [Twitter] [CV]            └───────────┘  │
│                                                                         │
│  News                                                                   │
│   ● Nov 2026  I3L won Best Presentation Award...                        │
│   ○ Jun 2026  Dream2Flow won Best Paper Award...                        │
│                                                                         │
│  ─────────────────────────────────────────────────────────────────────  │
│  Publications                                 ┌──────────────────────┐  │
│                                               │ List │ ◈ 3D Tour  ↗  │  │
│  ┌─────────────┐                              └──────────────────────┘  │
│  │  i3l.mp4    │  I3L: Iterative Interactive Imitation Learning...      │
│  └─────────────┘  [Paper] [arXiv] [Website] [Code] [Summary]            │
│                                                                         │
│  ┌─────────────┐                                                        │
│  │  chord.mp4  │  Choreographing a World of Dynamic Objects...          │
│  └─────────────┘                                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

- **Top Nav (`◈ 3D Tour`):** Styled slightly more muted than `About / News / Publications` (or with a subtle pill outline on hover) so top-of-page visitors notice it without cluttering the clean header.
- **Publications Header (`List | ◈ 3D Tour ↗`):** Contextualizes the 3D showcase directly as an interactive view of the research portfolio.
- **Exit & Return Flow:**
  - `/research-3d/index.html` pins a clean **`← Standard View`** link top-left returning to `/#publications` (and a closing footer note: *"Showing 9 featured projects · View all 15 publications →"*).
  - Native browser Back navigation returns cleanly and releases all WebGL GPU memory automatically.
  - Progressive enhancement: `@view-transition { navigation: auto; }` gives modern browsers a smooth cross-fade between `/` and `/research-3d/` with zero extra JS.

---

## 4. Curated 4-Cluster Taxonomy & Scroll-Scrubbed 3D Rollouts

The 3D tour showcases **4 clusters (9 papers)** selected for strong visual robotics demonstrations. All 15 papers remain available on `/#publications`.

### Cluster 01 — Open-World Robot Manipulation with Video Generation Models
- **Kicker:** `01 / VIDEO GENERATION TO 3D ACTION`
- **Accent Palette:** Electric Cyan (`#64d8ff`) + Violet Flow Trails (`#9b74ff`)
- **Publications (2):**
  1. **Dream2Flow** *(ICRA 2026 · Best Paper Award, SRRA Workshop)* — Bridging Video Generation and Open-World Manipulation with 3D Object Flow
  2. **CHORD** *(CVPR 2026)* — Choreographing a World of Dynamic Objects
- **Realistic 3D Scene (Rollout Video + Robot URDF):**
  - Reconstructed realistic tabletop & articulated cabinet drawer / open-world objects from the Dream2Flow rollout paired with the real robot manipulator URDF (e.g., Franka Panda / embodiment from the rollout video).
  - **Scroll-scrubbed timeline (`taskTime: 0.0 → 1.0`):**
    - `0.00 – 0.25` *(Flow Prediction)*: Sparse 3D object flow trajectories (from Dream2Flow) bloom outward from the drawer handle/object while subtle CHORD dynamic object trajectories trace 3D motion curves.
    - `0.25 – 0.50` *(Approach & Grasp)*: Realistic URDF robot tracks the initial flow origin and closes its gripper onto the handle.
    - `0.50 – 0.85` *(Flow-Guided Execution)*: Arm pulls the articulated drawer open along the 3D object flow field while secondary scene objects advance along choreographed paths.
    - `0.85 – 1.00` *(Completion Hold)*: Drawer settles open with softly fading residual flow trails.
  - **Per-paper focus toggle:** Selecting *Dream2Flow* emphasizes the 3D point-flow field & gripper tracking; selecting *CHORD* emphasizes the multi-object dynamic scene choreography splines.

### Cluster 02 — Cross-Embodiment Transfer of Robot Policies
- **Kicker:** `02 / ZERO-SHOT POLICY TRANSFER ACROSS ROBOTS & VIEWS`
- **Accent Palette:** Sky Blue (`#38bdf8`) + Holographic Violet (`#a78bfa`)
- **Publications (2):** *(BOMP intentionally omitted)*
  1. **RoVi-Aug** *(CoRL 2024 · Oral, Top 4.3%)* — Robot and Viewpoint Augmentation for Cross-Embodiment Robot Learning
  2. **Mirage** *(RSS 2024)* — Cross-Embodiment Zero-Shot Policy Transfer with Cross-Painting
- **Realistic 3D Scene (Rollout Video + Dual Co-Registered Robot URDFs):**
  - Realistic reconstructed tabletop manipulation scene (cup / toy / drawer task from the RoVi-Aug & Mirage rollouts) with **two real robot URDFs co-registered to the same end-effector rollout** (e.g., Franka Panda & UR5 / WidowX / alternate gripper), plus a translucent orbiting camera viewpoint frustum.
  - **Scroll-scrubbed timeline (`taskTime: 0.0 → 1.0`):**
    - `0.00 – 0.30` *(Source Embodiment Rollout)*: Robot A executes the opening approach and grasp trajectory from the rollout video.
    - `0.30 – 0.65` *(Mirage Cross-Painting Sweep)*: A luminous vertical scan plane sweeps across the robot (implemented via a cheap GPU world-space `clippingPlane` on Robot A & inverted plane on Robot B!), seamlessly transitioning Robot A into Robot B mid-motion while keeping the end-effector locked to the exact task trajectory.
    - `0.65 – 0.90` *(RoVi-Aug Viewpoint Augmentation)*: A translucent camera frustum orbits cleanly to a novel viewpoint while Robot B completes the object manipulation.
    - `0.90 – 1.00` *(Invariant Transfer Hold)*: Brief ghosted wireframe overlay aligns both embodiments on the completed goal pose.
  - **Per-paper focus toggle:** Selecting *RoVi-Aug* spotlights the orbiting multi-view camera frustums & embodiment swap; selecting *Mirage* intensifies the cross-painting wipe plane & gripper substitution.

### Cluster 03 — Interactive Imitation Learning
- **Kicker:** `03 / HUMAN-IN-THE-LOOP AT DEPLOYMENT & SCALE`
- **Accent Palette:** Cyan (`#64d8ff`) + Intervention Amber (`#fbbf24`) → Autonomous Teal (`#5eead4`)
- **Publications (2):**
  1. **I3L** *(arXiv 2026 · Best Presentation Award, Learn@Deploy @ CoRL 2026)* — Iterative Interactive Imitation Learning for Whole-Body Mobile Manipulation
  2. **Fleet-DAgger** *(CoRL 2022 · Oral, Top 6.5%)* — Interactive Robot Fleet Learning with Scalable Human Supervision
- **Realistic 3D Scene (Rollout Video + Whole-Body Mobile Manipulator URDF + Instanced Fleet):**
  - Realistic wheeled whole-body mobile manipulator URDF positioned at a reconstructed kitchen counter from the I3L rollout, framed against a clean background semicircle of 4–6 simplified instanced fleet robot arms (`THREE.InstancedMesh` = 1 draw call) representing Fleet-DAgger.
  - **Scroll-scrubbed timeline (`taskTime: 0.0 → 1.0`):**
    - `0.00 – 0.25` *(Autonomous Rollout & Drift)*: Mobile base rolls up to the kitchen counter and begins reaching; a subtle wrist uncertainty halo glows amber (mirroring a background fleet arm requesting supervision).
    - `0.25 – 0.50` *(Interactive Intervention)*: A glowing human-correction trajectory arc snaps in, adjusting both mobile base stance and whole-body upper-limb reach cleanly around the counter.
    - `0.50 – 0.85` *(Corrected Whole-Body Execution)*: Coordinated base + torso + dual-arm motion grasps and places the object smoothly on the counter.
    - `0.85 – 1.00` *(Scaled Autonomy)*: Intervention resolves to teal; background fleet arms transition from amber supervision alerts to synchronized teal execution.
  - **Per-paper focus toggle:** Selecting *I3L* centers lighting on the whole-body mobile manipulator & kitchen counter; selecting *Fleet-DAgger* illuminates supervisor routing arcs to the background fleet.

### Cluster 04 — Surgical Robotics
- **Kicker:** `04 / SUB-MILLIMETER AUGMENTED DEXTERITY`
- **Accent Palette:** Surgical Teal (`#5eead4`) + Vessel Coral (`#fb7185`)
- **Publications (3):** *(Digital Twin, Trimodal, and RAVSI intentionally omitted)*
  1. **STITCH** *(ISMR 2024 · Best Paper Finalist)* — Augmented Dexterity for Suture Throws Including Thread Coordination and Handoffs
  2. **ORBIT-Surgical** *(ICRA 2024)* — An Open-Simulation Framework for Learning Surgical Augmented Dexterity
  3. **Automating Vascular Shunt Insertion (AVSI)** *(ICRA 2023)* — Grasp Planning & Autonomous Shunt Insertion on the dVRK Surgical Robot
- **Realistic 3D Scene (Rollout Video / ORBIT-Surgical Sim + Dual dVRK PSM URDFs):**
  - Realistic dual dVRK Patient Side Manipulator (PSM1 & PSM2) URDF instruments with brushed-metal EndoWrist tips positioned over a clean, reconstructed surgical training phantom (tissue pad with numbered suture markers, translucent vascular vessel phantom, curved needle, and dynamic suture thread spline).
  - **Scroll-scrubbed timeline (`taskTime: 0.0 → 1.0`):**
    - `0.00 – 0.25` *(Sim Grid & Target Lock)*: Subtle ORBIT-Surgical simulation coordinate frame fades under the phantom as PSM1 aligns the curved suture needle / shunt with the illuminated entry target.
    - `0.25 – 0.55` *(Precision Throw / Insertion)*: PSM1 drives the needle through the tissue entry/exit points (with synchronized AVSI vessel alignment axis highlight) while PSM2 moves cleanly into catch alignment.
    - `0.55 – 0.85` *(Bimanual Handoff & Thread Pull)*: PSM2 grasps the emerging needle tip and coordinates the curved suture spline cleanly across the tissue without tangling.
    - `0.85 – 1.00` *(Dexterity Lock)*: Both instruments settle into completion posture with crisp surgical teal highlight.
  - **Per-paper focus toggle:** Selecting *STITCH* highlights the curved needle throw, handoff, and thread spline; selecting *ORBIT-Surgical* overlays the subtle simulation bounding grid; selecting *AVSI* highlights the vascular vessel grasp & insertion axis.

---

## 5. Visual Layout, 3D World Topology & Scroll Choreography Sketches

### 5.1 Viewport Layout Wireframes (Desktop & Mobile)

#### Desktop (`>= 960px`)
```text
┌───────────────────────────────────────────────────────────────────────────┐
│ [← Standard View]        KARTHIK DHARMARAJAN · 3D RESEARCH      [?][◐][⏸]│
├──────────────────────────────────────────────┬────────────────────────────┤
│                                              │ ┌────────────────────────┐ │
│                                              │ │ 01 / VIDEO GEN TO 3D   │ │
│          FULL-VIEWPORT WEBGL CANVAS          │ │ Open-World Robot       │ │
│          (left 62% framed visual focus)      │ │ Manipulation with      │ │
│                                              │ │ Video Generation Models│ │
│               ╱╲  3D object flow             │ │                        │ │
│              ╱  ╲   ╭───────╮                │ │ Turning video priors   │ │
│            [URDF]───│Drawer │                │ │ into 3D object flow &  │ │
│            ═════════╧═══════╧═══             │ │ open-world execution.  │ │
│            (lit circular pad)                │ │                        │ │
│                                              │ │ ── FEATURED PAPERS ─── │ │
│                                              │ │ ▸ Dream2Flow (ICRA 26) │ │
│                                              │ │   [Paper][Website][Code]│ │
│                                              │ │ ▸ CHORD (CVPR 26)      │ │
│   ┌──────────────────────────────────────┐   │ │   [Paper][Website][Code]│ │
│   │ TASK TIME  t = 0.64  [▶] ══════●───  │   │ │                        │ │
│   │ Phase: Flow-guided drawer pull       │   │ │ All 15 papers →        │ │
│   └──────────────────────────────────────┘   │ └────────────────────────┘ │
├──────────────────────────────────────────────┴────────────────────────────┤
│ ● 01 Open-World ─── ○ 02 Cross-Embodiment ─── ○ 03 Interactive ─── ○ 04 Surgical │
└───────────────────────────────────────────────────────────────────────────┘
```

#### Mobile / Narrow Tablet (`< 960px`)
- Fixes the `992px` drawer clipping and overlapping bottom buttons observed on `tml.stanford.edu`:
  - Top **55–60% viewport**: centered 3D diorama (lateral offset resets to `0`, FOV widens slightly).
  - Bottom **40–45% viewport**: clean **collapsible glassmorphic bottom sheet** with cluster title, compact `taskTime` progress bar, and expandable paper cards with safe-area bottom padding.

### 5.2 3D World Stage Topology (Top-Down S-Curve Lab Floor)

Arrange the **4 illuminated circular workbench pads** along a spacious open S-curve over a fading blueprint grid floor (`fog` softly reveals the next station in depth without visual clutter behind the current robot):

```text
                       TOP-DOWN 3D LAB FLOOR (X-Z PLANE)

                                      (04) Surgical Robotics
                                        [x: -10, z: -32]
                                               ▲
                                              ╱
               (03) Interactive Imitation ───┘
                 [x: +12, z: -22]
                       ▲
                        ╲
              (02) Cross-Embodiment Transfer
                [x: -10, z: -11]
                      ▲
                     ╱
        (01) Open-World Manipulation
          [x: +6, z: 0]
               ▲
               │  Entry camera settle (t = 0)
         [Camera Start]
          [x: 0, z: +10]
```

- **Framing offset:** On desktop, bias `cameraLookAt` slightly right of each pad's center so the realistic robot scene sits cleanly in the unobstructed left ~62% of the screen, never hidden behind the glassmorphic paper drawer.

### 5.3 Scroll-to-Camera & Scroll-to-Task-Time Choreography

Use a native scroll container (`height: ~620vh`, ~155vh per cluster) paired with a fixed 100vh WebGL canvas — **no wheel hijacking**, preserving native trackpad inertia, touch scrolling, scrollbar drag, and keyboard navigation (`PageDown`/`Space`).

```mermaid
flowchart LR
    Scroll["Native Scroll Offset (u_raw in 0..1)"] --> Damp["Exponential Damping (u_smooth)"]
    Damp --> Band["Locate Cluster i (1..4) & Local Progress s in 0..1"]
    Band --> PhaseA["s in 0.00..0.20: Camera Flies to Pad i, taskTime = 0"]
    Band --> PhaseB["s in 0.20..0.85: Subtle Camera Orbit, taskTime scrubs 0 -> 1"]
    Band --> PhaseC["s in 0.85..1.00: Completion Hold, Camera Departs to Pad i+1"]
    PhaseB --> Mixer["Evaluate Baked GLB AnimationMixer.setTime(taskTime * T)"]
    PhaseB --> Overlays["Update 3D Flow / Scan Plane / Halo Overlays"]
    PhaseB --> HUD["Update Telemetry Phase Label & Scrubber"]
```

- **Frame-rate independent damping:**
  `u_smooth += (u_raw - u_smooth) * (1 - Math.exp(-lambda * dt))` (`lambda ≈ 7–9`).
- **Dwell-and-Scrub piecewise mapping** inside each cluster's band `s ∈ [0, 1]`:
  - `s ∈ [0.00, 0.20]`: Camera glides along the Catmull-Rom spline into Pad `i`; `taskTime = 0.0`.
  - `s ∈ [0.20, 0.85]`: Camera slows to a gentle 8°–10° orbital parallax (comfortable to read); **`taskTime = smoothstep(0.20, 0.85, s)`** smoothly scrubs the baked robot rollout forward `0 → 1` (and rewinds when scrolling up).
  - `s ∈ [0.85, 1.00]`: Holds at `taskTime = 1.0` briefly, then lifts off to Pad `i+1`.
- **Hands-free Play / Chapter Jump:** Clicking `[▶]` in the bottom-left pill loops `taskTime` gently while parked (auto-pausing the instant the user scrolls again); clicking chapter dots `01–04` (or pressing keys `1`–`4`) smoothly scrolls to that cluster.

---

## 6. Realistic Video-to-3D + URDF Asset Pipeline (Guaranteed Smooth Scrolling)

This is the centerpiece engineering problem: making **realistic URDF + video-reconstructed rollout scenes** load quickly and scrub smoothly at **60–120 FPS** without jank.

### 6.1 Why Raw URDFs / Reconstructions Stall Browsers — And How We Avoid It

Raw robotics URDF meshes (`.stl`/`.dae`) and AI video-to-3D reconstructions routinely weigh **15–50 MB per scene** with 200k+ triangles, uncompressed 4K textures, and dozens of separate draw calls. Loading or running IK/physics over those at runtime causes severe scroll stutter.

**Solution: Bake everything offline into a strict, web-optimized runtime contract.** Zero URDF XML parsing, zero physics, and zero IK solvers run in the browser.

```mermaid
flowchart TD
    V["Rollout Videos (Dream2Flow, RoVi-Aug/Mirage, I3L, STITCH/AVSI)"] --> R["Offline Reconstruction & Motion Extraction (Astra / Real2Sim / Blender / Sim Logs)"]
    U["Robot URDFs (Franka, UR5/WidowX, Mobile Manipulator, dVRK PSMs)"] --> R
    R --> B["Offline Blender / Python Bake Script (scripts/optimize-cluster-glb.py)"]
    B --> O1["Mesh Decimation (<= 35k tris) + Static Prop Merge"]
    B --> O2["Baked Normalized AnimationClip (task_rollout, 30-60 keyframes)"]
    B --> O3["Texture Resize (<= 1024px) + WebP/KTX2 + Baked AO"]
    B --> O4["Meshopt / Draco Compression (<= 1.5 MB .glb)"]
    O1 & O2 & O3 & O4 --> Out["research-3d/assets/clusters/<id>/scene.glb + poster.webp + extras.json"]
```

### 6.2 Strict Per-Cluster Asset Budget & Runtime Contract

Each cluster drops into `research-3d/assets/clusters/<id>/` with three clean files:

| File | Purpose | Hard Performance Budget |
| --- | --- | --- |
| `scene.glb` | Realistic URDF robot(s) + reconstructed tabletop/props + baked `task_rollout` animation track | **`<= 1.5 MB`** compressed (**Meshopt** preferred over Draco for `< 10ms` decode latency; Draco acceptable if smaller), **`<= 35,000` triangles**, **`<= 30` draw calls** |
| `poster.webp` | Clean 16:9 render from the cluster's resting camera pose | **`<= 80 KB`** — instant visual placeholder & non-WebGL / reduced-motion fallback |
| `extras.json` | Optional lightweight scientific overlay tracks (Dream2Flow 3D point flow vectors, CHORD paths, RoVi-Aug frustum poses, I3L intervention window, STITCH needle/thread spline) | **`<= 60 KB`** gzipped — rendered with GPU `InstancedMesh` / `BufferGeometry` lines |

Additional offline baking rules that keep realistic scenes fast:
- **Textures:** Cap at `512×512`–`1024×1024`, pack `Occlusion/Roughness/Metallic` into one map, compress as **WebP** or **KTX2/Basis Universal** (KTX2 uploads directly to GPU VRAM without main-thread JPEG/PNG decode spikes!).
- **Materials & Lighting:** Use one shared lightweight studio/lab IBL environment (`PMREMGenerator` + `RoomEnvironment`) so anodized aluminum joints, white ceramic robot links, and stainless dVRK wrists look genuinely realistic with **zero expensive real-time shadow maps** (use baked AO + a single soft radial contact-shadow quad under each pad!).
- **Cross-Embodiment Morph (Cluster 02):** Include both URDF robot hierarchies inside `cross-embodiment/scene.glb` animated in lockstep along the same end-effector rollout, and toggle visibility seamlessly with a single shared `THREE.Plane` clipping shader sweep (`renderer.localClippingEnabled = true`) — zero vertex morph overhead!
- **Instanced Fleet (Cluster 03):** Render the 4–6 background Fleet-DAgger arms with `THREE.InstancedMesh` (1 draw call total) instead of duplicating full URDF subgraphs.

### 6.3 Runtime Smooth-Scrolling Engineering

1. **Progressive Streaming (Never Block on All 4 Clusters):**
   - On entering `/research-3d/`, immediately load **Cluster 01** (`~1.0–1.5 MB` + `170 KB` Three.js) so the interactive stage opens in **`< 1.2s`** (with `poster.webp` visible instantly during the brief decode).
   - Stream Clusters `02 → 03 → 04` sequentially in the background using idle slices + Web Worker Meshopt/Draco decoding.
2. **Eliminate Mid-Scroll Shader Stutter:**
   - As each cluster `.glb` finishes decoding in the background, pre-compile its shaders off-critical-path via `await renderer.compileAsync(clusterGroup, camera)` *before* the user scrolls to it!
3. **Zero-Allocation Frame Loop & Active-Window Culling:**
   - Calling `mixer.setTime(taskTime * clipDuration)` on a baked `AnimationClip` costs **`< 0.15 ms`** per frame and works identically scrolling forward or backward.
   - Only evaluate mixers and particle overlays for clusters within `|i - activeCluster| <= 1`; freeze offscreen clusters.
   - Cap `devicePixelRatio` (`Math.min(dpr, 2)` desktop, `1.5` mobile) and pause `requestAnimationFrame` automatically when `document.hidden` is true or scroll has settled and `[▶]` auto-play is off.
4. **Preventing TML's Network Churn:**
   - Paper cards inside the right drawer show crisp text, venue/award tags, links, and lightweight poster thumbnails — MP4 rollout clips only attach/play if a user explicitly clicks "Watch real video" on a card, and pause cleanly on cluster switch.

### 6.4 Plug-and-Play Proxy Strategy (Don't Block Code on Final Assets)

Because every cluster consumes the exact same **`scene.glb` + `extras.json` + `poster.webp`** contract, we can build and verify the entire interactive site (**M0–M1**) immediately using tiny temporary placeholder `.glb` rigs, then swap in Astra/Real2Sim-generated realistic `.glb` scenes one cluster at a time with **zero frontend code rewrites**!

### 6.5 Starter Inputs Needed for Realistic Asset Generation (Phase M2)

When ready to generate the realistic `.glb` scenes with Astra / Blender / Real2Sim, we will only need:
1. **4 short rollout reference clips** (5–15s each — can start directly from existing `assets/dream2flow.mp4`, `assets/rovi.mp4`, `assets/i3l.mp4`, `assets/STITCH.gif` / `assets/ORBIT.gif`, plus higher-res raw rollout clips if available).
2. **Robot URDF sources** (standard public URDFs exist for Franka Panda, UR5/WidowX, and dVRK PSM; plus whichever mobile manipulator URDF is used in I3L).
3. Optional raw trajectory dumps (joint angles / 3D object flow `.npz`/`.json`) if readily available — otherwise Astra / inverse-graphics fitting from the rollout videos can synthesize clean keyframed joint trajectories matching the videos!

---

## 7. Proposed Repository Layout & Checks

```text
index.html                              # Minimal edit: quiet "◈ 3D Tour" in nav + "List | ◈ 3D Tour" in #publications
styles.css                              # Minimal edit: ~30 lines for view switch & subtle nav pill
scripts/check-site.py                   # Extended: check /research-3d/ links, valid paper subset, and 0 3D leaks in index.html
scripts/optimize-cluster-glb.py         # Offline authoring helper (optional, never served to browser)

research-3d/
├── index.html                          # Dedicated interactive 3D showcase page
├── interactive.css                     # Full-viewport stage, HUD, glass drawer, mobile bottom sheet
├── clusters-data.js                    # Declarative 4-cluster / 9-paper manifest + camera waypoints
├── main.js                             # Bootstrap, WebGL check, native scroll loop, reduced-motion controller
├── camera-rig.js                       # Catmull-Rom spline, dwell-and-scrub taskTime mapper, desktop/mobile framing
├── scene-stage.js                      # Shared Three.js renderer, blueprint floor, studio PMREM IBL, pad pedestals
├── cluster-loader.js                   # Progressive GLB loader (Meshopt/Draco worker + compileAsync pre-warm)
├── overlays.js                         # Lightweight GPU overlays (Dream2Flow flow, Mirage clip plane, I3L halo, STITCH spline)
├── ui-overlay.js                       # Glassmorphic cluster drawer, paper focus toggles, telemetry scrubber, chapter rail
├── assets/
│   └── clusters/
│       ├── open-world/                 # scene.glb, poster.webp, extras.json
│       ├── cross-embodiment/           # scene.glb, poster.webp, extras.json
│       ├── interactive-learning/       # scene.glb, poster.webp, extras.json
│       └── surgical/                   # scene.glb, poster.webp, extras.json
└── vendor/
    └── three/                          # Self-hosted ES modules (offline-capable, no CDN fragility)
        ├── three.module.min.js         # ~165 KB gzipped
        ├── GLTFLoader.js
        ├── meshopt_decoder.module.js   # Ultra-fast mesh decompression
        └── draco/                      # Optional fallback if Draco-compressed GLBs are used
```

### Offline Validation Additions (`scripts/check-site.py`)
1. **Zero-leak invariant on `/`:** Assert `index.html` contains zero `<script>` or `<link>` tags referencing `three`, `research-3d/*.js`, or `.glb` assets.
2. **Valid paper subset invariant:** Assert every one of the 9 papers in `research-3d/clusters-data.js` exists in `index.html` with matching links (so the curated subset never goes stale).
3. **Asset & link budget check:** Verify `/research-3d/index.html` local links resolve, every cluster has `poster.webp` + `scene.glb`, and warn if any `scene.glb` exceeds the `1.5 MB` smooth-scroll budget.

### Accessibility & Fallback Checklist
- **`prefers-reduced-motion: reduce`:** Disables scroll-driven camera swoops and ambient orbit; presents discrete `← Prev Cluster` / `Next Cluster →` buttons plus a manual `Task Time (0–100%)` slider.
- **Keyboard navigation:** `1`–`4` jump directly to clusters, `←`/`→` scrub or step, `Space` toggles `[▶]` play/pause, `Tab` traverses drawer paper links cleanly.
- **WebGL-unavailable / context-lost fallback:** Renders the 4 curated clusters as clean dark-theme cards using each cluster's `poster.webp` render and links back to `/#publications`.

---

## 8. Phased Implementation Roadmap

| Milestone | Scope | Verification Gate |
| --- | --- | --- |
| **M0 — Triggers, Route & Guardrails** | Add opt-in triggers on `index.html` (top nav + `#publications`), scaffold `/research-3d/index.html`, create `clusters-data.js` (4 clusters / 9 papers), vendor self-hosted Three.js + `GLTFLoader` + `meshopt_decoder`, extend `scripts/check-site.py`. | `/` cold load has `0 B` of 3D assets; `check-site.py` passes; clicking either trigger enters `/research-3d/` and `← Standard View` returns cleanly to `/#publications`. |
| **M1 — Camera Spline, Dwell-and-Scrub Engine & UI Shell** | Build blueprint grid floor, 4 lit workbench pads along S-curve, damped native-scroll Catmull-Rom camera, dwell-and-scrub `taskTime` mapper, `cluster-loader.js` (`compileAsync`), desktop glass drawer, mobile bottom sheet, and `prefers-reduced-motion` stepper using lightweight proxy `.glb` scenes. | Locked 60fps scroll through all 4 stations; zero clipping at `390px`, `768px`, `992px`, `1440px`; keyboard & reduced-motion modes verified. |
| **M2 — Realistic URDF + Rollout-Video `.glb` Asset Pipeline** | Build/document offline optimization script (`optimize-cluster-glb.py`) and generate realistic decimated Meshopt `.glb` scenes + baked `task_rollout` animations + `poster.webp` from Karthik's rollout videos & URDFs (via Astra / Real2Sim / Blender), starting with **Cluster 01 (Dream2Flow)** as the golden reference, then Clusters **02, 03, 04**. | Every `scene.glb` `<= 1.5 MB`, `<= 35k` tris; Cluster 01 loads in `< 1.2s`; Clusters 02–04 pre-warm in background with zero mid-scroll frame drops. |
| **M3 — Scientific Overlays, Paper Focus & Polish** | Layer crisp GPU overlays (`overlays.js`: Dream2Flow 3D flow particles, Mirage clipping scan plane + RoVi-Aug frustum, I3L intervention halo + instanced Fleet-DAgger arms, STITCH thread spline / ORBIT grid / AVSI vessel axis), wire per-paper hover/click highlight toggles, `[▶]` auto-play pill, and WebGL fallback. | Smooth 60fps forward & backward scrubbing across all 4 clusters; zero console errors; zero aborted media network churn; clean GPU disposal on exit. |
