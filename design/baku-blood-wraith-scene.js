import { Vector } from 'mathutils';

// ── helpers ────────────────────────────────────────────────────────────────
const S = C.scene;
S.render.engine = 'BLENDER_EEVEE';
S.eevee.taa_render_samples = 48;
S.render.resolution_x = 768;
S.render.resolution_y = 768;
S.render.resolution_percentage = 100;
S.render.film_transparent = false;
S.view_settings.view_transform = 'AgX';
S.view_settings.look = 'AgX - Medium High Contrast';
S.view_settings.exposure = -0.25;

const mat = (name, color, opts = {}) => {
  const m = D.materials.new(name);
  m.use_nodes = true;
  const b = m.node_tree.nodes.get('Principled BSDF');
  b.inputs.get('Base Color').default_value = [color[0], color[1], color[2], 1];
  b.inputs.get('Roughness').default_value = opts.rough ?? 0.3;
  b.inputs.get('Metallic').default_value = opts.metal ?? 0.0;
  if (opts.spec !== undefined) b.inputs.get('Specular IOR Level').default_value = opts.spec;
  if (opts.emission !== undefined) {
    b.inputs.get('Emission Color').default_value = [opts.emission[0], opts.emission[1], opts.emission[2], 1];
    b.inputs.get('Emission Strength').default_value = opts.emission_strength ?? 2.0;
  }
  if (opts.subsurface !== undefined) b.inputs.get('Subsurface Weight').default_value = opts.subsurface;
  if (opts.coat !== undefined) b.inputs.get('Coat Weight').default_value = opts.coat;
  return m;
};

const M_OBSIDIAN = mat('ObsidianCloak', [0.018, 0.006, 0.009], { rough: 0.32, metal: 0.25, spec: 0.7 });
const M_BLOOD = mat('ArterialBlood', [0.36, 0.008, 0.018], { rough: 0.06, spec: 0.95, coat: 0.8, subsurface: 0.15 });
const M_BLOOD_DARK = mat('ClottedBlood', [0.12, 0.003, 0.008], { rough: 0.18, spec: 0.75, coat: 0.4 });
const M_EYE = mat('BloodGlowEyes', [0.75, 0.01, 0.02], { rough: 0.1, emission: [1.0, 0.015, 0.025], emission_strength: 6.5 });
const M_GLOW = mat('CrimsonEmber', [0.7, 0.01, 0.02], { rough: 0.2, emission: [1.0, 0.02, 0.035], emission_strength: 2.4 });
const M_FANG = mat('BoneFang', [0.82, 0.74, 0.70], { rough: 0.35, spec: 0.5 });
const M_FLOOR = mat('BloodPool', [0.16, 0.004, 0.01], { rough: 0.08, spec: 0.9, coat: 0.6 });

const add_mesh = (kind, params, name, material, opts = {}) => {
  bpy.ops.mesh[kind](params);
  const ob = C.active_object;
  ob.name = name;
  if (opts.scale) ob.scale = opts.scale;
  if (opts.rot) ob.rotation_euler = opts.rot;
  if (material) ob.data.materials.append(material);
  if (opts.smooth) ob.data.shade_smooth(); else ob.data.shade_flat();
  return ob;
};

// ── backdrop / floor ────────────────────────────────────────────────────────
const floor = add_mesh('primitive_plane_add', {size: 16, location: [0, 0, -0.72]}, 'BloodMirrorFloor', M_FLOOR);
const puddle = add_mesh('primitive_uv_sphere_add', {radius: 1.0, location: [0, 0.15, -0.68]}, 'BloodPoolPuddle', M_BLOOD, {scale: [1.9, 1.35, 0.08], smooth: true});

// ── hooded sanguine wraith (blood-drop character) ──────────────────────────
const root = D.objects.new('BloodWraith_Root', null);
C.scene.collection.objects.link(root);

const parent = (ob) => { ob.parent = root; return ob; };

