"""Compare the formatted text and caret with table-commands.test.ts."""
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
