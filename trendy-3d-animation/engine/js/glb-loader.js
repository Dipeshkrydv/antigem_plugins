// Zero-CDN offline glTF 2.0 binary (.glb) loader for Three.js ES modules (v2.0 — Full Rigged Character Edition).
// Supports:
//   - PBR materials (baseColor, metallicRoughness, normal, emissive, occlusion, vertex colors, alpha blend/mask)
//   - Rigged SkinnedMesh characters (JOINTS_0, WEIGHTS_0, THREE.Bone hierarchy, THREE.Skeleton + inverseBindMatrices)
//   - Facial Morph Targets / ARKit & Oculus Blendshapes (POSITION/NORMAL deltas, morphTargetDictionary, morphTargetInfluences)
//   - Full glTF AnimationClips (node translation, rotation, scale, AND morph target weights tracks)
// Pure deterministic loader designed for Blender, Mixamo, Avaturn, Ready Player Me & Blender Forge .glb assets
// rendered inside motlab / Apple Metal WebGL2. Zero Math.random, zero clocks.

const COMPONENT_TYPES = {
  5120: Int8Array,
  5121: Uint8Array,
  5122: Int16Array,
  5123: Uint16Array,
  5125: Uint32Array,
  5126: Float32Array,
};

const TYPE_COUNTS = {
  SCALAR: 1,
  VEC2: 2,
  VEC3: 3,
  VEC4: 4,
  MAT2: 4,
  MAT3: 9,
  MAT4: 16,
};

const NORM_DIV = {
  5120: 127,
  5121: 255,
  5122: 32767,
  5123: 65535,
};

function readAccessor(gltf, binBuffer, accessorIdx) {
  const acc = gltf.accessors[accessorIdx];
  const count = acc.count;
  const itemSize = TYPE_COUNTS[acc.type] || 1;
  const Ctor = COMPONENT_TYPES[acc.componentType];
  if (!Ctor) throw new Error(`Unsupported glTF componentType: ${acc.componentType}`);
  const bpe = Ctor.BYTES_PER_ELEMENT;

  if (acc.bufferView === undefined) {
    return { array: new Ctor(count * itemSize), itemSize, normalized: !!acc.normalized, count };
  }

  const bv = gltf.bufferViews[acc.bufferView];
  const baseOffset = (bv.byteOffset || 0) + (acc.byteOffset || 0);
  const stride = bv.byteStride || 0;
  const elemBytes = itemSize * bpe;

  let array;
  if (!stride || stride === elemBytes) {
    const slice = binBuffer.slice(baseOffset, baseOffset + count * elemBytes);
    array = new Ctor(slice);
  } else {
    array = new Ctor(count * itemSize);
    const dv = new DataView(binBuffer);
    for (let i = 0; i < count; i++) {
      const rowOff = baseOffset + i * stride;
      for (let j = 0; j < itemSize; j++) {
        const off = rowOff + j * bpe;
        let val = 0;
        switch (acc.componentType) {
          case 5120: val = dv.getInt8(off); break;
          case 5121: val = dv.getUint8(off); break;
          case 5122: val = dv.getInt16(off, true); break;
          case 5123: val = dv.getUint16(off, true); break;
          case 5125: val = dv.getUint32(off, true); break;
          case 5126: val = dv.getFloat32(off, true); break;
        }
        array[i * itemSize + j] = val;
      }
    }
  }

  if (acc.normalized && NORM_DIV[acc.componentType]) {
    const div = NORM_DIV[acc.componentType];
    const out = new Float32Array(array.length);
    for (let i = 0; i < array.length; i++) {
      out[i] = Math.max(-1, array[i] / div);
    }
    return { array: out, itemSize, normalized: false, count };
  }

  return { array, itemSize, normalized: !!acc.normalized, count };
}

