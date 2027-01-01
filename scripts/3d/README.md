# Research tour scenes

The [Blender folder](blender/) contains four editable scenes and their Cycles previews. The tour loads separate web exports. Extract the [visual URDF package](r1pro.zip) to keep the R1 Pro model, materials and textures together.

| Research area | Editable scene | Render |
| --- | --- | --- |
| Interactive imitation learning | [R1 Pro](blender/interactive-learning.blend) | [Breakfast Bowls](blender/r1pro.png) · [Transfer close-up](blender/breakfast-transfer.png) |
| Video generation for open-world manipulation | [Franka and cabinet](blender/open-world.blend) | [Full scene](blender/open-world.png) and [green Fin Ray fingers](blender/fin-ray.png) |
| Cross-embodiment transfer | [Franka and UR5](blender/cross-embodiment.blend) | [Drawer trials](blender/cross-embodiment.png) |
| Surgical robotics | [Two dVRK patient-side manipulators](blender/surgical.blend) | [Surgical bench](blender/surgical.png) |

The [tour](../../research-3d/index.html) runs from static files. Each directory in [assets/clusters](../../research-3d/assets/clusters/) contains a Blender export named `scene.glb` with one `task_rollout` animation. The silent `rollout.mp4` and its first frame, `poster.webp`, load only if the 3D viewer is unavailable. Each video and model share a timeline from the first to the last sample. Frame numbers below start at zero.

## What the motion represents

