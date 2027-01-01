// Captions and callouts use the same normalized clock as the robot and video.
export function describeMethod(cluster, time) {
  const {demo, id} = cluster;
  const frame = Math.round(time * (demo.frames - 1));
  switch (id) {
    case "open-world":
      return {
        label: "3D object flow",
        explanation: "The arm follows 3D point paths extracted from a generated video of the drawer.",
      };
    case "cross-embodiment":
      return frame < demo.targetStart ? {
        mode: "source", label: "Source (Franka)",
        explanation: "RoVi-Aug creates training images from Franka demonstrations by varying the robot and camera angle.",
      } : {
        mode: "target", label: "Target (UR5)",
        explanation: "A policy trained on the augmented Franka demonstrations transfers to the UR5, which opens the drawer.",
      };
    case "interactive-learning": {
      const [start, end] = demo.takeover;
      if (frame + demo.startFrame < start) return {
        label: "Policy control",
        explanation: "The R1 Pro reaches for the bread to put it in the bowl.",
      };
      if (frame + demo.startFrame < end) return {
        mode: "human", label: "Human correction",
        explanation: "The gripper is off target, so the operator takes over and lines it up with the bread.",
      };
      return {
        label: "Policy resumes",
        explanation: "The robot puts the bread in the bowl. I3L uses the correction to train the next policy.",
      };
    }
    case "surgical":
      return null;
  }
}
