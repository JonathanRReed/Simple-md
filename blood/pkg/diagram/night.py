"""Fresh drawing exercises. Run in pkg/diagram. No upstream examples or network."""
from pathlib import Path
import json
import sys

run = Path('.run')
cases = {
    'flow': [
        'flowchart LR\nA[Pick] --> B[Pack]',
        '''flowchart TD
accTitle: Parcel status
accDescr: Return an unreadable label for another scan.
A[Scan label] --> B{Readable?}
B -->|yes| C[Sort]
B -->|no| D["Check by hand<br/>تأكيد"]
D --> A
click C "https://example.invalid/sort"
style D fill:#ede0bf,stroke:#726339,color:#362811''',
        'flowchart TB\n' + '\n'.join(f'P --> U{i}[Transfer at platform {i}] --> Q' for i in range(7))],
    'sequence': [
        'sequenceDiagram\nReader->>Book: Open',
        '''sequenceDiagram
autonumber
participant A as Киев
participant B as 東京
A->>+B: Confirm a reservation for the early train
Note over A,B: Before noon<br/>local time
B-->>-A: 予約済み''',
        '''sequenceDiagram
actor E as Editor
participant S as Studio
participant P as Printer
loop Every morning
E->>S: New issue
alt Approved
S->>P: Plates
P-->>E: Proof
else More changes needed
S-->>E: Feedback
end
end'''],
    'class': [
        'classDiagram\nAlbum *-- Track',
        '''classDiagram
class Printer {
 +String name
 +print(Proof source) bool
}
Laser --|> Printer
note for Laser "Shared upstairs"''',
        'classDiagram\n'+'\n'.join(f'Shelf "1" o-- "*" Book{i} : holds\nBook{i} : +String title' for i in range(5))],
    'state': [
        'stateDiagram-v2\n[*] --> Ready\nReady --> [*]',
        '''stateDiagram-v2
[*] --> Green
Green --> Red : brake
Red --> Green : clear
note right of Red
  Wait for crossing traffic
end note''',
        '''stateDiagram-v2
[*] --> Sorting
state Sorting {
  [*] --> Weigh
  Weigh --> Read
  Read --> Review : faded
  Review --> Read : retry
  Read --> [*] : valid
}
Sorting --> Delivery
Delivery --> [*]'''],
    'er': [
        'erDiagram\nBOOK ||--o{ COPY : has',
        '''erDiagram
LIBRARY ||--o{ BOOK : lends
LIBRARY {
 int id PK
 string address
}
BOOK {
 string ISBN PK
 string title "Original language"
 int owner FK
}''',
        'erDiagram\n'+'\n'.join(f'WARD{i} ||--|{{ WARD{i+1} : supplies' for i in range(12))],
    'gantt': [
        'gantt\ndateFormat YYYY-MM-DD\nCheck :2026-02-01, 3d',
        '''gantt
title Evening run
dateFormat YYYY-MM-DD
section Layout
Prepare pages :done, a, 2026-01-05, 3d
Review language and punctuation :crit, b, after a, 2d
section Press
Start :milestone, after b, 0d''',
        'gantt\ndateFormat YYYY-MM-DD\n'+'\n'.join(f'Edit chapter {i} : c{i}, 2026-05-{i:02}, 3d' for i in range(1,17))],
    'pie': [
        'pie\n"Rail" : 8\n"Bus" : 2',
        'pie showData title Language\n"日本語" : 10\n"العربية" : 2\n"Español" : 7',
        'pie title Collections\n'+'\n'.join(f'"Reading room {i}" : {i}' for i in range(1,13))],
    'mindmap': [
        'mindmap\n  School\n    Library\n    Garden',
        'mindmap\n  root((בית))\n    מטבח\n      אור\n    מסדרון\n      חלון',
        'mindmap\n  City\n'+'\n'.join(f'    District {i}\n      Public transport\n      Opening hours' for i in range(7))],
    'timeline': [
        'timeline\n1931 : Station opens',
        'timeline\ntitle Harbor\nsection Rail\n1955 : Freight\n     : Passenger service\nsection Sea\n1972 : Ferry',
        'timeline\n'+'\n'.join(f'{1980+i} : New route to the north pier {i}' for i in range(9))],
    'git': [
        'gitGraph\ncommit id: "first"\ncommit id: "second"',
        'gitGraph\ncommit\nbranch notes\ncommit id: "Resumen"\ncheckout main\ncommit\nmerge notes tag: "print"',
        'gitGraph TB:\n'+'\n'.join(f'commit id: "draft-{i}"' for i in range(14))],
    'journey': [
        'journey\nBuy ticket: 4: Lee',
        'journey\ntitle 帰宅\nsection 駅\n切符: 2: 田中\n乗車: 4: 田中, 山田',
        'journey\nsection Morning\n'+'\n'.join(f'Inspection station {i}: {1+i%5}: Jo, Mo' for i in range(8))],
    'quadrant': [
        'quadrantChart\nInk: [0.2, 0.6]',
        '''quadrantChart
title Supplies
x-axis Cheap --> Costly
y-axis Low --> High
quadrant-1 Replace
quadrant-2 Stock
quadrant-3 Wait
quadrant-4 Avoid
Paper: [0.18, 0.74]
Glue: [0.65, 0.34]''',
        'quadrantChart\n'+'\n'.join(f'Desk {i}: [0.{2+i%5}, 0.{2+i//5}]' for i in range(15))],
    'xy': [
        'xychart-beta\nbar [2, 4, 3]',
        'xychart-beta\ntitle "訪問者"\nx-axis [月, 火, 水]\ny-axis "人数" 0 --> 40\nbar [10, 25, 21]\nline [12, 19, 38]',
        'xychart-beta\nx-axis [Jan, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct, Nov, Dec]\nline [2, 3, 2, 6, 8, 12, 13, 4, 9, 12, 8, 3]'],
    'sankey': [
        'sankey-beta\nLake,Town,2',
        'sankey-beta\nEast,Depot,6\nWest,Depot,4\nDepot,"Pier, north",7\nDepot,Canal,3',
        'sankey-beta\n'+'\n'.join(f'Source {i},Plant,{i}\nPlant,Home {i},{i}' for i in range(1,8))],
    'block': [
        'block-beta\ncolumns 2\na["Rain"] b["Sun"]',
        'block-beta\ncolumns 3\na["Source"] space b["Sink"]\na --> b\nstyle b fill:#b5d3ff',
        '''block-beta
columns 3
top["Museum"]:3
block:w:2
columns 2
a["Gallery"] b["Storage"]
end
c["Office"]
d["Public entrance"]:3'''],
    'packet': [
        'packet-beta\n0-7: "Byte"',
        'packet-beta\ntitle Header\n0-3: "Kind"\n4-7: "Flags"\n8-31: "Offset"\n32-63: "Length"',
        'packet-beta\n'+'\n'.join(f'{i}-{i+7}: "Field {i//8}"' for i in range(0,160,8))],
    'architecture': [
        'architecture-beta\nservice a(server)[Desk]\nservice b(disk)[Archive]\na:R --> L:b',
        '''architecture-beta
group port(cloud)[Harbor]
service east(internet)[East] in port
service west(server)[West] in port
service hub(database)[Logs]
east:B --> T:west
west{group}:R --> L:hub''',
        'architecture-beta\n'+'\n'.join(f'service n{i}(server)[Press {i}]' for i in range(8))+'\n'+'\n'.join(f'n{i}:R --> L:n{i+1}' for i in range(7))],
    'kanban': [
        'kanban\n  Draft\n    Map',
        'kanban\n  ideas[Ideas]\n    a[Compile the annual lending and preservation report]@{ assigned: "Ana", priority: "High" }\n  ready[Ready]\n    b[إرسال]',
        'kanban\n'+'\n'.join(f'  c{i}[Room {i}]\n    x{i}[Read the inventory]\n    y{i}[Check the first aid kit and replace expired supplies]\n    z{i}[Lock]' for i in range(4))],
    'c4': [
        'C4Context\nPerson(u, "Ada")\nSystem(s, "Library")\nRel(u,s,"Visits")',
        '''C4Container
Person(u, "طلب")
System_Boundary(art,"Studio") {
Container(p, "Gallery", "Swift", "View prints")
ContainerDb(d, "Albums", "SQLite")
}
Rel(u,p,"Opens")
Rel(p,d,"Reads")''',
        '''C4Deployment
Deployment_Node(h, "Reading room", "Local network") {
Deployment_Node(m, "Mac", "macOS") {
Container(a, "Catalogue", "Blood", "Find a book by author or title")
}
ContainerDb(db, "Index", "SQL")
}
Rel(a,db,"Search")'''],
    'requirement': [
        'requirementDiagram\nrequirement door {\n id: 1\n text: Close quietly\n risk: low\n verifymethod: test\n}',
        '''requirementDiagram
requirement alarm {
 id: R2
 text: "The archive must warn the desk when a door stays open for five minutes"
 risk: high
 verifymethod: inspection
}
element sensor {
 type: hardware
}
sensor - satisfies -> alarm''',
        'requirementDiagram\n'+'\n'.join(f'requirement r{i} {{\n id: {i}\n text: Lock room {i}\n risk: medium\n verifymethod: test\n}}' for i in range(6))+'\n'+'\n'.join(f'r{i} - traces -> r{i+1}' for i in range(5))],
}


