// Expand the I3L project's compressed link meshes for Blender's glTF importer.
import { readFileSync, writeFileSync } from "node:fs";
import { MeshoptDecoder } from "../../research-3d/vendor/three/addons/libs/meshopt_decoder.module.js";
await MeshoptDecoder.ready;
const file = readFileSync(process.argv[2]);
const n = file.readUInt32LE(12);
const doc = JSON.parse(file.subarray(20,20+n));
const bin = file.subarray(28+n);
const body = Buffer.alloc(doc.buffers[0].byteLength+doc.buffers[1].byteLength);
bin.copy(body);
for(const view of doc.bufferViews) {
  const ext = view.extensions?.EXT_meshopt_compression;
  if (!ext) continue;
  view.buffer = 0;
  view.byteOffset = (view.byteOffset || 0) + doc.buffers[0].byteLength;
  const start = ext.byteOffset || 0;
  MeshoptDecoder.decodeGltfBuffer(body.subarray(view.byteOffset,view.byteOffset+view.byteLength),
    ext.count,ext.byteStride,bin.subarray(start,start+ext.byteLength),ext.mode,ext.filter);
  delete view.extensions;
}
for (const key of ["extensionsRequired","extensionsUsed"]) {
  doc[key] = doc[key].filter(e=>e!=="EXT_meshopt_compression");
}
doc.buffers = [{uri:"r1.bin",byteLength:body.length}];
writeFileSync(process.argv[3]+"/r1.bin",body);
writeFileSync(process.argv[3]+"/r1.gltf",JSON.stringify(doc));
