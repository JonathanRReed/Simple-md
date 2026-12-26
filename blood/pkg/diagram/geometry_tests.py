"""Run with the judge's dependencies. The examples are in points."""
from xml.etree import ElementTree as ET
from geometry import Picture, Point, rect, kink, pele


def test_crossings():
    p = Picture(rect(0,0,150,100))
    p.nodes[0] = rect(40,30,30,40)
    p.labels = [(rect(45,45,20,10),0),(rect(61,45,22,10),1)]
    p.edge(1,[(10,50),(120,50)])
    p.edge(2,[(100,50),(130,50)])
    assert p.inspect() == {'foreign label':1,'label overlap':1,'edge through node':1,'edge through text':1,'shared path':1}
    assert kink([(0,0),(0,20),(4,30),(4,50)])
    assert not kink([(0,0),(2,25),(4,50)])


def test_svg():
    svg = ET.fromstring("""<svg viewBox="0 0 200 100">
      <g transform="translate(30 0)">
        <g class="pele-node"><rect x="20" y="10" width="30" height="30"/>
          <text x="22" y="30">Too wide</text></g>
        <g class="pele-edge"><path d="M0,25 H80"/>
          <path class="pele-marker" d="M88,25 L80,22 L80,28Z"/></g>
        <circle cx="168" cy="45" r="5"/>
      </g></svg>""")
    assert pele(svg) == {'outside':1,'overflow':1,'detached head':1,
                         'edge through node':1,'edge through text':1}


def test_frames_and_tips():
    p = Picture(rect(0,0,150,100))
    p.nodes[0] = rect(30,20,30,20)
    p.groups = {'A':rect(10,10,40,40),'B':rect(40,45,50,40)}
    p.names[0] = 'child'
    p.membership({'type':'flowchart','nodes':{'child':{}},'subgraphs':[{'id':'B','nodes':['child']}]})
    p.labels = [(rect(30,24,20,10),0)]
    p.tips = [Point(39,28),Point(39,28)]
    assert p.inspect() == {'wrong members':1,'split member':1,'crossed frames':1,'covered tip':2,'stacked tips':1}


def test_metrics():
    from beauty import metrics, turns
    assert turns([(0,0),(1,0),(1,2),(2,2)]) == (2,180)
    p = Picture(rect(0,0,100,100))
    p.edge(1,[(0,0),(100,100)])
    p.edge(2,[(100,0),(0,100)])
    assert metrics(p)[:8] == (0,0,1,1,1,10,1,1)


if __name__ == '__main__':
    test_metrics()
    test_frames_and_tips()
    test_crossings()
    test_svg()