def sources():
    for family, examples in cases.items():
        for i, source in enumerate(examples):
            yield f'{family}-{i}', source+'\n'


if __name__ == '__main__':
    run.mkdir(exist_ok=True)
    if sys.argv[1] == 'prepare':
        for stem, raw in sources():
            (run/f'sheet-{stem}.mmd').write_text(raw)
        for n in (5, 50, 500):
            (run/f'bench-{n}.mmd').write_text('graph TD\n'+'\n'.join(f'A{i} --> A{i+1}' for i in range(n-1)))
    else:
        import geometry
        if len(sys.argv)>2:
            run=Path(sys.argv[2])
        drawn = clean = 0
        bad = []
        for stem, raw in sources():
            scene = json.loads((run/f'sheet-{stem}.mmd.new').read_text())
            if scene['error']:
                print(stem,scene['error'])
                continue
            drawn += 1
            faults = geometry.native(scene)
            clean += not any(faults.values())
            # A tall drawing can scroll down the page without shrinking.
            # Keep the original panel score, and check column fit separately.
            tall = scene['size'][1]>720 and geometry.fitted_type(scene,720,scene['size'][1])>=9
            if any(faults.values()) and not (tall and dict(faults)=={'type below 9 pt':1}):
                bad.append(stem)
            if scene['size'][0]>960:
                bad.append(stem+' over 960 points')
            if faults or scene['size'][0]>700:
                print(stem,scene['size'],dict(faults))
        print(len(list(sources())),drawn,clean)
        if sys.argv[1]=='verify':
            assert len(cases)==20 and drawn==60 and not bad, (drawn,bad)
