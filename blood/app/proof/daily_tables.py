"""Compare the formatted text and caret with table-commands.test.ts."""
from drive_cases import prove, source
from writing_parity import main


def tables():
    before = ["| Name | AlignL | AlignC | AlignR |", "|---|:---|:---:|---:|",
              r"| a\|b | `x|y` | ``m|`n`` | 12 |", "| longer | sh«»ort | ok | 99999 |"]
    after = ["| Name   | AlignL | AlignC   | AlignR |", "| ------ | :----- | :------: | -----: |",
             r"| a\|b   | `x|y`  | ``m|`n`` | 12     |", "| longer | sh«»ort  | ok       | 99999  |"]
    for nl in ["\n","\r\n","\r"]:
        for tail in ["",nl]:
            yield nl.join(before)+tail, 69, nl.join(after)+tail
            yield nl.join(after)+tail, 69, nl.join(after)+tail
            yield nl.join(["| «»A | B | C | D |", "|---|:---|:---:|---:|", "| 1 | 2 | 3 | 4 |"])+tail, 69, nl.join([
                "| «»A   | B    | C     | D    |", "| --- | :--- | :---: | ---: |", "| 1   | 2    | 3     | 4    |"])+tail
            yield nl.join(["> | h | long header |", "> |---|:---:|", "> | x | «»y |"])+tail, 69, nl.join([
                "> | h   | long header |", "> | --- | :---------: |", "> | x   | «»y           |"])+tail
    for n in [1,2,3,4]:
        left = "dir"+"\\"*n
        raw = "| A | B |\n| --- | --- |\n| «»"+left+"| keep | last |"
        word = "last" if n%2 else "keep"
        yield raw, ["key 9 0"], raw.replace("«»","").replace(word,"«»"+word)


main([tables])

# Enter at the edge starts a row. Inside a cell it keeps the column.

header = "| Day | Departure |\n| --- | --- |"
empty = header+"\n|  |  |"
filled = header+"\n| Friday | 18:00 |"
cases = []
for mode in (51,84,59):
    start = [f"menu {mode}","type | Day | Departure |","key 13 0","type | --- | --- |","key 13 0"]
    cases += [
        (f"cells{mode}", [""], start+[source(empty),"type Friday","key 9 0","type 18:00",source(filled),
            "menu 54",source(header+"\n| Friday |  |"),"menu 55",source(filled)]),
        (f"pipes{mode}", [""], start+["type |",source(header+"\n|"),"menu 54",source(empty),"menu 55",
            "type  Friday | 18:00 |",source(filled),"key 13 0","key 13 0",source(filled+"\n\n"),
            "menu 54",source(filled+"\n|  |  |"),"menu 54",source(filled)]),
        (f"manual{mode}", [""], start+["type | Friday | 18:00 |",source(filled)]),
        (f"below{mode}", [filled], [f"menu {mode}", "writing-select 10 10","key 13 0","type x",
            source(filled.replace("18:00","x18:00"))]),
    ]
quoted = "> "+empty.replace("\n","\r\n> ")
cases.append(("leave-quoted", [quoted], ["menu 51",f"writing-select {len(quoted)-2} {len(quoted)-2}",
    "key 13 0",source(quoted.replace("|  |  |","\r\n> ")),"menu 54",source(quoted)]))
start51 = ["menu 51","type | Day | Departure |","key 13 0","type | --- | --- |","key 13 0"]
cases += [
    ("mode-clears-fresh", [""], start51+["menu 84","type |",source(header+"\n| | |  |")]),
    ("client-pipe", [""], start51+["client-insert |",source(header+"\n|"),"menu 54",source(empty)]),
    ("client-manual", [""], start51+["client-insert | Friday | 18:00 |",source(filled),"menu 54",source(empty)]),
    ("ime-pipe", [""], start51+["ime-mark |","ime-commit |",source(header+"\n|"),"menu 54",source(empty)]),
]
prove(cases)
