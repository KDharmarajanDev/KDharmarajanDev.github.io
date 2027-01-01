#!/bin/sh
# Run from the worktree root. Short keyframe intervals keep reverse seeks local.
set -eu
clip() {
    dir=research-3d/assets/clusters/$1
    mkdir -p "$dir"
    shift
    ffmpeg -loglevel error -y "$@" -an -c:v libx264 -pix_fmt yuv420p \
        -crf 21 -g 12 -bf 0 -movflags +faststart "$dir/rollout.mp4"
    ffmpeg -loglevel error -y -i "$dir/rollout.mp4" -frames:v 1 -quality 82 "$dir/poster.webp"
}
clip open-world -i assets/dream2flow.mp4 -vf 'trim=start_frame=269:end_frame=366,setpts=PTS-STARTPTS,scale=1280:720,setsar=1'
clip surgical -i assets/STITCH.gif -vf 'fps=12,setsar=1'
# Hold the idle robot still. The target starts at 4 s, as in the GLB.
clip cross-embodiment -i "${SCENE_SOURCES:?Set the preparation directory}/drawer_franka_0.mp4" \
    -i "$SCENE_SOURCES/drawer_ur5_success.mp4" -filter_complex \
    '[0:v]trim=start_frame=4:end_frame=85,setpts=PTS-STARTPTS,fps=30,tpad=stop_mode=clone:stop_duration=4[left];
     [1:v]trim=end_frame=94,setpts=PTS-STARTPTS,fps=30,tpad=start_mode=clone:start_duration=4:stop_mode=clone:stop_duration=1[right];
     [left][right]hstack=shortest=1,setsar=1' -frames:v 241
clip interactive-learning -i "${I3L_STATIC:?Set the I3L project static directory}/videos/takeovers/bread.mp4" \
    -vf 'trim=start_frame=1080:end_frame=1520,setpts=PTS-STARTPTS,setsar=1'
