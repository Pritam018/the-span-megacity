"""blender -b --factory-startup -P render.py -- --quality draft --frames mid --out frames
--frames: "mid" (middle of every shot), "0-95", "0-959:2", or a comma list."""
import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from scene import look, mega, shots, traffic, world

QUALITY = {"tiny": (384, 216, 8), "draft": (640, 360, 20), "preview": (960, 540, 32),
           "final": (1920, 1080, 64), "ultra": (2560, 1440, 128)}


def parse_frames(spec):
    if spec == "mid":
        return [shots.start(i) + s["n"] // 2 for i, s in enumerate(shots.SHOTS)]
    out = []
    for part in spec.split(","):
        span, _, step = part.partition(":")
        a, _, b = span.partition("-")
        out += range(int(a), int(b or a) + 1, int(step or 1))
    return out


def build(quality):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    look.setup()
    world.build([tuple(s["cam"](k / 8)[0]) for s in shots.SHOTS for k in range(9)])
    mega.build()
    traffic.build()
    w, h, samples = QUALITY[quality]
    c = sc.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 2, 3, 2
    c.sample_clamp_indirect = 5.0
    c.caustics_reflective = c.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 96
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_start, cam.data.clip_end = 1.0, 100000.0
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4.5
    sun.data.color = (1.0, 0.66, 0.40)
    sun.data.angle = math.radians(0.6)
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sc.camera = cam
    return sc, cam, sun


def apply(sc, cam, sun, frame):
    i, u = shots.locate(frame)
    shot = shots.SHOTS[i]
    pos, target, lens = shot["cam"](u)
    cam.location = pos
    cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    az, el = [math.radians(a) for a in shot["sun"](u)]
    v = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    sun.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    look.set_sun(v)
    look.set_haze(shot["haze"])
    look.set_time(frame / shots.FPS)
    traffic.update(frame / shots.FPS)
    sc.view_settings.exposure = shot["ev"]
    bpy.context.view_layer.update()
    p = world_to_camera_view(sc, cam, cam.location + v * 50000)
    return {"frame": frame, "shot": i, "sun_x": p.x, "sun_y": 1 - p.y, "sun_front": p.z > 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quality", default="draft", choices=QUALITY)
    ap.add_argument("--frames", default="mid")
    ap.add_argument("--out", default="frames")
    ap.add_argument("--max-minutes", type=float, default=1e9)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    t0 = time.time()
    sc, cam, sun = build(args.quality)
    print("BUILD %.1f s, %d objects" % (time.time() - t0, len(sc.collection.objects)), flush=True)
    os.makedirs(args.out, exist_ok=True)
    out = os.path.abspath(args.out)
    for frame in parse_frames(args.frames):
        stem = os.path.join(out, "f%04d" % frame)
        if os.path.exists(stem + ".json"):
            continue
        if time.time() - t0 > args.max_minutes * 60:
            sys.exit("time budget reached before frame %d" % frame)
        t = time.time()
        meta = apply(sc, cam, sun, frame)
        sc.render.filepath = stem + ".jpg"
        bpy.ops.render.render(write_still=True)
        with open(stem + ".json", "w") as f:
            json.dump(meta, f)
        print("FRAME %d shot %d in %.1f s" % (frame, meta["shot"] + 1, time.time() - t), flush=True)


main()
