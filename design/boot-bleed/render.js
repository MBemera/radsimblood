// Baku scene: glossy blood over a transparent film. Material and lights follow
// the blood-drip-video skill. Run through render.sh, with field.mjs output in field/.
const w = 800, h = 450, A = 19.2, B = 10.8
const [first, last, step] = fs.read('range.txt').trim().split(' ').map(Number)
const S = C.scene
for (const o of [...D.objects]) D.objects.remove(o)
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = 6; S.cycles.use_denoising = true
S.cycles.max_bounces = 1; S.cycles.glossy_bounces = 1; S.cycles.diffuse_bounces = 0; S.cycles.transparent_max_bounces = 4
S.render.film_transparent = true; S.render.resolution_x = 960; S.render.resolution_y = 540; S.render.resolution_percentage = 100
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'; S.view_settings.view_transform = 'Standard'
S.render.use_persistent_data = true

const M = D.materials.new('blood'); M.use_nodes = true
const T = M.node_tree, nd = T.nodes, P = nd.get('Principled BSDF')
P.inputs['Base Color'].default_value = [.33, .0008, .004, 1]; P.inputs['Roughness'].default_value = .13; P.inputs['IOR'].default_value = 1.42
P.inputs['Coat Weight'].default_value = .6; P.inputs['Coat Roughness'].default_value = .04
const attr = nd.new('ShaderNodeVertexColor'); attr.layer_name = 'Color'
const sep = nd.new('ShaderNodeSeparateColor'), clear = nd.new('ShaderNodeBsdfTransparent'), black = nd.new('ShaderNodeEmission')
black.inputs['Color'].default_value = [0, 0, 0, 1]; black.inputs['Strength'].default_value = 0
const under = nd.new('ShaderNodeMixShader'), mix = nd.new('ShaderNodeMixShader'), L = T.links
L.new(attr.outputs['Color'], sep.inputs[0])
L.new(sep.outputs[1], under.inputs[0]); L.new(clear.outputs[0], under.inputs[1]); L.new(black.outputs[0], under.inputs[2])
L.new(sep.outputs[0], mix.inputs[0]); L.new(under.outputs[0], mix.inputs[1]); L.new(P.outputs[0], mix.inputs[2])
L.new(mix.outputs[0], nd.get('Material Output').inputs[0])

const cam = D.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = A
const cob = D.objects.new('c', cam); cob.location = [0, 0, 20]; S.collection.objects.link(cob); S.camera = cob
function area(loc, size, energy, col = [1, 1, 1]) {
  const l = D.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = size[0]; l.size_y = size[1]; l.energy = energy; l.color = col
  const q = D.objects.new('l', l); q.location = loc; S.collection.objects.link(q)
  q.rotation_euler = new Vector(loc.map(v => -v)).to_track_quat('-Z', 'Y').to_euler()
}
area([-9, 9, 9], [4, 12], 1100); area([13, 5, 8], [2, 10], 500, [1, .85, .8]); area([0, 14, 6], [22, 2], 600)
const wd = D.worlds.new('w'); S.world = wd; wd.use_nodes = true
const bg = wd.node_tree.nodes.get('Background'); bg.inputs[0].default_value = [.5, .42, .45, 1]; bg.inputs[1].default_value = .12

const quads = (w - 1) * (h - 1), face_vertices = new Int32Array(quads * 4), face_sizes = new Int32Array(quads).fill(4)
for (let j = 0, k = 0; j < h - 1; j++) for (let i = 0; i < w - 1; i++) {
  const p = j * w + i; face_vertices[k++] = p + w; face_vertices[k++] = p + w + 1; face_vertices[k++] = p + 1; face_vertices[k++] = p }
const me = D.meshes.new('b'), ob = D.objects.new('b', me); S.collection.objects.link(ob); me.materials.append(M)
const positions = new Float32Array(w * h * 3), colors = new Float32Array(w * h * 4)
for (let f = first; f <= last; f += step) {
  const id = String(f).padStart(3, '0'), b = fs.read_bytes(`field/${id}.bin`), v = new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4)
  for (let j = 0, p = 0; j < h; j++) for (let i = 0; i < w; i++, p++) {
    positions[p * 3] = ((i + .5) / w - .5) * A * 1.004; positions[p * 3 + 1] = (.5 - (j + .5) / h) * B * 1.004; positions[p * 3 + 2] = v[p * 3]
    colors[p * 4] = v[p * 3 + 1]; colors[p * 4 + 1] = v[p * 3 + 2]; colors[p * 4 + 3] = 1 }
  await bulk.mesh_upload({ object: 'b', positions, face_vertices, face_sizes, colors, color_domain: 'POINT' })
  ob.data.shade_smooth()
  await ba.render.frame({ path: `${fs.read('out.txt').trim()}/${id}.png`, attach: 'none' })
}
return { layers: [...ob.data.color_attributes].map(a => a.name), first, last }