async function decodeEmbeddedImages(THREE, gltf, binBuffer) {
  const images = gltf.images || [];
  const out = [];
  for (let i = 0; i < images.length; i++) {
    const img = images[i];
    try {
      let blob = null;
      if (img.bufferView !== undefined) {
        const bv = gltf.bufferViews[img.bufferView];
        const off = bv.byteOffset || 0;
        const bytes = new Uint8Array(binBuffer, off, bv.byteLength);
        blob = new Blob([bytes], { type: img.mimeType || 'image/png' });
      } else if (img.uri && img.uri.startsWith('data:')) {
        const resp = await fetch(img.uri);
        blob = await resp.blob();
      }
      if (blob && typeof createImageBitmap === 'function') {
        out.push(await createImageBitmap(blob));
      } else {
        out.push(null);
      }
    } catch {
      out.push(null);
    }
  }
  return out;
}

function buildTexture(THREE, gltf, decodedImages, texInfo, isSRGB) {
  if (!texInfo || texInfo.index === undefined) return null;
  const texDef = (gltf.textures || [])[texInfo.index];
  if (!texDef || texDef.source === undefined) return null;
  const img = decodedImages[texDef.source];
  if (!img) return null;

  const tex = new THREE.Texture(img);
  tex.flipY = false;
  tex.colorSpace = isSRGB ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  const sampler = texDef.sampler !== undefined ? (gltf.samplers || [])[texDef.sampler] : null;
  if (sampler) {
    if (sampler.wrapS === 33071) tex.wrapS = THREE.ClampToEdgeWrapping;
    if (sampler.wrapT === 33071) tex.wrapT = THREE.ClampToEdgeWrapping;
    if (sampler.wrapS === 33648) tex.wrapS = THREE.MirroredRepeatWrapping;
    if (sampler.wrapT === 33648) tex.wrapT = THREE.MirroredRepeatWrapping;
  }
  tex.needsUpdate = true;
  return tex;
}

function buildMaterials(THREE, gltf, decodedImages) {
  const mats = (gltf.materials || []).map((m, idx) => {
    const pbr = m.pbrMetallicRoughness || {};
    const bc = pbr.baseColorFactor || [1, 1, 1, 1];
    const em = m.emissiveFactor || [0, 0, 0];
    const isBlend = m.alphaMode === 'BLEND' || bc[3] < 0.99;
    const isMask = m.alphaMode === 'MASK';

    const mat = new THREE.MeshStandardMaterial({
      name: m.name || `mat_${idx}`,
      color: new THREE.Color().setRGB(bc[0], bc[1], bc[2], THREE.LinearSRGBColorSpace),
      opacity: bc[3],
      transparent: isBlend,
      alphaTest: isMask ? (m.alphaCutoff !== undefined ? m.alphaCutoff : 0.5) : 0,
      metalness: pbr.metallicFactor !== undefined ? pbr.metallicFactor : 0.12,
      roughness: pbr.roughnessFactor !== undefined ? pbr.roughnessFactor : 0.65,
      emissive: new THREE.Color().setRGB(em[0], em[1], em[2], THREE.LinearSRGBColorSpace),
      emissiveIntensity: (m.extensions && m.extensions.KHR_materials_emissive_strength)
        ? m.extensions.KHR_materials_emissive_strength.emissiveStrength
        : 1.0,
      side: m.doubleSided ? THREE.DoubleSide : THREE.FrontSide,
      envMapIntensity: 1.1,
    });

    const baseMap = buildTexture(THREE, gltf, decodedImages, pbr.baseColorTexture, true);
    if (baseMap) mat.map = baseMap;
    const mrMap = buildTexture(THREE, gltf, decodedImages, pbr.metallicRoughnessTexture, false);
    if (mrMap) {
      mat.metalnessMap = mrMap;
      mat.roughnessMap = mrMap;
    }
    const normMap = buildTexture(THREE, gltf, decodedImages, m.normalTexture, false);
    if (normMap) mat.normalMap = normMap;
    const emMap = buildTexture(THREE, gltf, decodedImages, m.emissiveTexture, true);
    if (emMap) mat.emissiveMap = emMap;
    const aoMap = buildTexture(THREE, gltf, decodedImages, m.occlusionTexture, false);
    if (aoMap) mat.aoMap = aoMap;

    mat.userData.pbrOriginal = true;
    return mat;
  });

  if (!mats.length) {
    mats.push(new THREE.MeshStandardMaterial({
      name: 'default',
      color: 0xd8dce8,
      metalness: 0.2,
      roughness: 0.55,
      envMapIntensity: 1.1,
    }));
  }
  return mats;
}

