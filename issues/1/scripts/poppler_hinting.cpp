// Render page 1 of a PDF through poppler-cpp (the Splash backend) with text hinting switched on or off.
// usage: poppler-hinting in.pdf out.png dpi 0|1
#include <poppler/cpp/poppler-document.h>
#include <poppler/cpp/poppler-image.h>
#include <poppler/cpp/poppler-page-renderer.h>
#include <poppler/cpp/poppler-page.h>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <string>

int main(int argc, char **argv)
{
    if (argc < 5) {
        std::cerr << "usage: poppler-hinting in.pdf out.png dpi hinting(0|1)\n";
        return 2;
    }
    std::unique_ptr<poppler::document> doc(poppler::document::load_from_file(argv[1]));
    if (!doc) {
        return 1;
    }
    std::unique_ptr<poppler::page> page(doc->create_page(0));
    poppler::page_renderer renderer;
    renderer.set_render_hint(poppler::page_renderer::antialiasing, true);
    renderer.set_render_hint(poppler::page_renderer::text_antialiasing, true);
    renderer.set_render_hint(poppler::page_renderer::text_hinting, std::atoi(argv[4]) != 0);
    renderer.set_image_format(poppler::image::format_gray8);
    const double dpi = std::atof(argv[3]);
    poppler::image img = renderer.render_page(page.get(), dpi, dpi);
    return img.save(argv[2], "png", static_cast<int>(dpi)) ? 0 : 1;
}
