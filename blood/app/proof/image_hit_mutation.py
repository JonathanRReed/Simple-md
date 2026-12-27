"""The image body check must fail on the build that removes object_hit."""
from editor_cursors import image_body
from writing import live_clicks, live_objects
from subprocess import CalledProcessError
live_objects()
live_clicks()
try:
    image_body()
except CalledProcessError as e:
    assert e.returncode==1
    print("The image body proof caught the missing hit test.")
else:
    raise AssertionError("The image body check passed without object_hit")
