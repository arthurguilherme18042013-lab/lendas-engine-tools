"""Street furniture, hand-built scenery and surface shaders for studio.py."""
import math
import random
import bpy
from mathutils import Vector


def surface(mat, name, rgba, paint):
    tree = mat.node_tree
    node = tree.nodes.get("Principled BSDF")
    if name in (paint, "glass", "slate", "blue"):
        node.inputs["Coat Weight"].default_value = .8
        node.inputs["Coat Roughness"].default_value = .09
        node.inputs["Metallic"].default_value = .46
        node.inputs["Roughness"].default_value = .18
    if name in ("lamp", "red", "violet"):
        node.inputs["Emission Color"].default_value = rgba
        node.inputs["Emission Strength"].default_value = 5
    if name in ("road", "sand", "sea", "surf", "ivory"):
        coords = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = {"road":26,"sand":14,"ivory":6}.get(name,1.5)
        noise.inputs["Detail"].default_value = 4
        tree.links.new(coords.outputs["Object"],noise.inputs["Vector"])
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        for stop, strength in zip(ramp.color_ramp.elements, (.32,1.45)):
            stop.color = [v*strength for v in rgba[:3]] + [1]
        tree.links.new(noise.outputs["Fac"],ramp.inputs["Fac"])
        tree.links.new(ramp.outputs[0],node.inputs["Base Color"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .24
        bump.inputs["Distance"].default_value = .012 if name=="road" else .06
        tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        tree.links.new(bump.outputs[0],node.inputs["Normal"])


def tube(batch, start, end, radius, color, sides=8):
    start, end = Vector(start), Vector(end)
    rotation = (end-start).to_track_quat("Z","Y")
    edge = [rotation @ Vector((math.cos(i*math.tau/sides)*radius,
                               math.sin(i*math.tau/sides)*radius,0)) for i in range(sides)]
    for a,b in zip(edge,edge[1:]+edge[:1]):
        batch.poly([start+a,start+b,end+b,end+a], color)
    batch.poly([end+p for p in edge],color)
    batch.poly([start+p for p in reversed(edge)],color)


def lettering(text, pos, rotation, size, mat, parent=None):
    curve = bpy.data.curves.new("Lettering","FONT")
    curve.body = text
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size
    curve.extrude = .003
    curve.materials.append(mat)
    obj = bpy.data.objects.new(text,curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = pos
    obj.rotation_euler = rotation


def coast_detail(b, end, mats, seed):
    r = random.Random(seed+15)
    for index in range(-48*4,end*4):
        for lane in range(3):
            def pt(i,width):
                return (i/4,-10.2-lane*1.75+.53*math.sin(i*.26)+width,.106)
            b.poly([pt(index,0),pt(index+1,0),pt(index+1,.48),pt(index,.48)],"slate")
    for x in range(-39,end,22):
        tube(b,(x,-9.35,0),(x,-9.35,6.1),.085,"slate")
        tube(b,(x,-9.35,5.55),(x,-6.7,6.8),.06,"slate")
        b.box(x,-6.6,6.8,.41,1,.11,"slate")
        b.box(x,-6.6,6.73,.33,.95,.04,"lamp")
        for j in range(4):
            b.box(x+2,-13.1+.14*j,.58,2,.125,.09,"bark")
            b.box(x+2,-13.17,.75+j*.135,2,.075,.11,"bark")
        for dx in [1.28,2.72]:
            b.box(x+dx,-12.9,.32,.12,.59,.48,"slate")
        b.box(x+4,8.18,.39,7,1.4,.55,"stone")
        for j in range(35):
            p = Vector((x+r.uniform(.65,7.35),8.18+r.uniform(-.55,.55),.64))
            for i in range(6):
                a = i*math.pi/3 + j
                dx,dy = math.cos(a),math.sin(a)
                tip = p+Vector((.38*dx,.38*dy,r.uniform(.33,1.15)))
                mid = p.lerp(tip,.6)+Vector((0,0,.15))
                side = Vector((dy,-dx,0))*.12
                b.poly([p,mid-side,tip,mid+side],r.choice(["leaf","palm","mint"]))
    for i in range(3):
        ridge = []
        for j in range(101):
            y = j*5-215
            h = 10+14*i+17*math.sin(.061*y+i)+9*math.sin(.17*y)+r.random()*5
            ridge.append([(end+5+40*i,y,-1),(end+37+40*i,y,max(4,h))])
        for p,q in zip(ridge,ridge[1:]):
            b.poly([p[0],p[1],q[1],q[0]],["ridge","haze","mist"][i])


def storefront(b,x,y,w,d,style,mats):
    face = y-d/2
    b.box(x,face-.12,2.94,w-.3,.18,.93,"slate")
    sign = ["CAFÉ   ATLÂNTICO","ORLA    86","GALERIA   SUL","MARÉ   ALTA"][style]
    lettering(sign,(x,face-.24,2.94),(math.pi/2,0,0),.55,mats["lamp"])
    for side in [-1,1]:
        for j in range(5):
            b.box(x+side*(w/2-.15-j*.23),face-.2,1.85,.12,.35,3.45,"bark")
        b.box(x+side*2.75,face-.23,2.36,4.8,.12,.06,"lamp")


def rear(b):
    for side in [-1,1]:
        for y,r in [(.68,.146),(.38,.117)]:
            for x,scale,color in [(-2.29,1.12,"rubber"),(-2.30,1,"red"),(-2.31,.69,"rubber"),
                                  (-2.32,.45,"slate")]:
                tube(b,(x+.02,y*side,.733),(x,y*side,.733),scale*r,color,32)
        for y in [.63,.78]:
            tube(b,(-2.05,y*side,.25),(-2.39,y*side,.25),.071,"chrome",20)
            tube(b,(-2.39,y*side,.25),(-2.397,y*side,.25),.057,"rubber",20)

    b.box(-2.3,0,.48,.075,.52,.155,"foam")
    b.box(-2.341,0,.54,.01,.52,.025,"cobalt")
    for j in range(-3,4):
        b.box(-2.18,j*.14,.23,.34,.028,.14,"rubber")