// outer pointed hood / cloak silhouette
parent(add_mesh('primitive_cone_add', {vertices: 12, radius1: 1.08, radius2: 0.02, depth: 1.55, location: [0, 0.08, 1.55]}, 'HoodPeak', M_OBSIDIAN, {scale: [1.0, 0.72, 1.0], smooth: false}));
parent(add_mesh('primitive_ico_sphere_add', {subdivisions: 2, radius: 0.95, location: [0, 0.08, 0.78]}, 'HoodMantle', M_OBSIDIAN, {scale: [1.02, 0.78, 1.25], smooth: false}));
// flared hem shoulders
parent(add_mesh('primitive_cone_add', {vertices: 16, radius1: 1.18, radius2: 0.66, depth: 0.7, location: [0, 0.1, 0.02]}, 'CloakHem', M_OBSIDIAN, {scale: [1.0, 0.74, 1.0], smooth: false}));

// crimson faceted blood-drop core / face
parent(add_mesh('primitive_ico_sphere_add', {subdivisions: 1, radius: 0.72, location: [0, -0.16, 1.02]}, 'BloodDropGEM', M_BLOOD, {scale: [0.86, 0.58, 1.02], smooth: false}));
parent(add_mesh('primitive_cone_add', {vertices: 7, radius1: 0.56, radius2: 0.012, depth: 0.82, location: [0, -0.14, 1.74]}, 'BloodDropTip', M_BLOOD, {scale: [0.9, 0.62, 1.0], smooth: false}));

// obsidian visor mask
parent(add_mesh('primitive_uv_sphere_add', {radius: 0.42, location: [0, -0.48, 1.12]}, 'ObsidianVisor', M_OBSIDIAN, {scale: [1.05, 0.24, 0.78], smooth: true}));

// glowing arterial eyes (slanted)
parent(add_mesh('primitive_uv_sphere_add', {radius: 0.095, location: [-0.2, -0.605, 1.2]}, 'EyeLeft', M_EYE, {scale: [1.55, 0.42, 0.62], rot: [0, 0, -0.32], smooth: true}));
parent(add_mesh('primitive_uv_sphere_add', {radius: 0.095, location: [0.2, -0.605, 1.2]}, 'EyeRight', M_EYE, {scale: [1.55, 0.42, 0.62], rot: [0, 0, 0.32], smooth: true}));

// bleeding eye trails (graphical bleed streaks running down the face)
parent(add_mesh('primitive_cylinder_add', {vertices: 8, radius: 0.018, depth: 0.5, location: [-0.2, -0.59, 0.96]}, 'BleedTrailLeft', M_GLOW, {rot: [0.06, 0, 0], smooth: true}));
parent(add_mesh('primitive_cylinder_add', {vertices: 8, radius: 0.016, depth: 0.42, location: [0.2, -0.59, 1.0]}, 'BleedTrailRight', M_GLOW, {rot: [0.06, 0, 0], smooth: true}));
parent(add_mesh('primitive_uv_sphere_add', {radius: 0.045, location: [-0.2, -0.57, 0.69]}, 'BleedDropLeft', M_GLOW, {scale: [1, 0.7, 1.25], smooth: true}));
parent(add_mesh('primitive_uv_sphere_add', {radius: 0.04, location: [0.2, -0.57, 0.78]}, 'BleedDropRight', M_GLOW, {scale: [1, 0.7, 1.25], smooth: true}));

// fangs / blood-dipped mouth
parent(add_mesh('primitive_cone_add', {vertices: 6, radius1: 0.075, radius2: 0.004, depth: 0.28, location: [-0.13, -0.60, 0.78]}, 'FangLeft', M_FANG, {rot: [3.14159, 0, 0], smooth: false}));
parent(add_mesh('primitive_cone_add', {vertices: 6, radius1: 0.075, radius2: 0.004, depth: 0.34, location: [0.13, -0.60, 0.75]}, 'FangRight', M_FANG, {rot: [3.14159, 0, 0], smooth: false}));

// chest blood-drop sigil
parent(add_mesh('primitive_uv_sphere_add', {radius: 0.16, location: [0, -0.66, 0.38]}, 'SigilDrop', M_EYE, {scale: [0.78, 0.35, 1.1], smooth: true}));
parent(add_mesh('primitive_cone_add', {vertices: 8, radius1: 0.12, radius2: 0.005, depth: 0.2, location: [0, -0.66, 0.55]}, 'SigilDropTip', M_EYE, {scale: [1, 0.6, 1], smooth: true}));

