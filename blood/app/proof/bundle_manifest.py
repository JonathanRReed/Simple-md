"""Inspect an unsigned bundle on disk. Never launch it."""
import os
from pathlib import Path
import plistlib

assert os.getenv("MAC_SLOT_HELD")
contents=Path("build/SimpleMD Blood.app/Contents")
info=plistlib.loads((contents/"Info.plist").read_bytes())
assert info["CFBundleIdentifier"]=="com.jonathanrreed.simplemd-blood"
assert (contents/"Resources"/info["CFBundleIconFile"]).read_bytes()==Path("../resources/icon0.icns").read_bytes()
assert info["LSApplicationCategoryType"]=="public.app-category.productivity"
assert info["CFBundleURLTypes"][0]["CFBundleURLSchemes"]==["simplemd-blood"]
docs=info["CFBundleDocumentTypes"]
assert set(docs[0]["LSItemContentTypes"])=={"net.daringfireball.markdown","public.markdown","com.jonathanreed.simplemd.mdx","com.fluxmarkdown.mdx"}
assert set(docs[1]["CFBundleTypeExtensions"])=={"mdown","mkd"}
# The old app stays the default for Markdown. This one is only offered beside it.
assert "UTExportedTypeDeclarations" not in info
for doc in docs:
    assert doc["CFBundleTypeRole"]=="Editor" and doc["LSHandlerRank"]=="Alternate"
    assert "CFBundleTypeIconFile" not in doc
types={item["UTTypeIdentifier"]:item for item in info["UTImportedTypeDeclarations"]}
assert len(types)==2
for identifier,ext,mime in [("net.daringfireball.markdown",["md","markdown","mdown","mkd"],"text/markdown"),
    ("com.jonathanreed.simplemd.mdx",["mdx"],"text/mdx")]:
    assert types[identifier]["UTTypeConformsTo"]==["public.plain-text"]
    assert types[identifier]["UTTypeTagSpecification"]=={"public.mime-type":mime,"public.filename-extension":ext}
for plugin in ["BloodPreview","BloodThumbnail"]:
    folder=contents/"PlugIns"/(plugin+".appex")/"Contents"
    value=plistlib.loads((folder/"Info.plist").read_bytes())
    for k in ("CFBundleVersion","CFBundleShortVersionString"):
        assert value[k]==info[k]
    assert os.access(folder/"MacOS"/plugin,os.X_OK)
assert os.access(contents/"MacOS"/"simplemd-blood",os.X_OK)
print("Icon, document types, declarations, both provider versions and executables passed.")
