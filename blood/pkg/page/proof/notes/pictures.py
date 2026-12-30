"""Render the six excerpts from the open projects in projects.tsv."""
import os, subprocess, sys, tempfile
from pathlib import Path

# Each source name and path is relative to the pinned GitHub commit.
formulas = [
    # SciML/Catalyst.jl docs/src/model_creation/examples/programmatic_generative_linear_pathway.md
    ('catalyst', r'f(X_0(t-\tau)),\hspace{0.33cm} ∅ \to X'),
    # doocs/leetcode solution/0100-0199/0116.Populating Next Right Pointers in Each Node/README.md
    ('traversal', r'\textit{dfs}(\textit{left}, \textit{right})'),
    # pennylaneai/pennylane pennylane2/pauli/pauli_sparse_matrices.md
    ('columns', r'\texttt{col}=\left[0, 1, 2, 3\right]'),
    # Ferrite-FEM/Ferrite.jl docs/src/topics/constraints.md
    ('constraints', r'''a_1 = 5a_2 + 3a_3 + 1 \\
a_4 = 2a_3 + 6a_5'''),
    # JuliaApproximation/ApproxFun.jl docs/src/usage/equations.md
    ('operator', r"\mathop{u}'(θ) + c \mathop{u}(θ) = \cos{θ},"),
    # vuejs/vitepress docs/en/guide/markdown.md
    ('quadratic', r'x = {-b \pm \sqrt{b^2-4ac} \over 2a}'),
]

assert os.environ['MAC_SLOT_HELD']
app = Path(sys.argv[1]).resolve()
stage = sys.argv[2]
output = Path(__file__).resolve().parents[2]/'pictures'/'own-notes'
output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=app.parent) as tmp:
    folder = Path(tmp)
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(folder/'home'),
               SIMPLEMD_BLOOD_EDIT_ONLY=str(folder),SIMPLEMD_BLOOD_DRAW='cpu')
    for name,formula in formulas:
        note=folder/'input.md'
        text='$$\n'+formula+'\n$$\n'
        note.write_text(text)
        target=output/(name+'-'+stage+'.png')
        subprocess.run([app,'--headless-render',note,target,'--width','720','--height','180',
                        '--theme','light'],env=env,check=True,timeout=20)
        assert note.read_text()==text and target.read_bytes().startswith(b'\x89PNG')
        if stage=='after':
            assert target.read_bytes()!=(output/(name+'-before.png')).read_bytes(),name
