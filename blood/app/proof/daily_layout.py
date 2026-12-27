"""The palette and View menu use the same commands and reflect the Source layout."""
from drive_cases import prove, source

body = "Across the lake. "*50
prove([("layout", [body], ["menu 51", "layout-options 1 0", "menu 36", "type Wrap Source Lines",
        "choices Wrap Source Lines", "key 13 0", "layout-options 0 0", "menu 36", "type Source Line Numbers",
        "choices Source Line Numbers", "key 13 0", "layout-options 0 1", "menu 58", "layout-options 1 1",
        "menu 56", "layout-options 1 0", source(body)])])
