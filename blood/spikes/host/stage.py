"""Instrument a private build only. Fail if a hook moves upstream."""
from pathlib import Path
import shutil

root = Path("build/work")
if root.exists():
    shutil.rmtree(root)
shutil.copytree("../../pkg/ui", root/"pkg/ui")
import os
if os.getenv("BASE"):
    import subprocess
    for name in ("runner", "runner_internal_tests"):
        path = f"pkg/ui/app/{name}.blood"
        (root/path).write_bytes(subprocess.check_output(["git","show",f"f4ad0b2:blood/{path}"]))
shutil.copytree("app", root/"app")
(root/"workspace.blood").write_text('Workspace { members: ["pkg/**", "app"] }\n')
for name in ("shell", "metal"):
    file = root/f"pkg/ui/mac/{name}_mac.m"
    src = '#import "../../../app/native/probe.h"\n' + file.read_text()
    def change(old, new):
        global src
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    def time(i, a, b=None):
        start = src.index(a)
        end = src.index(b or a, start) + len(b or a)
        body = src[start:end]
        change(body, f'probe_begin({i});\n{body}\nprobe_end({i});')
    if name == "shell":
        time(0, "ensure_app_initialized(tstr);")
        time(1, "s->launch_prev_pid = g_launch_prev_pid;", "if (s->scale < 1.0f) s->scale = 2.0f;")
        time(5, "[s->window makeKeyAndOrderFront:nil];", "[NSApp activateIgnoringOtherApps:YES];")
    else:
        time(2, "m->device = ui_default_device();", "m->queue = [m->device newCommandQueue];")
        time(3, "char init_diag[512] = { 0 };", "ui_metal_destroy(m);\n        return NULL;\n    }")
        time(3, "if (!frame_pipelines(m, f, frost, &psos)) return false;")
        time(4, "CGFloat pt = (CGFloat)size_milli / 16.0;", "m->fonts[slot] = (CachedFont){ size_milli, face, base, ++m->font_clock };")
        change("m->layer.maximumDrawableCount = 3;", "m->layer.maximumDrawableCount = getenv(\"DOUBLE\") ? 2 : 3;")
        hook = "if (!use_offscreen) {\n            release_windowed_offscreen(m, false);"
        change(hook, """probe_resources(m->device, use_offscreen ? m->offscreen_tex.allocatedSize : drawable.texture.allocatedSize,
            m->atlas_tex.allocatedSize + m->color_atlas_tex.allocatedSize + m->icon_atlas_tex.allocatedSize,
            m->glyph_stage[ri].allocatedSize + slot->glyphs.buffer.allocatedSize +
            slot->quads.buffer.allocatedSize + slot->clips.buffer.allocatedSize, sizeof(*m));
        if (drawable && text_len >= 7) {
            const uint8_t *line = memmem(text_bytes, text_len, "Frame ", 6);
            if (line && line + 6 < text_bytes + text_len) probe_frame(drawable, line[6]);
        }
        """ + hook)
    file.write_text(src)
