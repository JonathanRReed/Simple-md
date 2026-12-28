// Exercise the same selection owner as Copy Diagram, with another GTK client.
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include "../pkg/ui/linux/clipboard.inc"
int main(int argc, char **argv) {
    assert(getenv("SIMPLEMD_XVFB") && gtk_init_check(NULL, NULL));
    if (argc == 2) {
        size_t n = sml_board_image(NULL, 0);
        assert(n > 8);
        g_autofree uint8_t *png = g_malloc(n);
        assert(sml_board_image(png, n) == n && !memcmp(png, "\211PNG\r\n\032\n", 8));
        g_autoptr(GdkPixbufLoader) loader = gdk_pixbuf_loader_new();
        assert(gdk_pixbuf_loader_write(loader, png, n, NULL) && gdk_pixbuf_loader_close(loader, NULL));
        GdkPixbuf *image = gdk_pixbuf_loader_get_pixbuf(loader);
        assert(gdk_pixbuf_get_width(image) == 2 && gdk_pixbuf_get_height(image) == 1);
        assert(!memcmp(gdk_pixbuf_get_pixels(image), "\377\0\0\377\0\377\0\200", 8));
        puts("PNG clipboard preserved size, color and alpha");
        return 0;
    }
    const uint8_t pixels[] = {255, 0, 0, 255, 0, 128, 0, 128};
    assert(sm_copy_chart(NULL, 0, pixels, sizeof pixels, 2, 1, 0));
    puts("ready");
    fflush(stdout);
    gtk_main();
}
