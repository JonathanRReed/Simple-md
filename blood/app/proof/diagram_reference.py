"""Check common Mermaid labels against local Pele and retain the exact source."""
from pathlib import Path
import os
import subprocess
import tempfile
from lxml import html
from github_writing import article

assert os.environ["MAC_SLOT_HELD"]
cases = [
    ("graph LR\nA-->B", ["A","B"]),
    ("flowchart TD\n A[Harbor] -->|north| B[Shore]", ["Harbor","north","Shore"]),
    ("sequenceDiagram\n Pier->>Ferry: Depart\n Ferry-->>Pier: Return", ["Pier","Ferry","Depart","Return"]),
    ('pie title Birds\n "Finch" : 3\n "Robin" : 4', ["Birds","Finch","Robin"]),
    ("classDiagram\n Vessel <|-- Ferry", ["Vessel","Ferry"]),
    ("stateDiagram-v2\n Ready --> Underway: Launch", ["Ready","Underway","Launch"]),
]
with tempfile.TemporaryDirectory() as tmp:
    paths = [Path(tmp)/f"sample{i}.mmd" for i in range(len(cases))]
    for path,(src,_) in zip(paths,cases):
        path.write_text(src)
    oracle = Path(__file__).resolve().parents[2]/"pkg/diagram/oracle.mjs"
    subprocess.run(["bun","--no-install",oracle,*paths],check=True,timeout=30)
    result = html.fragment_fromstring(article("\n\n".join(f"```mermaid\n{src}\n```" for src,_ in cases)),
                                      create_parent=True)
    drawings = result.xpath(".//svg[@class='mermaid']")
    assert len(drawings)==len(cases),len(drawings)
    for path,(src,labels),drawing in zip(paths,cases,drawings):
        reference = html.fromstring(Path(str(path)+".old.svg").read_text())
        assert drawing.getnext().tag=="pre" and drawing.getnext().text_content()==src
        assert not drawing.xpath(".//script|.//a|.//image")
        for svg in (reference,drawing):
            words = " ".join(svg.xpath(".//text//text()"))
            assert all(label in words for label in labels), (src,words)
            assert svg.xpath(".//path|.//line|.//polygon|.//rect"),src
    print("Pele and native exports retain the expected labels in six drawings")
