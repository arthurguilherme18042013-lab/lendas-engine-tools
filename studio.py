"""Generate a standalone Blender driving scene. See README for CLI usage."""
import argparse
import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from details import rear, lettering, coast_detail, storefront, surface
from coast import drive, lots, shore

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--seed", type=int, default=86)
parser.add_argument("--blocks", type=int, choices=range(3, 13), default=5)
parser.add_argument("--paint", choices=["cobalt","mango", "lagoon", "cherry"], default="cobalt")
parser.add_argument("--wing", action="store_true")
parser.add_argument("--no-slide", action="store_true")
parser.add_argument("--grip", type=float, default=1)
parser.add_argument("--camera", choices=["chase", "crane", "side"], default="crane")
parser.add_argument("--preview", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
if not bpy.app.background or not .5 <= args.grip <= 1.5:
    parser.error("Run in background mode and use grip 0.5 to 1.5")
args.out = args.out.resolve()
args.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = random.Random(args.seed)
palette = dict(mango="ff5317", lagoon="07b4c1", cherry="b20f44",
               road="303844", sand="f8ce91", sea="0296aa", surf="88e2d6",
               foam="fff8dc", slate="162536", glass="245371", blue="4986a2",
               coral="eb8057", mint="82c6bd", ivory="f2e1c2", gold="ffb833",
               bark="88503d", palm="12634c", leaf="53a844", rubber="121522",
               chrome="9eafbc", red="ff1a33", stone="acb2b6", cycle="cd4731")
palette.update(cobalt="154de8",lamp="ffcc83",ridge="2c534b",haze="587477",mist="8da1ae")
materials = {}
for name, color in palette.items():
    mat = bpy.data.materials.new(name)
    rgba = [max(.001, (v/255)**2.2) for v in bytes.fromhex(color)] + [1]
    mat.diffuse_color = rgba
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = rgba
    shader.inputs["Roughness"].default_value = .2 if name in ("glass","sea","chrome",args.paint) else .67
    if name == "chrome":
        shader.inputs["Metallic"].default_value = .7
    surface(mat,name,rgba,args.paint)
    materials[name] = mat


class Batch:
    """Combine static features into one mesh per district or moving part."""
    def __init__(self):
        self.vertices, self.faces, self.colors = [], [], []

    def poly(self, points, color):
        i = len(self.vertices)
        self.vertices.extend(points)
        self.faces.append(tuple(range(i, i+len(points))))
        self.colors.append(color)

    def box(self, x, y, z, w, d, h, color):
        p = [(x+i*w/2, y+j*d/2, z+k*h/2) for k in (-1,1)
             for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.poly([p[i] for i in face], color)

    def build(self, name, parent=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.parent = parent
        slots = {}
        for color in dict.fromkeys(self.colors):
            slots[color] = len(slots)
            mesh.materials.append(materials[color])
        mesh.polygons.foreach_set("material_index", [slots[c] for c in self.colors])
        return obj


ground = Batch()
box = ground.box
end = args.blocks*72 - 48
length = end + 48
for y, width, z, color in [(0,14,0,"road"),(45,76,.12,"ivory"),
                             (-8,2,.04,"cycle"),(-12,6,.1,"ivory")]:
    box(end/2-24,y,z-.2,length,width,.4,color)
for x in range(-48,end,6):
    for y in [-3.5,3.5]:
        box(x,y,.006,3,.12,.01,"foam")
for y in [-6.7,-.12,.12,6.7,-8]:
    box(end/2-24,y,.006 if y>-7 else .05,length,.09,.01,"gold" if abs(y)<1 else "foam")
for x in range(-48,end,72):
    box(x+2,45,.124,9,76,.005,"road")
    for j in range(-6,7):
        box(x+2,j,.012,3,.48,.01,"foam")
for x in range(-48,end):
    def profile(u):
        v = shore(u) + .32*math.sin(u*.8)
        return [(u,y,z) for y,z in [(-400,-.4),(v-10,-.4),(v-1,-.4),(v,-.39),(-15,.09)]]
    left, right = profile(x), profile(x+1)
    for j, color in enumerate(["sea","surf","foam","sand"]):
        ground.poly([left[j],right[j],right[j+1],left[j+1]],color)
coast_detail(ground,end,materials,args.seed)
ground.build("01 | Avenida")

city = Batch()
for x,y,w,d,floors,style in lots(args.seed,args.blocks):
    trim = ["ivory","mint","coral","stone"][style]
    city.box(x,y,2.1,w,d,4,"slate")
    for dx in range(-5,6,2):
        city.box(x+dx,y-d/2-.05,1.85,1.8,.1,3.2,"blue")
    city.box(x,y-d/2-.65,3.6,w,1.6,.22,trim)
    if y==25: storefront(city,x,y,w,d,style,materials)
    for i in range(floors):
        h = 4.1+i*3
        city.box(x,y,h+1.5,w,d,3,rng.choice(["glass","glass","blue"]))
        city.box(x,y,h,w+1,d+1,.28,trim)
        for dx in [-1,1]:
            city.box(x+dx*w/2,y,h+1.5,.22,d+.15,3,"glass")
            for j in range(-6,7,3):
                city.box(x+dx*(w/2+.18),y+j,h+1.5,.22,.25,3,trim)
        for j in range(-6,7,2):
            city.box(x+j,y-d/2-.08,h+1.5,.14,.22,3,"ivory" if style==0 else "slate")
        if style == 3:
            for j in range(-6,7,3):
                city.box(x+j,y-d/2-.4,h+1.5,.34,.85,3,"bark")
        if style in (1,2):
            city.box(x,y-d/2-.65,h+.46,w,.16,.9,trim)
    city.box(x,y,h+3,w+1,d+1,.45,trim)
    city.box(x,y,h+4,w*.48,d*.6,2,trim)
city.build("02 | Skyline")

plants = Batch()
for x in range(-42,end,11):
    height = rng.uniform(5,8)
    plants.box(x,-14,height/2,.32,.32,height,"bark")
    for j in range(13):
        a = j*2.4
        reach = rng.uniform(2,3.6)
        def frond(t, side):
            width = .55*math.sin(t*math.pi)*side
            return (x+math.cos(a)*reach*t-math.sin(a)*width,
                    -14+math.sin(a)*reach*t+math.cos(a)*width,
                    height+3*t-4*t*t+.8*(j%3)*t-.24*abs(side))
        for k in range(6):
            for side in [-1,1]:
                pts = [frond(k/6,0),frond((k+1)/6,0),
                       frond((k+.95)/6,side),frond((k+.05)/6,side)]
                plants.poly(pts if side==1 else pts[::-1], "palm" if j%2 else "leaf")
plants.build("03 | Palmeiras")

body = Batch()
paint = args.paint
def shell(rings, color):
    layers = [[(x0,-w,z),(x1,-w,z),(x1,w,z),(x0,w,z)] for x0,x1,w,z in rings]
    body.poly(layers[0][::-1], color)
    for low,high in zip(layers,layers[1:]):
        for j in range(4):
            body.poly([low[j-1],low[j],high[j],high[j-1]],color)
    body.poly(layers[-1], color)

shell([(-2.13,2.16,.89,.24),(-2.23,2.23,.94,.51),
       (-2.22,2.22,.93,.79),(-2.16,1.25,.88,.94)],paint)
shell([(-1.74,1.28,.867,.925),(-.95,.48,.71,1.448)],"slate")
shell([(-1,.53,.73,1.43),(-.89,.42,.67,1.485)],paint)
body.box(2.235,0,.56,.05,1.05,.24,"rubber")
body.box(-2.24,0,.72,.05,1.72,.22,"slate")
body.box(-2.24,0,.48,.065,.45,.135,"foam")
for sign in [-1,1]:
    body.box(sign*2.24,0,.4,.09,1.9,.16,"rubber")


    body.box(2.24,sign*.61,.76,.05,.52,.14,"foam")
    body.poly([(-.52,sign*.873,.92),(-.41,sign*.873,.92),
               (-.41,sign*.72,1.44),(-.52,sign*.72,1.44)][::sign],"rubber")
    body.box(-.16,sign*.94,.26,2.02,.12,.12,"slate")
    body.box(-.16,sign*.94,.34,2.02,.14,.065,paint)
    for axle in [-1.5,1.2]:
        for k in range(32):
            def arch(i, radius, width):
                a = -.32 + (math.pi+.64)*i/32
                return (axle+radius*math.cos(a),sign*width,.36+radius*math.sin(a))
            for r1,w1,r2,w2,color in [(.37,.94,.37,1.015,"rubber"),
                                      (.37,1.015,.411,1.015,paint),
                                      (.411,1.015,.48,.91,paint)]:
                body.poly([arch(k,r1,w1),arch(k+1,r1,w1),
                           arch(k+1,r2,w2),arch(k,r2,w2)][::sign],color)
    body.box(.3,sign*.941,.62,.015,.012,.5,"slate")
    body.box(-.25,sign*.94,.8,.21,.04,.045,"chrome")
    body.box(.9,sign*.99,1.04,.24,.32,.11,paint)
    if args.wing:
        body.box(-1.9,sign*.57,1.1,.1,.08,.42,"slate")
if args.wing:
    body.box(-1.9,0,1.34,.35,2,.09,"slate")
    for side in [-1,1]:
        body.box(-1.9,side*.996,1.34,.4,.035,.16,paint)
for k in range(1,9):
    t = k/10
    body.box(-1.747+.79*t,0,.925+.523*t,.01,1.62-.3*t,.005,"rubber")
body.box(-2.13,0,.37,.21,1.83,.19,paint)
body.box(-2.14,0,.268,.27,1.87,.058,"slate")
rear(body)
car = body.build("04 | Coupe")
bm = bmesh.new()
bm.from_mesh(car.data)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
bm.to_mesh(car.data)
bm.free()
bevel = car.modifiers.new("Edge highlights","BEVEL")
bevel.width = .022
bevel.segments = 3
bevel.use_clamp_overlap = True
bevel.limit_method = 'ANGLE'
bevel.angle_limit = .39
car.modifiers.new("Panel normals","WEIGHTED_NORMAL")
lettering("LND  0086",(-2.35,0,.467),(math.pi/2,0,-math.pi/2),.094,materials["slate"],car)
lettering("L E N D A S",(-2.285,0,.74),(math.pi/2,0,-math.pi/2),.057,materials["chrome"],car)
wheels = []
for x in [-1.5,1.2]:
    for side in [-1,1]:
        wheel = Batch()
        for radius,width,color in [(.36,.26,"rubber"),(.255,.28,"chrome"),(.225,.29,"slate"),(.055,.32,"chrome")]:
            def point(i, sy):
                a = i*math.pi/12
                return (radius*math.sin(a), sy*width/2, radius*math.cos(a))
            for i in range(24):
                wheel.poly([point(i,-1),point(i+1,-1),point(i+1,1),point(i,1)],color)
            for sy in [-1,1]:
                wheel.poly([point(i,sy) for i in range(24)][::-sy],color)
        for k in range(7):
            a = k*math.tau/7
            wheel.poly([(r*math.sin(a+t),side*.15,r*math.cos(a+t))
                        for r,t in [(.04,-.3),(.24,-.03),(.24,.16),(.04,.3)]][::-side],"chrome")
        obj = wheel.build("Wheel",car)
        obj.location = (x,side*.858,.36)
        wheels.append(obj)

cam = bpy.data.objects.new("Camera",bpy.data.cameras.new("Lens"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 29 if args.camera=="crane" else 36
cam.data.clip_end = 1000
scene.render.use_stamp_filename = False
scene.render.fps = 24
scene.frame_end = 145
distance = 0
for frame,x,y,yaw,speed,_ in drive(args.grip,not args.no_slide):
    car.location = (x,y,0)
    car.rotation_euler.z = yaw
    car.keyframe_insert("location",frame=frame)
    car.keyframe_insert("rotation_euler",frame=frame)
    if frame > 1:
        distance += speed/24
    for obj in wheels:
        obj.rotation_euler.y = distance/.36
        obj.keyframe_insert("rotation_euler",frame=frame)
    offset = {"crane":(-44,-47,41-frame*.065),"side":(-4,-8,1.7),
              "chase":(-7,-2.75,1.88)}[args.camera]
    cam.location = Vector((x,y*.75,0))+Vector(offset)
    aim = Vector((x+(11 if args.camera=="crane" else 1),y-(10 if args.camera=="crane" else 0),2 if args.camera=="crane" else .8))
    cam.rotation_euler = (aim-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.keyframe_insert("location",frame=frame)
    cam.keyframe_insert("rotation_euler",frame=frame)
scene.frame_set(64)
scene.world = bpy.data.worlds.new("Sky")
scene.world.use_nodes = True
tree = scene.world.node_tree
sky = tree.nodes.new("ShaderNodeTexCoord")
height = tree.nodes.new("ShaderNodeSeparateXYZ")
gradient = tree.nodes.new("ShaderNodeValToRGB")
gradient.color_ramp.elements[0].color = (1.1,.72,.52,1)
gradient.color_ramp.elements[1].color = (.13,.32,.77,1)
gradient.color_ramp.elements[1].position = .65
gradient.color_ramp.elements.new(.18).color = (.52,.7,1,1)
tree.links.new(sky.outputs["Generated"],height.inputs[0])
tree.links.new(height.outputs["Z"],gradient.inputs[0])
tree.links.new(gradient.outputs[0],tree.nodes.get("Background").inputs[0])
bpy.ops.object.light_add(type="SUN", rotation=(.92,-.8,-.21))
bpy.context.object.data.energy = 5
bpy.context.object.data.color = (1,.68,.39)
bpy.context.object.data.angle = .065
scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1024,576
scene.render.resolution_percentage = 100
scene.render.filepath = str(args.out/"coast.png")
bpy.ops.wm.save_as_mainfile(filepath=str(args.out/"coast.blend"))
if args.preview:
    bpy.ops.render.render(write_still=True)