function buildPrimitiveGeometry(THREE, gltf, binBuffer, prim) {
  const geo = new THREE.BufferGeometry();
  const attrs = prim.attributes || {};

  if (attrs.POSITION !== undefined) {
    const a = readAccessor(gltf, binBuffer, attrs.POSITION);
    geo.setAttribute('position', new THREE.BufferAttribute(a.array, a.itemSize, a.normalized));
  }
  if (attrs.NORMAL !== undefined) {
    const a = readAccessor(gltf, binBuffer, attrs.NORMAL);
    geo.setAttribute('normal', new THREE.BufferAttribute(a.array, a.itemSize, a.normalized));
  }
  if (attrs.TEXCOORD_0 !== undefined) {
    const a = readAccessor(gltf, binBuffer, attrs.TEXCOORD_0);
    geo.setAttribute('uv', new THREE.BufferAttribute(a.array, a.itemSize, a.normalized));
  }
  if (attrs.COLOR_0 !== undefined) {
    const a = readAccessor(gltf, binBuffer, attrs.COLOR_0);
    geo.setAttribute('color', new THREE.BufferAttribute(a.array, a.itemSize, a.normalized));
  }

  // Skeletal rigging attributes (Mixamo / Blender / Avaturn / Ready Player Me)
  if (attrs.JOINTS_0 !== undefined) {
    const a = readAccessor(gltf, binBuffer, attrs.JOINTS_0);
    geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(new Uint16Array(a.array), 4));
  }
  if (attrs.WEIGHTS_0 !== undefined) {
    const a = readAccessor(gltf, binBuffer, attrs.WEIGHTS_0);
    const wArr = a.array instanceof Float32Array ? a.array : new Float32Array(a.array);
    // Normalize per-vertex skin weights so Blender/Mixamo exports never distort
    for (let i = 0; i < wArr.length; i += 4) {
      const s = wArr[i] + wArr[i + 1] + wArr[i + 2] + wArr[i + 3];
      if (s > 0.00001) {
        wArr[i] /= s; wArr[i + 1] /= s; wArr[i + 2] /= s; wArr[i + 3] /= s;
      } else {
        wArr[i] = 1; wArr[i + 1] = 0; wArr[i + 2] = 0; wArr[i + 3] = 0;
      }
    }
    geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(wArr, 4));
  }

  // Morph targets (ARKit / Oculus facial blendshapes for lip-sync, blinks & expressions)
  if (Array.isArray(prim.targets) && prim.targets.length > 0) {
    const morphPos = [];
    const morphNorm = [];
    let hasNorm = false;
    for (const tgt of prim.targets) {
      if (tgt.POSITION !== undefined) {
        const a = readAccessor(gltf, binBuffer, tgt.POSITION);
        morphPos.push(new THREE.BufferAttribute(a.array, a.itemSize, a.normalized));
      }
      if (tgt.NORMAL !== undefined) {
        hasNorm = true;
        const a = readAccessor(gltf, binBuffer, tgt.NORMAL);
        morphNorm.push(new THREE.BufferAttribute(a.array, a.itemSize, a.normalized));
      }
    }
    if (morphPos.length) {
      geo.morphAttributes.position = morphPos;
      geo.morphTargetsRelative = true;
    }
    if (hasNorm && morphNorm.length === morphPos.length) {
      geo.morphAttributes.normal = morphNorm;
    }
  }

  if (prim.indices !== undefined) {
    const idx = readAccessor(gltf, binBuffer, prim.indices);
    geo.setIndex(new THREE.BufferAttribute(idx.array, 1));
  }
  if (!geo.getAttribute('normal')) {
    geo.computeVertexNormals();
  }
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
  return geo;
}