// dripping blood from hood hem (graphical bleed)
const drips = [
  [-0.82, 0.02, -0.18, 0.05, 0.46], [-0.62, -0.04, -0.34, 0.035, 0.72],
  [-0.42, 0.0, -0.48, 0.042, 0.55], [0.58, -0.05, -0.42, 0.038, 0.82],
  [0.78, 0.0, -0.26, 0.052, 0.54], [0.34, 0.03, -0.56, 0.03, 0.40],
];
for (let i = 0; i < drips.length; i++) {
  const [x, y, z, r, len] = drips[i];
  parent(add_mesh('primitive_uv_sphere_add', {radius: r * 2.6, location: [x, y, z]}, 'HemDripBlob' + i, M_BLOOD, {scale: [0.55, 0.55, len / (r * 5.2)], smooth: true}));
  parent(add_mesh('primitive_uv_sphere_add', {radius: r * 1.9, location: [x, y, z - len * 0.48]}, 'HemDripDrop' + i, M_BLOOD, {smooth: true}));
}

// floating blood droplets around character (bleeding aura)
const floats = [
  [-1.42, -0.2, 1.45, 0.075], [1.36, -0.1, 1.12, 0.055], [-1.22, 0.1, 0.46, 0.05],
  [1.5, 0.0, 0.68, 0.07], [0.98, -0.2, 1.88, 0.042], [-0.95, -0.2, 1.95, 0.04],
];
for (let i = 0; i < floats.length; i++) {
  const [x, y, z, r] = floats[i];
  add_mesh('primitive_uv_sphere_add', {radius: r, location: [x, y, z]}, 'BloodOrb' + i, M_BLOOD, {scale: [1, 1, 1.25], smooth: true});
  add_mesh('primitive_cone_add', {vertices: 8, radius1: r * 0.96, radius2: 0.002, depth: r * 2.3, location: [x, y, z + r * 1.9]}, 'BloodOrbTip' + i, M_BLOOD, {smooth: true});
}

// ── world, camera, lights ───────────────────────────────────────────────────
const world = D.worlds.new('BloodWorld');
S.world = world;
world.use_nodes = true;
const bg = world.node_tree.nodes.get('Background');
bg.inputs.get('Color').default_value = [0.012, 0.002, 0.004, 1];
bg.inputs.get('Strength').default_value = 0.35;

const cam_data = D.cameras.new('BloodCam');
const cam = D.objects.new('BloodCam', cam_data);
C.scene.collection.objects.link(cam);
cam.location = [0, -4.35, 1.38];
const cam_target = new Vector([0, 0, 1.05]);
cam.rotation_euler = cam_target.sub(cam.location ? new Vector(cam.location) : cam_target).to_track_quat('-Z', 'Y').to_euler();
cam_data.lens = 58;
S.camera = cam;

const add_light = (name, kind, loc, target, color, energy, size) => {
  const ld = D.lights.new(name, kind);
  ld.energy = energy;
  ld.color = color;
  if (size !== undefined) { ld.shape = 'DISK'; ld.size = size; }
  const lo = D.objects.new(name, ld);
  C.scene.collection.objects.link(lo);
  lo.location = loc;
  const t = new Vector(target);
  lo.rotation_euler = t.sub(new Vector(loc)).to_track_quat('-Z', 'Y').to_euler();
  return lo;
};

add_light('KeyCrimson', 'AREA', [-2.6, -3.0, 2.8], [0, 0, 1.0], [1.0, 0.16, 0.2], 520, 2.2);
add_light('RimPlasma', 'AREA', [2.4, 2.2, 2.5], [0, 0, 1.1], [1.0, 0.45, 0.36], 780, 1.8);
add_light('BackBlue', 'AREA', [-1.8, 2.6, 1.6], [0, 0, 1.0], [0.45, 0.1, 0.16], 420, 1.6);
add_light('EyeGlowSpot', 'SPOT', [0, -3.2, 1.2], [0, -0.4, 1.1], [1.0, 0.07, 0.09], 240, undefined);
add_light('LowFill', 'AREA', [0, -2.6, -0.2], [0, 0, 0.5], [0.55, 0.05, 0.08], 180, 2.5);

return {ok: true, objects: D.objects.length};
