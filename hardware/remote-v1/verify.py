"""Check the single-page Rev A drawing. Only unrotated symbols and one stub per pin."""
import csv
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

base = Path(__file__).resolve().parent
project = base / "lceda"
sheet = project / "sch/OneKM/OneKM.esch2"
source = base / "source/OneKM.kicad_sch"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_sheet():
    for line in sheet.read_text().splitlines():
        check(line.endswith("|"), "Incomplete record")
        yield tuple(json.loads(v) for v in line[:-1].split("||", 1))


def connections():
    parts = defaultdict(list)
    attr = defaultdict(dict)
    components = {}
    lines = {}
    wires = set()
    sheet_id = None
    for head, data in read_sheet():
        kind = head["type"]
        if kind == "DOCHEAD" and data["docType"] == "SCH_PAGE":
            sheet_id = data["uuid"]
        elif kind == "PIN":
            parts[data["partId"]].append((head["id"], data))
        elif kind == "ATTR":
            attr[data["parentId"]][data["key"]] = data["value"]
        elif sheet_id and kind == "WIRE":
            wires.add(head["id"])
        elif sheet_id and kind == "LINE" and data.get("lineGroup") in wires:
            key = data["lineGroup"]
            check(key not in lines, "Multi-segment wire unsupported")
            lines[key] = data
        elif sheet_id and kind == "COMPONENT":
            components[head["id"]] = data
    check(set(lines) == wires, "Missing wire segments")
    profile = json.loads((project / "OneKM.eprj3").read_text())["profile"]
    check(sheet_id in profile["sheets"], "Sheet UUID mismatch")
    with (base / "bom.csv").open(encoding="utf-8-sig") as f:
        bom = {ref: row for row in csv.DictReader(f) for ref in row["位号"].split()}

    def point(x, y):
        return round(x, 4), round(y, 4)

    pins = {}
    seen = set()
    for identifier, item in components.items():
        props = attr[identifier]
        ref = props.get("Designator")
        if not ref:  # drawing frame
            continue
        check(ref in bom and ref not in seen, ref)
        seen.add(ref)
        check(props["Name"] == bom[ref]["规格"], ref + " value")
        check(props.get("Supplier Part", "") == bom[ref]["立创编号"], ref + " LCSC")
        check(not item["rotation"] and not item["isMirror"], ref + " transform")
        for pid, pin in parts[item["partId"]]:
            loc = point(item["x"] + pin["x"], item["y"] + pin["y"])
            check(loc not in pins, "Overlapping pins")
            pins[loc] = (ref, attr[pid]["Pin Number"])
    check(seen == set(bom), "BOM mismatch")
    nets = {}
    for key, wire in lines.items():
        points = [point(wire[s + "X"], wire[s + "Y"]) for s in ("start", "end")]
        ends = [pins[p] for p in points if p in pins]
        check(len(ends) == 1 and ends[0] not in nets, points)
        nets[ends[0]] = attr[key]["NET"]
    return nets


def main():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "source.xml"
        subprocess.run(["kicad-cli", "sch", "erc", "--exit-code-violations",
                        "-o", str(out.with_suffix(".rpt")), source], check=True)
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format",
                        "kicadxml", "-o", out, source], check=True)
        expected = {(node.get("ref"), node.get("pin")): net.get("name")[1:]
                    for net in ET.parse(out).findall("./nets/net")
                    if net.get("name").startswith("/") for node in net.findall("node")}
    actual = connections()
    check(expected == actual, set(expected.items()) ^ set(actual.items()))
    print(f"{len(actual)} connected pins, {len(set(actual.values()))} nets matched.")


if __name__ == "__main__":
    main()
