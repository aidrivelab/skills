#!/usr/bin/env python3
"""Helper script for photo-sketch-video Skill.

Handles ffmpeg operations: extract frame, make transition, concat videos, resize image.
Uses imageio-ffmpeg for bundled ffmpeg binary (no system install needed).
"""

import argparse
import subprocess
import sys
import os
from pathlib import Path


def get_ffmpeg() -> str:
    """Return path to ffmpeg binary via imageio-ffmpeg."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        # Try common locations
        candidates = [
            Path(sys.prefix) / "Library" / "bin" / "ffmpeg.exe",
            Path(sys.prefix) / "Scripts" / "ffmpeg.exe",
            Path(os.environ.get("VIRTUAL_ENV", "")) / "Scripts" / "ffmpeg.exe",
        ]
        for c in candidates:
            if c.exists():
                return str(c)
        print("ERROR: imageio-ffmpeg not installed. Run: pip install imageio-ffmpeg")
        sys.exit(1)


def run_ffmpeg(args: list, desc: str = ""):
    """Run ffmpeg command and stream output."""
    ffmpeg = get_ffmpeg()
    cmd = [ffmpeg] + args
    if desc:
        print(f"--- {desc} ---")
    print("Running:", " ".join(str(c) for c in cmd[:6]), "...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("STDERR:", result.stderr[-2000:] if result.stderr else "(empty)")
        sys.exit(1)
    return result


def cmd_doctor(args):
    """Check if ffmpeg is available."""
    ffmpeg = get_ffmpeg()
    print(f"ffmpeg path: {ffmpeg}")
    print(f"exists: {Path(ffmpeg).exists()}")
    # Get version
    result = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True)
    if result.returncode == 0:
        version_line = result.stdout.split("\n")[0]
        print(f"version: {version_line}")
        print("OK: ffmpeg is ready")
    else:
        print("ERROR: ffmpeg not working")
        sys.exit(1)

    # Check PIL
    try:
        from PIL import Image
        print(f"Pillow: {Image.__version__} OK")
    except ImportError:
        print("WARNING: Pillow not installed (needed for resize-image)")


def _extract_last_frame(video: Path, output: Path, offset: str = "-0.1"):
    """Extract a frame near the end of a video.

    offset is an ffmpeg -sseof value (seconds from end). The final sketch
    freeze is >= 1s, so even -0.1 lands safely inside the frozen sketch frame.
    """
    if not video.exists():
        print(f"ERROR: video not found: {video}")
        sys.exit(1)

    output.parent.mkdir(parents=True, exist_ok=True)

    run_ffmpeg([
        "-y", "-hide_banner",
        "-sseof", offset,
        "-i", str(video),
        "-frames:v", "1",
        "-q:v", "2",
        str(output)
    ], desc=f"Extract frame from {video.name} (sseof {offset})")

    if output.exists():
        print(f"Saved: {output}")
    else:
        print("ERROR: output file not created")
        sys.exit(1)


def cmd_extract_frame(args):
    """Extract the last frame from a video (used for cover/high-res frame)."""
    _extract_last_frame(Path(args.video), Path(args.output), offset="-0.1")


def cmd_save_final_screenshot(args):
    """Save the final frozen sketch frame of the completed video as a screenshot."""
    # Smaller offset => lands on the very last frame, which is the frozen
    # sketch (blend ends at B = sketch, freeze holds it through to the end).
    _extract_last_frame(Path(args.video), Path(args.output), offset="-0.04")


def cmd_make_transition(args):
    """Create a blend transition video from photo to sketch, plus freeze frame."""
    photo = Path(args.photo)
    sketch = Path(args.sketch)
    output = Path(args.output)
    duration = args.duration
    freeze = args.freeze
    fps = args.fps

    if not photo.exists():
        print(f"ERROR: photo not found: {photo}")
        sys.exit(1)
    if not sketch.exists():
        print(f"ERROR: sketch not found: {sketch}")
        sys.exit(1)

    output.parent.mkdir(parents=True, exist_ok=True)

    # Get dimensions from photo
    from PIL import Image
    photo_img = Image.open(photo)
    w, h = photo_img.size

    # Resize sketch to match photo if needed
    sketch_img = Image.open(sketch)
    if sketch_img.size != (w, h):
        sketch_resized = output.parent / "_sketch_resized.png"
        sketch_img_resized = sketch_img.resize((w, h), Image.LANCZOS)
        sketch_img_resized.save(sketch_resized)
        sketch = sketch_resized
        print(f"Resized sketch to {w}x{h}")

    total_duration = duration + freeze

    # blend filter: for T < duration, crossfade; for T >= duration, show sketch
    # A = photo (input 0), B = sketch (input 1)
    blend_expr = f"if(lt(T,{duration}),A*(1-T/{duration})+B*(T/{duration}),B)"

    filter_complex = (
        f"[0:v]format=yuv420p[photo];"
        f"[1:v]format=yuv420p[sketch];"
        f"[photo][sketch]blend=all_expr='{blend_expr}':shortest=1,"
        f"format=yuv420p"
    )

    run_ffmpeg([
        "-y", "-hide_banner",
        "-loop", "1", "-t", str(total_duration), "-i", str(photo),
        "-loop", "1", "-t", str(total_duration), "-i", str(sketch),
        "-filter_complex", filter_complex,
        "-r", str(fps),
        "-t", str(total_duration),
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        str(output)
    ], desc=f"Make transition ({duration}s blend + {freeze}s freeze = {total_duration}s)")

    # Cleanup temp
    temp_sketch = output.parent / "_sketch_resized.png"
    if temp_sketch.exists():
        temp_sketch.unlink()

    if output.exists():
        print(f"Saved: {output} ({total_duration}s, {w}x{h}, {fps}fps)")
    else:
        print("ERROR: output file not created")
        sys.exit(1)


def cmd_concat_videos(args):
    """Concatenate two videos, re-encoding if dimensions differ."""
    v1 = Path(args.video1)
    v2 = Path(args.video2)
    output = Path(args.output)

    if not v1.exists():
        print(f"ERROR: video1 not found: {v1}")
        sys.exit(1)
    if not v2.exists():
        print(f"ERROR: video2 not found: {v2}")
        sys.exit(1)

    output.parent.mkdir(parents=True, exist_ok=True)

    # Probe both videos to get dimensions
    ffmpeg = get_ffmpeg()
    def probe_dimensions(video_path):
        result = subprocess.run(
            [ffmpeg, "-i", str(video_path), "-hide_banner"],
            capture_output=True, text=True
        )
        # Parse stderr for resolution
        import re
        for line in result.stderr.split("\n"):
            m = re.search(r'(\d{3,5})x(\d{3,5})', line)
            if m and 'Stream' in line:
                return int(m.group(1)), int(m.group(2))
        return None, None

    w1, h1 = probe_dimensions(v1)
    w2, h2 = probe_dimensions(v2)
    print(f"Video 1: {w1}x{h1}")
    print(f"Video 2: {w2}x{h2}")

    # Use the first video's dimensions as target
    target_w, target_h = w1 or 1080, h1 or 1920

    # Always re-encode to unify frame rate (avoid duration/fps mismatch from stream copy)
    filter_complex = (
        f"[0:v]scale={target_w}:{target_h}:force_original_aspect_ratio=disable,"
        f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,format=yuv420p[v0];"
        f"[1:v]scale={target_w}:{target_h}:force_original_aspect_ratio=disable,"
        f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,format=yuv420p[v1];"
        f"[v0][v1]concat=n=2:v=1:a=0[outv]"
    )
    run_ffmpeg([
        "-y", "-hide_banner",
        "-i", str(v1),
        "-i", str(v2),
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-r", "30",
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        str(output)
    ], desc=f"Concat (re-encode to {target_w}x{target_h}, 30fps)")

    if output.exists():
        print(f"Saved: {output}")
    else:
        print("ERROR: output file not created")
        sys.exit(1)


def cmd_resize_image(args):
    """Resize and crop an image to target dimensions."""
    from PIL import Image

    inp = Path(args.input)
    output = Path(args.output)
    target_w = args.width
    target_h = args.height

    if not inp.exists():
        print(f"ERROR: input not found: {inp}")
        sys.exit(1)

    output.parent.mkdir(parents=True, exist_ok=True)

    img = Image.open(inp).convert("RGB")
    target_ratio = target_w / target_h
    img_ratio = img.width / img.height

    if img_ratio > target_ratio:
        new_w = int(img.height * target_ratio)
        left = (img.width - new_w) // 2
        img = img.crop((left, 0, left + new_w, img.height))
    elif img_ratio < target_ratio:
        new_h = int(img.width / target_ratio)
        top = (img.height - new_h) // 2
        img = img.crop((0, top, img.width, top + new_h))

    img = img.resize((target_w, target_h), Image.LANCZOS)
    img.save(output, quality=95)
    print(f"Saved: {output} ({target_w}x{target_h})")


def main():
    parser = argparse.ArgumentParser(
        description="Photo-sketch-video helper: ffmpeg operations for the pipeline"
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("doctor", help="Check ffmpeg availability")

    p_extract = sub.add_parser("extract-frame", help="Extract last frame from video")
    p_extract.add_argument("video", help="Input video path")
    p_extract.add_argument("output", help="Output image path")

    p_final = sub.add_parser("save-final-screenshot",
                             help="Save final frozen sketch frame from completed video as image")
    p_final.add_argument("video", help="Final video path")
    p_final.add_argument("output", help="Output image path (e.g. final_sketch_screenshot.jpg)")

    p_trans = sub.add_parser("make-transition", help="Create blend + freeze transition video")
    p_trans.add_argument("photo", help="Photo (last frame) image path")
    p_trans.add_argument("sketch", help="Sketch image path")
    p_trans.add_argument("output", help="Output video path")
    p_trans.add_argument("--duration", type=float, default=2, help="Blend duration in seconds (default: 2)")
    p_trans.add_argument("--freeze", type=float, default=1, help="Freeze duration in seconds (default: 1)")
    p_trans.add_argument("--fps", type=int, default=30, help="Frame rate (default: 30)")

    p_concat = sub.add_parser("concat-videos", help="Concatenate two videos")
    p_concat.add_argument("video1", help="First video")
    p_concat.add_argument("video2", help="Second video")
    p_concat.add_argument("output", help="Output video path")

    p_resize = sub.add_parser("resize-image", help="Resize and crop image")
    p_resize.add_argument("input", help="Input image")
    p_resize.add_argument("output", help="Output image")
    p_resize.add_argument("--width", type=int, default=1080, help="Target width (default: 1080)")
    p_resize.add_argument("--height", type=int, default=1920, help="Target height (default: 1920)")

    args = parser.parse_args()

    if args.command == "doctor":
        cmd_doctor(args)
    elif args.command == "extract-frame":
        cmd_extract_frame(args)
    elif args.command == "save-final-screenshot":
        cmd_save_final_screenshot(args)
    elif args.command == "make-transition":
        cmd_make_transition(args)
    elif args.command == "concat-videos":
        cmd_concat_videos(args)
    elif args.command == "resize-image":
        cmd_resize_image(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