| Scene | Recording | Reconstruction |
| --- | --- | --- |
| I3L | [Breakfast Bowls episode 14](https://i-3l.github.io/#takeovers-title), frames 1080–1519 at 30 fps | Recorded torso, arm and gripper positions drive the soft-gripper R1 Pro. The gripper approaches off target. The operator realigns it with the bread, and the wrist marker turns teal during the logged takeover, frames 1187–1304 inclusive. The base is fixed. The kitchen geometry and prop motion are estimated. |
| Dream2Flow | `assets/dream2flow.mp4`, frames 269–365 at 24 fps | The drawer follows a smooth minimum-jerk pull between the tracked endpoints. The footage retains its reversal. Point arrows illustrate the motion of the drawer face. They come from the reconstruction. The Panda uses joint-limited inverse kinematics. |
| RoVi-Aug | Two [drawer trials](https://rovi-aug.github.io/) shown in sequence at 30 fps | The Franka pulls its drawer 126 mm. At 4 seconds the UR5 starts its own 135 mm pull with a Robotiq 2F-85. Gripper variant, travel and poses are estimates. These reference trials share a viewpoint. The frustums illustrate training viewpoints. The low source camera faces the Franka drawer from the left. The target camera looks toward the UR5 and drawer from the viewer’s side. The close-up adopts that same direction as it tracks the second pull. The web and Blender models omit the UR5 cable stub. |
| STITCH | `assets/STITCH.gif`, 60 frames at 12 fps | The source already plays at increased speed. Two dVRK needle drivers follow estimated poses. The needle rotates on a 12 mm radius through the trainer. The thread follows the same path. Web playback slows the reconstructed pass to make the stitch easier to see. |

The Dream2Flow reconstruction uses the [input RGB](https://dream2flow.github.io/static/images/input_rgb/pull_drawer.png) and [full execution](https://dream2flow.github.io/static/videos/single_execution/open_drawer.mp4) for the cabinetry, appliances, drawer hardware and contact point. The wheeled cart, shelf and mounting plate follow [ReKep, Figure 6 on page 20](https://rekep-robot.github.io/rekep.pdf#page=20). The scene omits the sensor mounts and upper posts. The [chair pull](https://dream2flow.github.io/static/videos/single_execution/pull_chair.mp4) and [pasta sweep](https://dream2flow.github.io/static/videos/single_execution/sweep_pasta.mp4) provide side views of the green Fin Ray fingers, their open ribs and white brackets. Dimensions are estimates.

The kitchen layout follows the wide `videos/rollouts/breakfast_bowls.jpg` view and the head camera in `videos/takeovers/bread.mp4`. The wall fixture over the sink is a paper towel dispenser. A microwave sits in the cubby below the dish rack. Its dimensions and keypad are approximate. The tour approaches from the robot’s right, then holds the plate and bowl in view from the start of the correction through release. The editable scene includes a `CAM_Transfer` close-up. The glaze and toasted crust use vertex colors in both renders. Fine surface relief is specific to Cycles.

[ORBIT-Surgical’s PSM configuration](https://github.com/orbit-surgical/orbit-surgical/blob/main/source/extensions/orbit.surgical.assets/orbit/surgical/assets/psm.py) loads a USD asset and references WPI-AIM’s dVRK model. The Blender build uses the WPI-derived Classic PSM meshes and Xacro listed below. Each arm includes its base, parallel linkage, insertion carriage, shaft, wrist and jaws. Inverse kinematics fit the two arms to the handoff with straight wrists. The setup photograph guided the paired rear rails, closely spaced mounting plates and red and green ID strips. Bench dimensions, fixtures, remote centers of motion and poses remain estimates. The editable Blender file includes a separate `CAM_Handoff` for detail.

The [STITCH demonstration](https://sites.google.com/berkeley.edu/stitch) plays without captions or annotations. The research summary and paper links remain available through the area name. The folded red sheet, slotted trainer, fasteners, and slack thread follow the published demonstration. The needle’s sweep cuts a channel in both sides of the silicone insert. The top faces and inner walls stay sealed until the needle point reaches each surface. Each opening then contracts around the thread. Fixed cross sections of the strand follow the two punctures during the pull. The slit narrows as the loop tightens. This is a keyframed illustration of the stitch. The tissue deformation and timing are estimates.

The I3L project’s `scripts/export_takeovers.py` defines 20 little-endian signed 16-bit values per frame. Divide by 5000 for radians or metres. The first four channels control the torso, followed by seven per arm (left, then right) and one per gripper. Each finger pair shares a channel. The six-joint arms in the separate `brs-ctrl` model do not match this recording.

## Build inputs

Run from the worktree root. Use a writable preparation directory outside the served site for `SCENE_SOURCES`. Extract the following archives there with the indicated directory names. Keep their meshes and material files alongside the robot descriptions.

| Directory | Source and entry point | Notices |
| --- | --- | --- |
| `franka_ros-ddd2fffd9de44b02ad15b4bbb2bfa2cec4d60d98` | [Franka Robotics franka_description 0.10.1](https://github.com/frankarobotics/franka_ros/tree/ddd2fffd9de44b02ad15b4bbb2bfa2cec4d60d98/franka_description), `robots/panda/panda.urdf.xacro` with `hand:=true` | [Panda, Apache 2.0](../../research-3d/assets/clusters/open-world/PANDA-LICENSE.txt), used in both drawer scenes |
| `universal_robot-noetic-devel` | [ros-industrial/universal_robot, 39ad110](https://github.com/ros-industrial/universal_robot/tree/39ad110d8f2e8f66856a201cca88aa7a7025e3eb/ur_description), `ur_description/urdf/ur5.xacro` | [UR5, BSD](../../research-3d/assets/clusters/cross-embodiment/UR5-LICENSE.txt) |
| `ros2_robotiq_gripper-main` | [PickNikRobotics/ros2_robotiq_gripper, 5cede13](https://github.com/PickNikRobotics/ros2_robotiq_gripper/tree/5cede13bf15d66c016931e9b1da559599c982f9e/robotiq_description), `robotiq_description/urdf/robotiq_2f_85_macro.urdf.xacro` and `ur_to_robotiq_adapter.urdf.xacro` | [Robotiq, BSD](../../research-3d/assets/clusters/cross-embodiment/ROBOTIQ-LICENSE.txt) |
| `dvrk_description-main` | [zixingjiang/dvrk_description, d671a4b](https://github.com/zixingjiang/dvrk_description/tree/d671a4b8c5ef1ea97816f91d8ef41f9ea378a153), `urdf/examples/12_psm_classic_lnd.urdf.xacro` | [dVRK, MIT](../../research-3d/assets/clusters/surgical/DVRK-LICENSE.txt) and [upstream CAD notices](https://github.com/zixingjiang/dvrk_description/blob/d671a4b8c5ef1ea97816f91d8ef41f9ea378a153/THIRD_PARTY_NOTICES.md) |

Both Pandas use the same expanded Franka URDF and COLLADA visuals for links 0–7 and the hand. The build welds coincident vertices and recalculates smooth normals with sharp panel edges. The editable scenes keep the full visual meshes. The web copies simplify each link separately and bake the finishes into vertex colors. Dream2Flow replaces the stock fingers with the reconstructed green Fin Ray gripper and adjusts the tool center to its contact pads.

Save the RoVi-Aug [Franka source](https://rovi-aug.github.io/static/videos/pysical-experiment/same-camera-view/source-demonstration/drawer_franka_0.mp4) and [UR5 result](https://rovi-aug.github.io/static/videos/pysical-experiment/same-camera-view/target-result/drawer_ur5_success.mp4) in `SCENE_SOURCES` under their original filenames. The paired clip uses Franka frames 4–84 at 20 fps and UR5 frames 0–93 at 25 fps. Each half lasts four seconds, holding the inactive arm still.

Set `I3L_STATIC` to the supplied `i-3l.github.io/static` directory. Its `models/r1pro.glb` supplies the textured link meshes, joint axes, origins and position limits. The matching `videos/takeovers/bread.mp4` and `bread.joints.bin` supply the footage and poses. Keep these inputs together when changing episodes.

The local build used Blender 4.5.3 LTS, FFmpeg 8.0.1 with H.264 and WebP, Node 24.22, gltfpack 1.3.0 and Python 3.9.6. The system Python packages were NumPy 2.0.2, SciPy 1.13.1, opencv-python 4.10.0.84, pycollada 0.9.3, xacro 2.2.0 and PyYAML 6.0.3. Blender uses its bundled Python. Put `gltfpack` on `PATH` or install it in `$SCENE_SOURCES/node_modules/.bin`.

## Regenerate and check

Set the first three paths for your machine. These commands overwrite the tour media and generated files in the preparation directory.

```bash
set -eu
export SCENE_SOURCES="/absolute/path/to/prepared-sources"
export I3L_STATIC="/absolute/path/to/i-3l.github.io/static"
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"

sh scripts/3d/clips.sh
python3 scripts/3d/prepare.py
python3 scripts/3d/fit_drawer.py "$SCENE_SOURCES" > "$SCENE_SOURCES/path.json"
node scripts/3d/decode-r1.mjs "$I3L_STATIC/models/r1pro.glb" "$SCENE_SOURCES"
python3 scripts/3d/export_r1.py "$SCENE_SOURCES"
cp "$I3L_STATIC/videos/takeovers/bread.joints.bin" "$SCENE_SOURCES/bread.joints.bin"

"$BLENDER" -b -noaudio --factory-startup --python-exit-code 1 \
  -P scripts/3d/drawer.py -- "$SCENE_SOURCES" "$SCENE_SOURCES/path.json"
"$BLENDER" -b -noaudio --factory-startup --python-exit-code 1 \
  -P scripts/3d/lab.py -- "$SCENE_SOURCES" all

python3 scripts/check-site.py
node scripts/3d/check-tour.mjs
node scripts/3d/check-motion.mjs "$SCENE_SOURCES"
```

For a single `lab.py` scene, replace `all` with `drawers`, `breakfast` or `surgical`. Each Blender run saves editable `.blend` files and PNG previews under `SCENE_SOURCES`. Copy the reviewed Blender scenes and renders to `scripts/3d/blender/`. Rename `preview.png` to `open-world.png` and `interactive-learning.png` to `r1pro.png`. When rebuilding from an older set of inputs, run `prepare.py` again to extract the complete dVRK arms. The reconstructed `r1pro/r1pro.urdf` also ships with its OBJ meshes, materials and texture atlases in `r1pro.zip`. Keep the directory layout intact. This visual URDF uses metres, radians and Z up. It omits collision and dynamics data and sets unknown effort and velocity limits to zero. Use it only for visualization.

The motion check tests all three drawer pulls for contact, monotonic opening and reverse playback. It checks that the Franka and UR5 take turns, the UR5 base has no cable stub, both surgical arms move, the thread follows the needle and the R1 Pro arms preserve smooth normals. The check also traces both punctures, samples the thread inside the channel between frames and verifies that the slit closes. Throughout each grip interval it measures the distance from the needle to both jaws of the active driver. With the preparation directory argument, it also compares all 22 moving R1 Pro links in the compressed GLB against the source model and joint track across all 440 frames. This measures export fidelity. It cannot validate the estimated prop poses or physical calibration.

The R1 Pro source has split vertices at UV seams and omits surface normals. The Blender build welds coincident vertices within each link in metres and splits the normals at mechanical creases. The web export simplifies the stationary chassis to leave room for the kitchen close-up and keeps the source arm geometry. Its triangle budget is 110,000 including the kitchen and repeated meshes. The surgical scene allows 70,000 triangles for both complete arms. The drawer scenes each allow 35,000. The four GLBs retain the 1.5 MB and 30 draw call limits.

To preview locally, run `python3 -m http.server 8776 --bind 127.0.0.1` and choose **3D Tour** in [Publications](http://127.0.0.1:8776/#publications). [Open I3L directly](http://127.0.0.1:8776/#tour-interactive-learning) to inspect Breakfast Bowls. The older `/research-3d/` links forward to this same viewer.

The four stations share one coordinate system. In the overview they sit around a ring. Scrolling and continuous playback follow direct paths between adjacent stations. The arrows and keyboard shortcuts fade directly to the requested station. The captions and graphics share blue for the primary action and teal for the second arm, target viewpoint or human correction. Each bench has an independent display scale to keep the needle and full-size robots legible together. The individual Blender scenes remain in metres. The camera tests check continuous movement, reverse traversal and the mapping between animation time and page scroll position.

The transparent canvas preserves the homepage background in both themes. The web studio aligns a warm key, cool fill and rim with the Blender light directions. Reflection panels, a filtered shadow map and depth-based ambient occlusion approximate the Cycles lighting. The extra shading pass uses a half-resolution buffer and a depth-aware filter. On hardware without floating-point color buffers the viewer uses direct rendering and shadow maps. The full page stays static until the visitor opens the tour.