function buildAnimations(THREE, gltf, binBuffer, nodeObjects) {
  const clips = [];
  for (let i = 0; i < (gltf.animations || []).length; i++) {
    const anim = gltf.animations[i];
    const tracks = [];
    for (const ch of (anim.channels || [])) {
      const target = ch.target || {};
      if (target.node === undefined || !nodeObjects[target.node]) continue;
      const sampler = anim.samplers[ch.sampler];
      if (!sampler) continue;

      const times = readAccessor(gltf, binBuffer, sampler.input).array;
      const vals = readAccessor(gltf, binBuffer, sampler.output).array;
      const nodeObj = nodeObjects[target.node];
      const nodeName = nodeObj.name;

      let track = null;
      if (target.path === 'translation') {
        track = new THREE.VectorKeyframeTrack(`${nodeName}.position`, times, vals);
      } else if (target.path === 'scale') {
        track = new THREE.VectorKeyframeTrack(`${nodeName}.scale`, times, vals);
      } else if (target.path === 'rotation') {
        track = new THREE.QuaternionKeyframeTrack(`${nodeName}.quaternion`, times, vals);
      } else if (target.path === 'weights') {
        // Bind facial morph weights track to skinned/morphed child mesh(es)
        const morphed = [];
        nodeObj.traverse((o) => {
          if (o.morphTargetInfluences && o.morphTargetInfluences.length) morphed.push(o);
        });
        for (const mObj of morphed) {
          tracks.push(new THREE.NumberKeyframeTrack(`${mObj.name}.morphTargetInfluences`, times, vals));
        }
      }
      if (track) tracks.push(track);
    }
    if (tracks.length) {
      clips.push(new THREE.AnimationClip(anim.name || `clip_${i}`, -1, tracks));
    }
  }
  return clips;
}

