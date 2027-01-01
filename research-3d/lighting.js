import * as THREE from "three";

// Estimate soft contact shadows from the current pose. Work at half resolution,
// keeping camera-space depth alongside the result for an edge-aware upsample.
const vertexShader = `
  varying vec2 at;
  void main() {
    at = uv;
    gl_Position = vec4(position.xy, 0., 1.);
  }
`;

const depth = `
  varying vec2 at;
  uniform sampler2D depthMap;
  uniform vec2 planes;
  uniform vec2 pixel;
  float distanceAt(vec2 uv) {
    float d = texture2D(depthMap, uv).r;
    return planes.x * planes.y / mix(planes.y, planes.x, d);
  }
`;

const contact = depth + `
  uniform vec2 slope;
  uniform float radius;
  vec3 point(vec2 uv) {
    // Depth uses nearest sampling. Reconstruct on that same texel's ray,
    // particularly for subpixel samples on gently sloping cabinet panels.
    uv = (floor(uv / pixel) + .5) * pixel;
    return vec3((2. * uv - 1.) * slope, -1.) * distanceAt(uv);
  }
  // Use the side on the same surface when estimating the normal at a silhouette.
  vec3 tangentAt(vec3 p, vec2 offset) {
    vec3 a = point(at + offset) - p, b = p - point(at - offset);
    return abs(a.z) < abs(b.z) ? a : b;
  }
  void main() {
    vec3 p = point(at);
    float z = -p.z;
    gl_FragColor = vec4(1., z, 0., 1.);
    if (z >= planes.y - 0.1) return;
    vec3 n = normalize(cross(tangentAt(p, vec2(2. * pixel.x, 0.)), tangentAt(p, vec2(0., 2. * pixel.y))));
    vec2 reach = radius / (2. * z * slope);
    float angle = 6.283185 * fract(52.982 * fract(dot(gl_FragCoord.xy, vec2(.06711, .00584))));
    vec2 dir = vec2(cos(angle), sin(angle));
    float sum = 0.;
    for (int i = 0; i < 16; ++i) {
      float t = (float(i) + .5) / 16.;
      vec3 d = point(at + dir * reach * t * (.5 + .5 * t)) - p;
      float len = max(length(d), .0001);
      sum += max(0., dot(n, d) / len - .07) * (1. - smoothstep(.0, radius, len));
      dir = mat2(-.73737, .67549, -.67549, -.73737) * dir;
    }
    gl_FragColor.r = max(.22, 1. - sum * (4.6 / 16.));
  }
`;

const composite = depth + `
  uniform sampler2D lighting;
  uniform sampler2D contacts;
  void main() {
    vec4 color = texture2D(lighting, at);
    if (color.a < .001) {
      gl_FragColor = vec4(0.);
      return;
    }
    float z = distanceAt(at);
    float value = 0., total = 0.;
    for (int y = -1; y <= 1; ++y) {
      for (int x = -1; x <= 1; ++x) {
        vec2 offset = vec2(float(x), float(y));
        vec2 tap = texture2D(contacts, at + offset * 2. * pixel).rg;
        float weight = exp(-.55 * dot(offset, offset) - 110. * abs(tap.g / z - 1.));
        value += weight * tap.r;
        total += weight;
      }
    }
    // Tone map the unassociated color so antialiased edges can composite
    // over either the studio backdrop or the page in overview mode.
    gl_FragColor = vec4(color.rgb * ((value + .001) / (total + .001)) / color.a, color.a);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    gl_FragColor.rgb *= gl_FragColor.a;
  }
`;

export function createLightingPass(renderer, camera) {
  if (!renderer.extensions.has("EXT_color_buffer_float")) {
    return {render: scene => renderer.render(scene, camera), dispose() {}};
  }
  const gl = renderer.getContext();
  const samples = gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES);
  const color = new THREE.WebGLRenderTarget(1, 1, {
    type: THREE.HalfFloatType, samples: Math.min(4, samples[0] || 0), depthTexture: new THREE.DepthTexture(1, 1),
  });
  const shade = new THREE.WebGLRenderTarget(1, 1, {
    type: THREE.HalfFloatType, format: THREE.RGFormat, depthBuffer: false,
    minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter,
  });
  const pixel = new THREE.Vector2(), slope = new THREE.Vector2();
  const uniforms = {
    pixel: {value: pixel}, slope: {value: slope}, radius: {value: .16},
    planes: {value: new THREE.Vector2(camera.near, camera.far)},
    depthMap: {value: color.depthTexture}, lighting: {value: color.texture}, contacts: {value: shade.texture},
  };
  const screen = new THREE.OrthographicCamera();
  const geometry = new THREE.PlaneGeometry(2, 2);
  function pass(fragmentShader) {
    const material = new THREE.ShaderMaterial({
      uniforms, vertexShader, fragmentShader, blending: THREE.NoBlending, depthTest: false, depthWrite: false,
    });
    const quad = new THREE.Mesh(geometry, material);
    quad.frustumCulled = false;
    return quad;
  }
  const occlusion = pass(contact), output = pass(composite);
  return {
    render(scene, focusScale) {
      const {width, height} = renderer.domElement;
      color.setSize(width, height);
      shade.setSize(Math.ceil(width / 2), Math.ceil(height / 2));
      pixel.set(1 / width, 1 / height);
      slope.set(camera.aspect, 1).multiplyScalar(Math.tan(camera.fov * Math.PI / 360));
      uniforms.planes.value.set(camera.near, camera.far);
      uniforms.radius.value = .17 * focusScale;
      renderer.setRenderTarget(color);
      renderer.render(scene, camera);
      renderer.setRenderTarget(shade);
      renderer.render(occlusion, screen);
      renderer.setRenderTarget(null);
      renderer.render(output, screen);
    },
    dispose() {
      color.dispose();
      shade.dispose();
      geometry.dispose();
      occlusion.material.dispose();
      output.material.dispose();
    },
  };
}
