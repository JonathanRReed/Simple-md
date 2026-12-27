"""Examples from inline-commands, tasks and mdx-preview. No scripts or imports run."""
from writing_parity import main
from github_writing import article


def mdx():
    for mode in (51,59):
        for before,after in [
            ("«Hello» {name}, <b>welcome</b>","**«Hello»** {name}, <b>welcome</b>"),
            ("«Hello {name}, <b>welcome</b>»","**«Hello {name}, <b>welcome</b>»**"),
            ("«Hello {na»me}, <b>welcome</b>","«Hello {na»me}, <b>welcome</b>")]:
            yield before,62,after,"mdx",mode
        raw='«import Note from "./Note";\n\n<Note tone="plain">\n\nInside\n\n</Note>\n\nOutside»'
        yield raw,62,raw.replace("Inside","**Inside**").replace("Outside","**Outside**"),"mdx",mode
        raw="«export const data = `\n\n- [ ] hidden\n\n`\n\n<Card>\n- [ ] child\n</Card>\n\n- [ ] outside»"
        yield raw,67,raw.replace("[ ] child","[x] child").replace("[ ] outside","[x] outside"),"mdx",mode
        raw="«- [ ] Actual\n\n{items.map(() => {\n- [ ] Literal»"
        yield raw,67,raw.replace("[ ] Actual","[x] Actual"),"mdx",mode


def rendered():
    for math in ["$$\n\\sum_{i=1}^{3}\\theta_i = 2\\pi\n$$",r"$\frac{1}{2}$",r"$`\frac{1}{2}`$","```math\n\\sum_{i=1}^{3} x_i\n```"]:
        html=article(math,"mdx")
        assert html==article(math) and 'class="math-' in html, html
    html=article('\ufeff---\rtitle: A post\r---\r# Heading\r\r<A />',"mdx")
    assert '</th><td>A post</td>' in html and 'id="heading"' in html,html
    html=article('<style>{`body { display:none }`}</style>\n\n<script>{`globalThis.executed=true`}</script>\n\n<div className="mdx-component" data-owned="true">safe</div>',"mdx")
    assert "safe" in html and all(x not in html for x in ("display:none","executed","data-owned","mdx-component","<script","<style")),html
    html=article('<Card value={1}>\n\n$\\frac{1}{2}$ and {2 + 2}\n\n</Card>\n\n<X />',"mdx")
    assert 'class="math-inline"' in html and "{2 + 2}" in html,html
    print("MDX math, metadata and inert HTML passed")


if __name__=="__main__":
    rendered()
    main([mdx])