export async function loadGLB(THREE, url) {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`Failed to fetch GLB (${resp.status}): ${url}`);
  const buffer = await resp.arrayBuffer();
  const dv = new DataView(buffer);

  const magic = dv.getUint32(0, true);
  if (magic !== 0x46546C67) throw new Error(`Not a valid .glb binary file: ${url}`);
  const version = dv.getUint32(4, true);
  if (version !== 2) throw new Error(`Unsupported glTF version ${version}`);

  let jsonText = '';
  let binBuffer = new ArrayBuffer(0);
  let offset = 12;
  const totalLen = dv.getUint32(8, true);

  while (offset < totalLen) {
    const chunkLen = dv.getUint32(offset, true);
    const chunkType = dv.getUint32(offset + 4, true);
    const chunkStart = offset + 8;
    if (chunkType === 0x4E4F534A) {
      jsonText = new TextDecoder('utf-8').decode(new Uint8Array(buffer, chunkStart, chunkLen));
    } else if (chunkType === 0x004E4942) {
      binBuffer = buffer.slice(chunkStart, chunkStart + chunkLen);
    }
    offset = chunkStart + chunkLen;
  }

  const gltf = JSON.parse(jsonText);
  const decodedImages = await decodeEmbeddedImages(THREE, gltf, binBuffer);
  const materials = buildMaterials(THREE, gltf, decodedImages);

  // Identify every node index used as a skeletal joint so it becomes a genuine THREE.Bone
  const jointSet = new Set();
  for (const sk of (gltf.skins || [])) {
    for (const jIdx of (sk.joints || [])) jointSet.add(jIdx);
  }

  let triangles = 0;
  const parts = [];
  const skinnedMeshes = [];
  const morphedMeshes = [];
  const pendingSkinBindings = [];
  const meshDefs = gltf.meshes || [];

  const createMeshObject = (meshIdx, nodeName, skinIdx) => {
    const mDef = meshDefs[meshIdx];
    const prims = mDef.primitives || [];
    const targetNames = (mDef.extras && Array.isArray(mDef.extras.targetNames)) ? mDef.extras.targetNames : null;
    const defaultWeights = Array.isArray(mDef.weights) ? mDef.weights : null;
    const holder = new THREE.Group();
    holder.name = nodeName || mDef.name || `mesh_${meshIdx}`;

    prims.forEach((prim, pIdx) => {
      if (prim.mode !== undefined && prim.mode !== 4) return; // TRIANGLES only
      const geo = buildPrimitiveGeometry(THREE, gltf, binBuffer, prim);
      const baseMat = prim.material !== undefined ? materials[prim.material] : materials[0];
      const mat = baseMat.clone();
      if (geo.getAttribute('color')) mat.vertexColors = true;

      const isSkinned = skinIdx !== undefined && geo.getAttribute('skinIndex') && geo.getAttribute('skinWeight');
      const mesh = isSkinned ? new THREE.SkinnedMesh(geo, mat) : new THREE.Mesh(geo, mat);
      const partName = prims.length === 1
        ? (mat.name && mat.name !== 'default' ? `${holder.name}_${mat.name}` : holder.name)
        : `${holder.name}_${mat.name || pIdx}`;
      mesh.name = partName;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.frustumCulled = !isSkinned; // Skinned animations can move outside bind-pose bounding box
      mesh.userData.pbrMaterial = mat;
      mesh.userData.partIndex = parts.length;
      mesh.userData.isSkinned = isSkinned;

      // Wire morph target dictionary & initial influences
      if (geo.morphAttributes.position && geo.morphAttributes.position.length) {
        mesh.updateMorphTargets();
        const names = (prim.extras && Array.isArray(prim.extras.targetNames))
          ? prim.extras.targetNames
          : targetNames;
        if (names && names.length) {
          mesh.morphTargetDictionary = {};
          names.forEach((nm, mi) => {
            if (mi < mesh.morphTargetInfluences.length) mesh.morphTargetDictionary[nm] = mi;
          });
        }
        if (defaultWeights) {
          defaultWeights.forEach((wVal, mi) => {
            if (mi < mesh.morphTargetInfluences.length) mesh.morphTargetInfluences[mi] = wVal;
          });
        }
        morphedMeshes.push(mesh);
      }

      if (isSkinned) {
        skinnedMeshes.push(mesh);
        pendingSkinBindings.push({ mesh, skinIdx });
      }
      parts.push(mesh);

      const idxAttr = geo.getIndex();
      const posAttr = geo.getAttribute('position');
      triangles += idxAttr ? Math.round(idxAttr.count / 3) : (posAttr ? Math.round(posAttr.count / 3) : 0);

      holder.add(mesh);
    });
    return holder;
  };

  const nodeDefs = gltf.nodes || [];
  const usedNames = new Set();
  const nodeObjects = nodeDefs.map((n, idx) => {
    let objName = n.name || `node_${idx}`;
    if (usedNames.has(objName)) objName = `${objName}_${idx}`;
    usedNames.add(objName);

    let obj;
    if (jointSet.has(idx) && n.mesh === undefined) {
      obj = new THREE.Bone();
    } else if (n.mesh !== undefined) {
      obj = createMeshObject(n.mesh, objName, n.skin);
    } else {
      obj = new THREE.Group();
    }
    obj.name = objName;
    if (n.matrix) {
      const m4 = new THREE.Matrix4().fromArray(n.matrix);
      m4.decompose(obj.position, obj.quaternion, obj.scale);
    } else {
      if (n.translation) obj.position.fromArray(n.translation);
      if (n.rotation) obj.quaternion.fromArray(n.rotation);
      if (n.scale) obj.scale.fromArray(n.scale);
    }
    return obj;
  });

  nodeDefs.forEach((n, idx) => {
    if (n.children) {
      for (const cIdx of n.children) {
        if (nodeObjects[cIdx]) nodeObjects[idx].add(nodeObjects[cIdx]);
      }
    }
  });

  const root = new THREE.Group();
  root.name = 'GLB_Root';
  const sceneIdx = gltf.scene !== undefined ? gltf.scene : 0;
  const sceneDef = (gltf.scenes || [])[sceneIdx];
  if (sceneDef && sceneDef.nodes) {
    for (const nIdx of sceneDef.nodes) {
      if (nodeObjects[nIdx]) root.add(nodeObjects[nIdx]);
    }
  } else {
    nodeObjects.forEach((obj) => {
      if (!obj.parent) root.add(obj);
    });
  }

  root.updateMatrixWorld(true);

  // Bind THREE.Skeleton instances to every SkinnedMesh using glTF inverseBindMatrices
  const skeletons = [];
  for (const { mesh, skinIdx } of pendingSkinBindings) {
    const skDef = (gltf.skins || [])[skinIdx];
    if (!skDef || !skDef.joints || !skDef.joints.length) continue;
    const bones = skDef.joints.map((jIdx) => nodeObjects[jIdx]);
    const boneInverses = [];
    if (skDef.inverseBindMatrices !== undefined) {
      const acc = readAccessor(gltf, binBuffer, skDef.inverseBindMatrices);
      for (let b = 0; b < bones.length; b++) {
        const m = new THREE.Matrix4().fromArray(acc.array, b * 16);
        boneInverses.push(m);
      }
    } else {
      for (let b = 0; b < bones.length; b++) {
        boneInverses.push(new THREE.Matrix4().copy(bones[b].matrixWorld).invert());
      }
    }
    const skeleton = new THREE.Skeleton(bones, boneInverses);
    mesh.bind(skeleton, mesh.matrixWorld);
    skeletons.push(skeleton);
  }

  // Collect all bones & morph names for easy inspection/lip-sync binding
  const bones = nodeObjects.filter((o) => o.isBone);
  const morphNames = Array.from(
    new Set(morphedMeshes.flatMap((m) => Object.keys(m.morphTargetDictionary || {})))
  );

  const box = new THREE.Box3().setFromObject(root);
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);

  const animations = buildAnimations(THREE, gltf, binBuffer, nodeObjects);

  return {
    scene: root,
    animations,
    parts,
    skinnedMeshes,
    morphedMeshes,
    skeletons,
    bones,
    meta: {
      triangles,
      meshes: parts.length,
      skinned: skinnedMeshes.length > 0,
      boneCount: bones.length,
      boneNames: bones.map((b) => b.name),
      morphNames,
      clipNames: animations.map((c) => c.name),
      partNames: parts.map((p) => p.name),
      box,
      size,
      center,
    },
  };
}

