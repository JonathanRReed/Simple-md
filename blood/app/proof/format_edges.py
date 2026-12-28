"""Check gaps, repeated labels and selection movement with each line ending."""
from writing_parity import main


def edges():
    module = 'import X from "- [ ] package";\n\nexport const data = `\n\n- [ ] hidden\n\n`\n\n- [ ] shown'
    yield "«"+module+"»", 67, "«"+module.replace("[ ] shown","[x] shown")+"»", "mdx"
    for nl in ["\n", "\r", "\r\n"]:
        for tail in ["", nl]:
            notes = "«»Here[^1][^3]"+nl*2+"[^1]: One"+nl+"[^3]: Three"
            yield notes+tail, 158, notes.replace("«»","[^2]")+nl*2+"[^2]: «»"+tail
            yield "«> Plain"+nl+"> Text»"+tail, 156, "«Plain"+nl+"Text»"+tail
            yield "«## One"+nl+"## Two»"+tail, 146, "«One"+nl+"Two»"+tail
            raw = nl.join(["A | B", "--- | ---", "one | two"])
            for word, key, target in [("B","key 9 0","one"),("one","key 9 2","B")]:
                yield raw.replace(word,"«»"+word)+tail, [key], raw.replace(target,"«»"+target)+tail
            for first in ["import the data first.", "export the result."]:
                yield "«»"+first+tail, 148, "## «»"+first+tail


main([edges])
