# Interactive 3D Research Showcase — Architecture & Implementation Plan

> **Branch:** `exp/interactive-research-3d`  
> **Status:** Planning / Architecture Proposal (no production code changes yet)  
> **Inspiration:** [The Movement Lab @ Stanford (`tml.stanford.edu`)](https://tml.stanford.edu/) — adapted to Karthik Dharmarajan's static personal website, robotics research portfolio, and fast-first loading requirement.

---

## 1. Executive Summary & Core Constraints

### Vision
Create an opt-in, scroll-driven 3D interactive tour of Karthik's research portfolio. A full-viewport 3D robotics laboratory stage runs in the background while scrolling smoothly advances **two coupled timelines**:

1. **Macro Virtual Camera:** Glides along a continuous 3D spline from one thematic research cluster diorama to the next.
2. **Micro Robot Task Execution (`taskTime ∈ [0, 1]`):** While the camera dwells on a cluster, continuing to scroll deterministically advances the 3D robot visualization through its signature task (e.g., following 3D object flow to open a drawer, whole-body mobile manipulation with human correction, cross-embodiment bin picking, dual-arm surgical needle handoff, cloud-planned execution) — and scrolling back smoothly rewinds time.

### Hard Requirements
- **Fast, informative default on every load:** Loading `/` (`index.html`) must **always** render the existing lightweight, semantic static homepage immediately. Zero 3D libraries, shaders, meshes, or trajectory payloads may be requested, parsed, or initialized on default load.
- **No sticky auto-boot into 3D:** Returning to or refreshing `/` never redirects to or auto-opens 3D mode (no `localStorage` persistence that overrides default load).
- **Zero framework regression:** Stay aligned with [`Agents.md`](./Agents.md) — pure static files hosted directly on GitHub Pages (`.nojekyll`, previewable via `python3 -m http.server`), with **no React, CRA, Redux, MUI, or Node build pipeline** required for the runtime site.
- **Single source of truth for publications:** Every publication on `index.html` stays accounted for and verified by `scripts/check-site.py`.

---

## 2. Inspiration Analysis: What to Borrow vs. Change from `tml.stanford.edu`

Inspecting `https://tml.stanford.edu/` reveals a strong conceptual model alongside several trade-offs we should intentionally invert or improve:

| Dimension | `tml.stanford.edu` | Our Plan (`kdharmarajan.com`) |
| --- | --- | --- |
| **Default Entry** | Heavy 3D stage loads first (~50 initial requests behind a progress bar), with an opt-out `⚡ Lite Mode` button. | **Inverted:** Fast, informative static HTML loads first (`0 B` of 3D overhead). Interactive 3D is strictly **opt-in**. |
| **Scroll Coupling** | Scroll drives a damped camera around a circular plinth (`4100vh`) while character clips mostly loop autonomously. | **Dwell-and-Scrub:** Scroll both moves the virtual camera *between* clusters and scrubs each robot's **task execution time `t = 0 → 1`** forward/backward inside each cluster. |
| **Tech Stack** | React + React Three Fiber + Drei (`ScrollControls`, `<Html>`) + 37 `.gltf/.bin/.glb/.obj` files. | **Vanilla ES Modules + self-hosted Three.js** (`~170 KB` gz) + compact procedural/URDF rigs + JSON joint trajectories. Zero build step, offline-capable. |
| **Visual Language** | Stanford crimson (`#af1414`), extruded 3D hero typography, obsidian dark room. | **Matches existing `styles.css` dark tokens:** deep slate (`#10151c`), blueprint grid, electric cyan (`#64d8ff`), surgical teal (`#5eead4`), generative violet (`#9b74ff`), `Inter` + monospace telemetry. |
| **UI & Edge Cases** | Right drawer clips on mid-widths (`~992px`), footer overlaps fixed buttons, rapid scroll triggers `ERR_ABORTED` on card videos, no `prefers-reduced-motion` rules. | Responsive right drawer (desktop) → collapsible bottom sheet (mobile/tablet), non-overlapping HUD safe zones, active-cluster-only media loading, full `prefers-reduced-motion` chapter-stepping mode. |

---

## 3. Where & How Interactive Mode Is Triggered (UX & Routing Sketch)

### 3.1 Trigger Placement on the Default Page (`index.html`)

Keep the above-the-fold hero (`About`), links, portrait, and `News` timeline 100% calm and uncluttered. Place the **primary trigger** directly in the `Publications` section header, paired with an optional subtle exit-safe entry in the sticky navigation if desired:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Karthik Dharmarajan        About   News   Publications            [◐]   │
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

- **Why the `#publications .section-heading` segmented control (`List` | `◈ 3D Tour`) works best:**
  - Directly contextualizes the 3D view as an interactive lens on the *Research / Publications* section.
  - Adds **< 300 bytes of HTML/CSS** to `index.html` and **zero JavaScript** until clicked.
  - Preserves instant scannability for advisors, collaborators, and recruiters looking for papers/CV.
  - Optional: If top-of-page discoverability is wanted later, a muted `3D Lab` link can sit next to `Publications` in `.section-nav-links`, styled quietly so it never competes with core links.

### 3.2 Routing Architecture: Dedicated Static Route vs. Lazy In-Page Overlay

| Criterion | Option A: Dedicated Route `/research-3d/` *(Recommended)* | Option B: Lazy Fullscreen Overlay on `index.html` |
| --- | --- | --- |
| **Bytes added to `/` initial load** | **0 B** of JS/WebGL/3D CSS (just an `<a>` link in `#publications`). | **~1 KB** loader stub; Three.js loaded via `import()` only on click. |
| **Guarantee that `/` reloads fast** | **100% structural guarantee** — `/` is never modified by 3D state. | Guaranteed only if state is never persisted in `localStorage` or URL hash. |
| **GPU memory teardown on exit** | **Automatic & complete** when navigating back to `/#publications`. | Must manually dispose renderer, geometries, textures, listeners, scroll locks. |
| **Browser Back button & shareability** | Native `Back` returns to `/#publications`; `/research-3d/` can be shared directly while `/` stays fast. | Requires `history.pushState` plumbing; sharing a direct 3D link complicates the "/" fast-load invariant. |
| **Repo consistency** | Matches existing static sub-route convention (`/blog/index.html`) and `scripts/check-site.py`. | Couples interactive state with `index.html` DOM and print/reduced-motion styles. |
| **Transition polish** | Smooth cross-fade via CSS View Transitions API (`@view-transition { navigation: auto; }`) where supported, instant navigation elsewhere. | Custom CSS curtain transition without document reload. |

**Recommendation:** Use **Option A — Dedicated static route at `/research-3d/index.html`**, linked from `#publications .section-heading` via `<a href="/research-3d/">`. Exit links (`← Standard View`) return to `/#publications`. Even if someone opens `/research-3d/` directly, any visit to `kdharmarajan.com/` still always loads the fast default site.

---

## 4. Research Clustering & Scroll-Driven 3D Robot Task Vignettes

All **15 publications** currently in `index.html` map cleanly into **5 thematic clusters**. Each cluster gets its own lit 3D workbench diorama on the virtual lab stage, with a signature robot task whose execution time `taskTime ∈ [0, 1]` advances as the user scrolls through that cluster's dwell band.

> **Clustering Flexibility:** Cluster assignments will live in a single data file (`research-3d/clusters-data.js`), so merging into 4 clusters (e.g., grouping *Digital Twin* with *Cloud & Telesurgery*) or splitting *Surgical* into *Autonomous Dexterity* vs. *Remote Telesurgery* requires only a declarative edit.

### Cluster 01 — Open-World Generative Manipulation & 4D Dynamics
- **Kicker:** `01 / GENERATIVE WORLD TO ACTION`
- **Accent Palette:** Electric Cyan (`#64d8ff`) + Violet Flow Trails (`#9b74ff`)
- **Publications (2):**
  1. **Dream2Flow** *(ICRA 2026 · Best Paper Award, SRRA Workshop)* — Bridging Video Generation and Open-World Manipulation with 3D Object Flow
  2. **CHORD** *(CVPR 2026)* — Choreographing a World of Dynamic Objects
- **3D Robot Task Visualization (`taskTime: 0.0 → 1.0`):**
  - **Scene:** Stylized tabletop manipulation station with an articulated cabinet drawer, tabletop objects, and a 7-DOF manipulator arm (Franka-style silhouette).
  - **`t = 0.00 – 0.25` (Dream / Flow Generation):** Sparse colored 3D particle trajectories ("object flow vectors" from Dream2Flow) bloom outward from the drawer handle and tabletop items; dynamic secondary objects trace faint choreographed CHORD spline ribbons in space.
  - **`t = 0.25 – 0.50` (Alignment & Grasp):** Robot end-effector tracks the initial flow origin, smoothly moving through pre-grasp into contact with the drawer handle as gripper fingers close.
  - **`t = 0.50 – 0.85` (Flow-Guided Execution):** Pulling motion advances along the glowing 3D flow field; the drawer glides open in sync while CHORD dynamic scene objects execute coordinated arcs across the table.
  - **`t = 0.85 – 1.00` (Completion Hold):** Drawer settles open; flow particles softly fade into clean cyan residual trails.
- **Per-Paper Highlight Focus:** Selecting *Dream2Flow* intensifies the 3D point-flow field and robot gripper tracking; selecting *CHORD* spotlights the multi-object dynamic choreography splines.

### Cluster 02 — Interactive & Whole-Body Imitation Learning
- **Kicker:** `02 / HUMAN-IN-THE-LOOP AT DEPLOYMENT & SCALE`
- **Accent Palette:** Cyan (`#64d8ff`) + Intervention Amber (`#fbbf24`) → Autonomous Teal (`#5eead4`)
- **Publications (2):**
  1. **I3L** *(arXiv 2026 · Best Presentation Award, Learn@Deploy @ CoRL 2026)* — Iterative Interactive Imitation Learning for Whole-Body Mobile Manipulation
  2. **Fleet-DAgger** *(CoRL 2022 · Oral, Top 6.5%)* — Interactive Robot Fleet Learning with Scalable Human Supervision
- **3D Robot Task Visualization (`taskTime: 0.0 → 1.0`):**
  - **Scene:** Foreground wheeled whole-body mobile manipulator (mobile base + elevating torso + dual arms, I3L) beside a kitchen counter; in the background semicircle stand 4–6 simplified silhouette fleet arms on workcells (Fleet-DAgger).
  - **`t = 0.00 – 0.25` (Deployment Rollout):** Mobile base rolls smoothly toward the counter while arms begin reaching; a slight trajectory drift triggers an amber uncertainty ring around the wrist (and simultaneously highlights one stalled background fleet robot).
  - **`t = 0.25 – 0.50` (Interactive Correction):** A glowing human-supervisor guidance arc snaps in from above, redirecting both the mobile base stance and dual-arm reach pose cleanly around the counter edge.
  - **`t = 0.50 – 0.85` (Whole-Body Execution):** Coordinated base translation + torso lift + bimanual placement sets the target object cleanly on the counter.
  - **`t = 0.85 – 1.00` (Iterative Improvement):** Uncertainty ring turns teal; background fleet arms transition from amber "requesting supervision" to synchronized teal autonomous loops.
- **Per-Paper Highlight Focus:** Selecting *I3L* centers lighting on the whole-body mobile manipulator & counter; selecting *Fleet-DAgger* illuminates the supervisor routing lines connecting the background fleet ring.

### Cluster 03 — Cross-Embodiment Transfer & Motion Planning
- **Kicker:** `03 / ONE POLICY ACROSS ROBOTS, VIEWS & TIGHT SPACES`
- **Accent Palette:** Sky Blue (`#38bdf8`) + Holographic Violet (`#a78bfa`)
- **Publications (3):**
  1. **RoVi-Aug** *(CoRL 2024 · Oral, Top 4.3%)* — Robot and Viewpoint Augmentation for Cross-Embodiment Robot Learning
  2. **Mirage** *(RSS 2024)* — Cross-Embodiment Zero-Shot Policy Transfer with Cross-Painting
  3. **BOMP** *(IROS 2024)* — Bin-Optimized Motion Planning
- **3D Robot Task Visualization (`taskTime: 0.0 → 1.0`):**
  - **Scene:** Industrial storage bin with translucent obstacle walls and target objects inside (BOMP), a manipulator arm executing a tight reach, and an orbiting wireframe camera frustum (RoVi-Aug).
  - **`t = 0.00 – 0.25` (Bin-Optimized Path):** A glowing BOMP collision-free trajectory tube snakes cleanly over the bin rim and between internal obstacle volumes.
  - **`t = 0.25 – 0.65` (Cross-Embodiment Sweep):** As the arm descends along the spline to pick a target object, a vertical glowing Mirage "cross-painting" scan plane sweeps across the robot links — seamlessly cross-fading/clipping Embodiment A (sleek 7-DOF arm) into Embodiment B (distinct 6-DOF arm + different gripper geometry) mid-motion while preserving exact end-effector trajectory!
  - **`t = 0.65 – 0.90` (Viewpoint Augmentation):** The translucent camera frustum orbits smoothly to a novel viewpoint while the new embodiment lifts the object cleanly out of the bin without rim collision.
  - **`t = 0.90 – 1.00` (Zero-Shot Transfer Complete):** Both robot silhouettes briefly align in wireframe/solid overlay to show invariant task completion.
- **Per-Paper Highlight Focus:** *BOMP* highlights the bin clearance volume & collision-free trajectory tube; *Mirage* emphasizes the cross-painting sweep plane; *RoVi-Aug* accentuates the orbiting viewpoint frustums.

### Cluster 04 — Surgical Robotics & Augmented Dexterity
- **Kicker:** `04 / SUB-MILLIMETER PRECISION IN SIM & REALITY`
- **Accent Palette:** Surgical Teal (`#5eead4`) + Warm Coral/Vessel Accent (`#f472b6` / `#fb7185`)
- **Publications (6):**
  1. **STITCH** *(ISMR 2024 · Best Paper Finalist)* — Augmented Dexterity for Suture Throws Including Thread Coordination and Handoffs
  2. **ORBIT-Surgical** *(ICRA 2024)* — An Open-Simulation Framework for Learning Surgical Augmented Dexterity
  3. **RAVSI** *(JMRR)* — Robot-Assisted Vascular Shunt Insertion with the dVRK Surgical Robot
  4. **Automating Vascular Shunt Insertion** *(ICRA 2023)* — Grasp Planning & Autonomous Shunt Insertion on dVRK
  5. **Trimodal Framework** *(ISMR 2023)* — Local, Remote, or Autonomous Supervision for Shunt Insertion
  6. **Digital Twin Framework** *(CASE 2022)* — Telesurgery under Varying Network Quality of Service
- **3D Robot Task Visualization (`taskTime: 0.0 → 1.0`):**
  - **Scene:** Dual slender articulated dVRK surgical instrument arms (PSM1 & PSM2) converging over a clean translucent phantom vessel + tissue pad, accompanied by a ghosted cyan-wireframe **Digital Twin / ORBIT-Sim** instrument silhouette slightly leading the physical instruments.
  - **`t = 0.00 – 0.25` (Sim Preview & Target Lock):** Numbered suture entry/exit markers glow on the tissue/vessel phantom; the wireframe digital twin previews the curved needle approach.
  - **`t = 0.25 – 0.55` (Needle Throw / Insertion):** Left instrument rotates a curved suture needle (with dynamic spline thread) cleanly through the phantom entry/exit points while the right instrument moves into catch alignment.
  - **`t = 0.55 – 0.85` (Bimanual Handoff & Thread Coordination):** Right instrument grasps the emerging needle tip, pulls the suture spline taut across the tissue without tangling, and hands off back to position.
  - **`t = 0.85 – 1.00` (Twin Convergence):** Physical instruments and wireframe digital twin converge onto the exact final pose, signaling completed throw / shunt stabilization.
- **Per-Paper Highlight Focus:** *STITCH* highlights the curved needle & thread spline; *ORBIT-Surgical* overlays a subtle simulation physics grid & bounding colliders; *AVSI / RAVSI / Trimodal* highlights the translucent vascular vessel alignment ring; *Digital Twin* emphasizes the predictive ghost silhouette & latency offset indicator.

### Cluster 05 — Cloud & Fog Robotics Systems
- **Kicker:** `05 / SCALING ROBOT COMPUTE ACROSS THE NETWORK`
- **Accent Palette:** Electric Cyan (`#64d8ff`) + Deep Indigo/Emerald Packet Arcs (`#34d399`)
- **Publications (2):**
  1. **FogROS2-SGC** *(IROS 2023)* — A ROS2 Cloud Robotics Platform for Secure Global Connectivity
  2. **FogROS2** *(ICRA 2023)* — An Adaptive Platform for Cloud and Fog Robotics Using ROS 2
- **3D Robot Task Visualization (`taskTime: 0.0 → 1.0`):**
  - **Scene:** Two separated edge robot pedestals (Lab A & Lab B on a subtle globe/grid arc) linked upward by luminous geodesic network tubes to a floating layered cloud compute cluster above.
  - **`t = 0.00 – 0.25` (Edge Perception Capture):** Lab A edge arm scans a tabletop scene; a compact sensor-point payload detaches as an encrypted packet pulse.
  - **`t = 0.25 – 0.50` (Secure Cloud Offload):** Packet pulses race along glowing spline arcs up to the cloud compute stack (with subtle shield/key glyph nodes representing FogROS2-SGC secure routing).
  - **`t = 0.50 – 0.70` (Remote Compute & Return):** Cloud layers light up sequentially (motion planning / grasp inference) and stream an optimized trajectory packet back down to both Lab A and Lab B.
  - **`t = 0.70 – 1.00` (Distributed Execution):** Both edge robot arms smoothly execute the returned motion plan in synchronized harmony.
- **Per-Paper Highlight Focus:** *FogROS2* highlights the vertical edge-to-cloud adaptive compute offload; *FogROS2-SGC* highlights the encrypted cross-lab global arc between Lab A and Lab B.

---

## 5. Visual Layout, 3D World Topology & Scroll Choreography Sketches

### 5.1 Viewport Layout Wireframes (Desktop & Mobile)

#### Desktop (`>= 960px`)
```text
┌───────────────────────────────────────────────────────────────────────────┐
│ [← Standard View]        KARTHIK DHARMARAJAN · 3D RESEARCH      [?][◐][⏸]│
├──────────────────────────────────────────────┬────────────────────────────┤
│                                              │ ┌────────────────────────┐ │
│                                              │ │ 01 / GENERATIVE WORLD  │ │
│          FULL-VIEWPORT WEBGL CANVAS          │ │ Open-World Generative  │ │
│          (left 62% framed visual focus)      │ │ Manipulation & 4D      │ │
│                                              │ │                        │ │
│               ╱╲  flow vectors               │ │ From video generation  │ │
│              ╱  ╲   ╭───────╮                │ │ to 3D object flow and  │ │
│             [Arm]───│Drawer │                │ │ choreographed worlds.  │ │
│            ═════════╧═══════╧═══             │ │                        │ │
│            (lit circular pad)                │ │ ── PAPERS (2) ──────── │ │
│                                              │ │ ▸ Dream2Flow (ICRA 26) │ │
│                                              │ │   [Paper][Website][Code]│ │
│                                              │ │ ▸ CHORD (CVPR 26)      │ │
│                                              │ │   [Paper][Website][Code]│ │
│   ┌──────────────────────────────────────┐   │ └────────────────────────┘ │
│   │ TASK TIME  t = 0.64  [▶] ══════●───  │   │                            │
│   │ Phase: Flow-guided drawer pull       │   │                            │
│   └──────────────────────────────────────┘   │                            │
├──────────────────────────────────────────────┴────────────────────────────┤
│   ● 01 Open-World  ─── ○ 02 Interactive ─── ○ 03 Cross-Emb ─── ○ 04 ...   │
└───────────────────────────────────────────────────────────────────────────┘
```

#### Mobile / Narrow Tablet (`< 960px`)
- Never clip the drawer horizontally (fixing the `992px` clipping seen on `tml.stanford.edu`).
- Top **55–60% viewport**: centered 3D diorama with camera `FOV` slightly widened and lookAt shifted slightly upward.
- Bottom **40–45% viewport**: compact **glassmorphic bottom sheet** showing cluster title, live task-phase bar, and horizontally swipeable or expandable paper cards, leaving clear bottom safe-area padding with no overlapping fixed buttons.

### 5.2 3D World Stage Topology (Top-Down Map)

Rather than packing stations tightly around a small closed circle (where background objects can visually collide behind foreground overlays), arrange the 5 illuminated circular workbench pads along a **sweeping open laboratory S-curve / arc** over an infinite fading blueprint grid floor (`fog` tuned so the next station is softly teased in the distance while the current station owns the frame):

```text
                       TOP-DOWN 3D LAB FLOOR (X-Z PLANE)

                                      (05) Cloud & Fog
                                        [x: +20, z: -42]
                                            ▲
                         (04) Surgical     ╱  camera spline
                           [x: -10, z: -32]
                                 ▲       ╱
                                 │     ╱
               (03) Cross-Emb ───┘   ╱
                 [x: +12, z: -22]
                       ▲
                        ╲
              (02) Interactive & Whole-Body
                [x: -10, z: -12]
                      ▲
                     ╱
        (01) Open-World Manipulation
          [x: +6, z: 0]
               ▲
               │  Entry camera settle (t = 0)
         [Camera Start]
          [x: 0, z: +10]
```

- **Camera framing trick:** Offset `cameraLookAt` slightly to the **right** of each diorama's world center on desktop (`+X` screen bias), which naturally places the 3D robot station into the clear **left ~60% of the screen** so the right-hand glassmorphic research drawer never obscures the robot! On mobile, smoothly reset that lateral offset to `0` and tilt upward slightly above the bottom sheet.

### 5.3 Scroll-to-Camera & Scroll-to-Task-Time Choreography

Use a tall **native browser scroll container** (`height: ~750vh`, ~150vh per cluster) paired with a `position: fixed` / `sticky` 100vh WebGL canvas. **Do not hijack wheel events** — native scrolling preserves trackpad inertia, touch gestures, keyboard `Space`/`PageDown`, and scrollbar dragging.

```mermaid
flowchart LR
    Scroll["Native Scroll Offset (u_raw in 0..1)"] --> Damp["Exponential Damping (u_smooth)"]
    Damp --> Band["Locate Cluster i & Local Progress s in 0..1"]
    Band --> PhaseA["s in 0.00..0.20: Camera Flies to Pad i, taskTime = 0"]
    Band --> PhaseB["s in 0.20..0.85: Subtle Camera Orbit, taskTime scrubs 0 -> 1"]
    Band --> PhaseC["s in 0.85..1.00: Completion Hold, Camera Departs to Pad i+1"]
    PhaseB --> Rig["Evaluate Kinematic Spline / AnimationMixer(taskTime)"]
    PhaseB --> HUD["Update Telemetry Phase Label & Scrubber"]
```

Key motion mechanics:
- **Frame-rate independent damping:**
  `u_smooth += (u_raw - u_smooth) * (1 - Math.exp(-lambda * dt))` (with `lambda ≈ 7–9`), turning abrupt scroll wheel steps into silky virtual camera & robot joint motion while staying responsive.
- **Dwell-and-Scrub piecewise mapping** within each cluster `i`'s normalized band `s ∈ [0, 1]`:
  - `s ∈ [0.00, 0.20]`: Camera smoothly interpolates along the Catmull-Rom spline from station `i-1` to station `i`; `taskTime = 0`.
  - `s ∈ [0.20, 0.85]`: Camera slows to a subtle 8°–12° orbital drift around station `i` (keeping reading comfortable); **`taskTime = smoothstep(0.20, 0.85, s)`** continuously advances the robot task from `0 → 1`.
  - `s ∈ [0.85, 1.00]`: `taskTime = 1.0` holds at the completed state with a subtle completion pulse while the camera smoothly lifts off toward station `i+1`.
- **Optional Play/Scrub override when parked:** If a visitor stops scrolling mid-cluster and wants to watch the robot animate hands-free, clicking `[▶]` in the bottom-left telemetry pill plays `taskTime` in a gentle loop (and pauses automatically the instant they scroll again). Clicking any chapter dot (`01`–`05`) calls `window.scrollTo({ top: clusterMidY, behavior: 'smooth' })`.

---

## 6. What Is Needed to Accomplish This (Technical Blueprint)

### 6.1 Proposed File Structure (Static, Zero Build Step)

```text
index.html                          # Minimal change: add opt-in link/toggle in #publications header
styles.css                          # Minimal change: styles for the #publications view switch (~25 lines)
scripts/check-site.py               # Extended: verify cluster coverage & zero 3D assets in index.html

research-3d/
├── index.html                      # Dedicated interactive 3D showcase entry page
├── interactive.css                 # Full-viewport stage, HUD, glass drawer, mobile bottom sheet
├── clusters-data.js                # Declarative 5-cluster taxonomy + 15 publications + camera waypoints
├── main.js                         # App bootstrap, WebGL check, scroll loop, reduced-motion controller
├── camera-rig.js                   # Catmull-Rom camera path, dwell-and-scrub piecewise mapper, parallax
├── scene-stage.js                  # Shared Three.js renderer, blueprint floor grid, lighting, fog, pads
├── ui-overlay.js                   # Cluster drawer, paper highlight toggles, telemetry pill, chapter rail
├── scenes/
│   ├── open-world.js               # Cluster 01 diorama (drawer, 3D flow particles, CHORD arcs, 7-DOF arm)
│   ├── interactive-learning.js     # Cluster 02 diorama (mobile manipulator, intervention halo, fleet ring)
│   ├── cross-embodiment.js         # Cluster 03 diorama (bin + BOMP spline, Mirage scan morph, camera frustum)
│   ├── surgical.js                 # Cluster 04 diorama (dual dVRK PSMs, curved needle/vessel, wireframe twin)
│   └── cloud-fog.js                # Cluster 05 diorama (edge pedestals, encrypted packet arcs, cloud stack)
├── rigs/
│   ├── kinematic-arm.js            # Reusable articulated arm builder + FK/spline evaluator for t in [0, 1]
│   └── trajectories/               # Compact pre-sampled JSON trajectories (or baked GLB clips in Phase 2)
│       ├── open-world.json
│       ├── interactive-learning.json
│       ├── cross-embodiment.json
│       ├── surgical.json
│       └── cloud-fog.json
└── vendor/
    └── three/                      # Self-hosted ES module builds (no CDN dependency, works offline)
        ├── three.module.min.js     # ~165 KB gzipped
        ├── GLTFLoader.js           # Used when upgrading dioramas to .glb robot meshes
        └── DRACOLoader.js          # Optional compressed mesh decoding
```

### 6.2 3D Asset & Robot Animation Pipeline (Staged to De-Risk Effort)

Creating realistic 3D robot task visualizations is the highest-effort part of the project. A **two-stage asset strategy** lets us ship a sharp, authentic interactive prototype rapidly and upgrade visual fidelity selectively without throwing away architecture:

1. **Stage 1 (MVP — Stylized Technical CAD Rigs + Deterministic Keyframe Trajectories):**
   - Construct clean, unmistakable robot silhouettes directly from reusable kinematic link hierarchies (`rigs/kinematic-arm.js`): beveled cylinders/capsules, dark anodized joints with subtle cyan emissive joint-axis rings, metallic links, wireframe CAD accents, and crisp task props (drawer, storage bin, surgical vessel phantom, cloud node stack).
   - Drive every joint angle `q(t)` and object SE(3) pose `(p(t), quat(t))` from compact cubic-interpolated JSON keyframes (`trajectories/*.json`), so scrubbing forward/backward at 60–120 FPS is deterministic, instantaneous, and mathematically exact.
   - **Total Stage 1 asset weight:** `< 500 KB` gzipped (including Three.js!), loads in `< 0.8s` after clicking `3D Tour`.
2. **Stage 2 (High-Fidelity Upgrade — Real Simulation / URDF Exports):**
   - Because Karthik has actual robot URDFs and rollout trajectories (Franka / mobile manipulator / dVRK / ORBIT-Surgical / Dream2Flow 3D object flow), write an offline Python export script (`scripts/export-rollout.py`, never loaded by browsers) that:
     - Converts decimated URDF visual meshes into Draco-compressed `.glb` link parts (`< 300 KB` per robot).
     - Samples real simulation rollouts (joint states, object poses, sparse 3D point flows) at ~30–60 normalized steps into compact quantized JSON / GLB animation tracks.
   - Dioramas can be upgraded **one cluster at a time** (starting with flagship papers like *Dream2Flow* and *I3L*) because the scene interface `update(taskTime, activePaperId)` remains identical!
3. **Why NOT pre-rendered MP4 video scrubbing as primary:**
   - Standard H.264/VP9 MP4s stutter badly when scrubbed frame-by-frame backward unless encoded all-intra (which balloons to 20–50 MB), cannot highlight individual papers dynamically in 3D, and lose subtle camera parallax.
   - Static poster stills / existing thumbnails remain ideal for **WebGL-unavailable fallback cards** and paper preview thumbnails inside the drawer.

### 6.3 Data Sync & Offline Checks (`scripts/check-site.py`)

To ensure the 15 publications on `index.html` and the interactive clusters never drift out of sync:
- Extend `scripts/check-site.py` with three lightweight offline assertions:
  1. **Zero leak onto default page:** Verify `index.html` contains zero `<script>` or `<link>` references to `three`, `research-3d/*.js`, or `.glb` files.
  2. **100% publication coverage:** Parse publication titles/links from `index.html` and assert every publication appears in exactly one cluster in `research-3d/clusters-data.js` (with valid links and asset paths).
  3. **Local link integrity:** Automatically check `/research-3d/index.html` alongside `index.html` and `blog/*.html`.

### 6.4 Performance, Mobile & Accessibility Guardrails

- **Default page (`/`) impact:** `0 B` JS, `< 300 B` HTML/CSS trigger. Cold load metrics on `/` remain virtually identical to baseline.
- **Progressive 3D loading on `/research-3d/`:** Initialize WebGL + Cluster 01 immediately so the stage renders in `< 1s` (no 50-request blocking loader like TML); lazy-build or lazy-fetch heavier meshes for Clusters 02–05 in the background as the user explores.
- **Frame budget & battery hygiene:**
  - Cap `renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))` on desktop and `1.5` on mobile.
  - Use baked/cheap lighting (hemisphere + 1 key directional + emissive accents; avoid expensive real-time soft shadow maps across all 5 pads simultaneously).
  - Pause `requestAnimationFrame` automatically when `document.hidden` is true or when `u_smooth` has settled and idle motion is paused (`on-demand` + gentle ambient throttling).
  - Handle `webglcontextlost` gracefully and show a clean static clustered fallback if WebGL2/WebGL1 is unavailable.
- **Prevent TML's video abort bug:** Inside the cluster drawer's paper cards, render lightweight text/links + static poster images by default; only attach/play an MP4 preview clip when the user explicitly expands/hovers a card (or clicks "Preview clip"), and pause it cleanly on cluster switch.
- **Reduced motion & keyboard accessibility:**
  - When `prefers-reduced-motion: reduce` is active: disable scroll-coupled camera fly-throughs and auto-orbit; present discrete **`← Prev Cluster` / `Next Cluster →`** chapter buttons and a manual **`Task Time (0–100%)`** range slider.
  - Full keyboard support: `1`–`5` jump directly to clusters, `←`/`→` step task time or clusters, `Space` toggles play/pause when parked, `Esc` returns focus to the top navigation / exit link.
  - Announce active cluster transitions politely via an `aria-live="polite"` status region.

---

## 7. Phased Implementation Roadmap

| Milestone | Scope | Verification Gate |
| --- | --- | --- |
| **M0 — Scaffold & Fast-Default Contract** | Add `#publications` opt-in trigger on `index.html`, create `/research-3d/index.html`, `clusters-data.js` (all 15 papers mapped), vendor self-hosted Three.js, extend `scripts/check-site.py`. | `/` cold load byte count unchanged (`0 B` 3D assets); `python3 scripts/check-site.py` passes; clicking trigger enters & exits cleanly. |
| **M1 — Camera Spline, Stage & Overlay Shell** | Build blueprint grid lab floor, 5 lit workbench pedestals along the curved arc, damped native-scroll Catmull-Rom camera rig, dwell-and-scrub `taskTime` mapper, desktop glass drawer, mobile bottom sheet, and `prefers-reduced-motion` stepper. | Smooth 60fps scroll through all 5 stations; zero clipping at `390px`, `768px`, `992px`, and `1440px`; keyboard & reduced-motion modes verified. |
| **M2 — Stylized 3D Robot Task Dioramas (All 5 Clusters)** | Build reusable kinematic arm rig + bespoke procedural/parametric dioramas and scroll-scrubbed `taskTime` trajectories for all 5 clusters (Open-World flow drawer, I3L mobile manipulator + fleet, BOMP/Mirage/RoVi-Aug bin morph, dVRK suture/shunt + digital twin, FogROS2 cloud arcs). | Scrolling forward & backward scrubs every robot task cleanly `0 → 1 → 0`; each diorama is visually legible without text. |
| **M3 — Paper-Level Highlights & Polish** | Add hover/click paper selection to isolate each paper's visual cue in the 3D scene, add `[▶]` auto-play/scrub telemetry control, fine-tune lighting/bloom/fog, and add WebGL-unavailable static fallback. | Zero console errors, zero `ERR_ABORTED` network churn during rapid scroll, GPU memory stable across 5+ full passes. |
| **M4 — Optional Real-Sim Fidelity Pass** | Add offline `scripts/export-rollout.py` to swap procedural meshes/trajectories in flagship clusters (*Dream2Flow*, *I3L*, *ORBIT-Surgical*) with Draco `.glb` URDF links and real rollout point flows / joint tracks. | Total `/research-3d/` transfer remains `< 5 MB` gzipped; Cluster 01 still interactive in `< 1.5s`. |

---

## 8. Open Design Decisions to Confirm Before Building

Before starting **M0**, here are the four high-leverage choices to lock in:

1. **Entry Trigger Surface:** Keep the opt-in trigger **only in the `Publications` section header** (`List | ◈ 3D Tour`), or also add a quiet `3D Lab` link in the sticky top navigation bar?
2. **Routing Mode:** Confirm **dedicated route (`/research-3d/`)** *(recommended — guarantees zero bytes on `/` and clean GPU teardown)* vs. an in-page lazy fullscreen overlay on `/`?
3. **Cluster Taxonomy:** Are the proposed **5 clusters** (Open-World Generative, Interactive & Whole-Body, Cross-Embodiment & Planning, Surgical Dexterity, Cloud & Fog) the right grouping, or would you prefer **4 clusters** (e.g., folding *Digital Twin* into *Cloud & Telesurgery*, or splitting *Surgical* differently)?
4. **Visual Fidelity Target for v1:** Start with **Stage 1 stylized CAD/kinematic Three.js rigs + keyframe trajectories** for fast iteration across all 5 clusters, or prioritize **exporting real URDF + rollout trajectories** for 1–2 flagship clusters first (*Dream2Flow* / *I3L* / *ORBIT-Surgical*)?