// Normalizes a loaded GLB so its largest dimension equals targetSize,
// centered on X/Z with base sitting cleanly on y = 0, and records
// per-part explode directions for deterministic 3D teardowns (non-skinned props only).
export function fitModelToStage(THREE, root, parts, targetSize = 2.6) {
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);

  const maxDim = Math.max(size.x, size.y, size.z, 0.001);
  const scale = targetSize / maxDim;

  const wrapper = new THREE.Group();
  wrapper.name = 'HeroStageRoot';
  root.scale.multiplyScalar(scale);
  root.position.set(
    -center.x * scale,
    -box.min.y * scale,
    -center.z * scale
  );
  wrapper.add(root);
  wrapper.updateMatrixWorld(true);

  const fitBox = new THREE.Box3().setFromObject(wrapper);
  const fitCenter = new THREE.Vector3();
  const fitSize = new THREE.Vector3();
  fitBox.getCenter(fitCenter);
  fitBox.getSize(fitSize);

  const invScale = 1 / scale;
  parts.forEach((mesh, idx) => {
    if (mesh.userData.isSkinned) return; // Never explode rigged character meshes!
    const pBox = new THREE.Box3().setFromObject(mesh);
    const pCenter = new THREE.Vector3();
    pBox.getCenter(pCenter);
    const dir = pCenter.clone().sub(fitCenter);
    if (dir.lengthSq() < 0.0004) {
      const ang = (idx * 2.399963) % (Math.PI * 2);
      dir.set(Math.cos(ang), 0.55 + (idx % 3) * 0.2, Math.sin(ang));
    } else {
      dir.normalize();
      dir.y = Math.max(dir.y, 0.14);
      dir.normalize();
    }
    mesh.userData.restPos = mesh.position.clone();
    mesh.userData.explodeVec = dir.multiplyScalar(invScale);
    mesh.userData.worldRestCenter = pCenter.clone();
  });

  return { wrapper, fitBox, fitCenter, fitSize, scale };
}
