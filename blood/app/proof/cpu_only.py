"""Build a disposable reader without the Metal device, pipelines or draw loop."""
import subprocess


def strip_backend(stage):
    source=stage/"pkg/ui/mac/metal_mac.m"
    text=source.read_text()
    # Keep the shared glyph, icon and image paths. Make the CPU branch
    # unconditional so release dead stripping can discard GPU-only helpers.
    for begin,end,replacement in [
        ("static id<MTLDevice> ui_default_device(","UiMetal *ui_metal_create(",""),
        ("    if (headless && ui_cpu_documents()) {","\n}\n\nstatic bool clear_glyph_texture", """
    masks=malloc(PHOTOS);
    if (!masks) { ui_metal_destroy(m); return NULL; }
    return m;"""),
        ("    // Without a queue and its permits","\nuint64_t ui_metal_dropped_frames(", "    return 0;\n}\n\n"),
    ]:
        a=text.index(begin)
        b=text.index(end,a)
        text=text[:a]+replacement+text[b:]
    text=text.replace("    m->device = nil;","").replace("m->device","((id<MTLDevice>)nil)")
    source.write_text(text)
    choice=stage/"pkg/ui/mac/paint_cache.inc"
    text=choice.read_text()
    choice.write_text(text[:text.index("    if (!sm_paint)")]+"    return true;"+text[text.index("\n}"):])
    # The GPU timer normally lives inside the removed submission loop.
    if "extern _Atomic uint64_t sm_gpu_ns;" in (stage/"app/native/measure.inc").read_text():
        assert "_Atomic uint64_t sm_gpu_ns;" in source.read_text()


def verify(exe):
    binary=exe.read_bytes()
    for symbol in (b"MTLCreateSystemDefaultDevice",b"MTLCopyAllDevices",b"vs_fullscreen",b"fs_frosted"):
        assert symbol not in binary,symbol
    assert "Metal.framework" not in subprocess.check_output(["otool","-L",exe],text=True)
    print("CPU only bytes",len(binary),flush=True)
