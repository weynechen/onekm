"""Rev A1 PCB checks for KiCad 9 + pcbnew and EasyEDA Pro. Run with system Python."""
import json
import math
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as pcb

base = Path(__file__).resolve().parent
source = base / "source/OneKM.kicad_pcb"
project = base / "lceda"
profile = json.loads((project / "OneKM.eprj3").read_text())["profile"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def records(path):
    for line in (project / path).read_text().splitlines():
        yield tuple(json.loads(s) for s in line.removesuffix("|").split("||", 1))


def mil(x):
    return round(x * 0.0254, 4)


def coord(pos):
    return tuple(round(n / 1e6, 4) for n in pos)


def compare(label, src, dst):
    a, b = Counter(src), Counter(dst)
    require(a == b, f"{label}: missing {list((a-b).items())[:4]}, extra {list((b-a).items())[:4]}")
    print(f"{sum(a.values())} {label} matched")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["kicad-cli", "pcb", "drc", "--schematic-parity", "--all-track-errors",
                        "--exit-code-violations", "-o", f"{tmp}/drc", source], check=True)
    board = pcb.LoadBoard(str(source))
    require(board.GetCopperLayerCount() == 4, "Expected four copper layers")
    expected_pads, expected_tracks, expected_vias = [], [], []
    for fp in board.GetFootprints():
        models = fp.Models()
        require(len(models) == 1, fp.GetReference() + " missing or duplicate model")
        path = models[0].m_Filename
        require(path.startswith("${KIPRJMOD}/models/") and
                (source.parent / path.split("/", 1)[1]).is_file(), "Missing STEP " + path)
        for pad in fp.Pads():
            if not pad.GetNumber() and not pad.GetDrillSize().x:
                continue  # paste apertures
            net = pad.GetNetname()
            expected_pads.append((fp.GetReference(), pad.GetNumber(),
                                  net[1:] if net.startswith("/") else "",
                                  coord(pad.GetPosition()), tuple(sorted(coord(pad.GetDrillSize())))))
    for item in board.GetTracks():
        name = item.GetNetname().lstrip("/")
        if isinstance(item, pcb.PCB_VIA):
            expected_vias.append((name, coord(item.GetPosition()), item.GetDrillValue(),
                                  item.GetWidth(pcb.F_Cu)))
        else:
            expected_tracks.append((name, 1 if item.GetLayer() == pcb.F_Cu else 2,
                                    coord(item.GetStart()), coord(item.GetEnd()), item.GetWidth()))

    footprints = defaultdict(dict)
    comps, fp_by_id, nets = {}, {}, {}
    pours, tracks, vias, pads, outline = [], [], [], [], []
    for h, b in records("pcb/PCB1.epcb2"):
        kind = h["type"]
        if kind == "DOCHEAD":
            doc, uid = b["docType"], b["uuid"]
            if doc == "PCB":
                board_id = profile["pcbs"][uid]["board"]
                require(board_id in profile["boards"], "Missing board")
        elif doc == "FOOTPRINT" and kind == "PAD":
            footprints[uid][h["id"]] = b
        elif doc != "PCB":
            continue
        elif kind == "META":
            require(board_id == b["board"], "PCB not linked")
        elif kind == "COMPONENT":
            comps[h["id"]] = b
        elif kind == "ATTR" and b["key"] == "Footprint":
            fp_by_id[b["parentId"]] = b["value"]
        elif kind == "PAD_NET":
            _, part, num, pad = json.loads(h["id"])
            nets[part, pad] = b["padNet"]
        elif kind == "VIA":
            vias.append((b["netName"], (mil(b["centerX"]), -mil(b["centerY"])),
                         round(mil(b["holeDiameter"]) * 1e6), round(mil(b["viaDiameter"]) * 1e6)))
        elif kind == "LINE" and b["layerId"] in (1, 2):
            tracks.append((b["netName"], b["layerId"], (mil(b["startX"]), -mil(b["startY"])),
                           (mil(b["endX"]), -mil(b["endY"])), round(mil(b["width"]) * 1e6)))
        elif kind == "POUR":
            pours.append((b["layerId"], b["netName"], mil(b["width"])))
        elif kind == "POLY" and b["layerId"] == 11:
            outline.append([v * 0.0254 for v in b["path"] if isinstance(v, (int, float))])
    require(len(outline) == 1, "Expected one board contour")
    xs, ys = outline[0][::2], outline[0][1::2]
    require(math.dist((xs[0], ys[0]), (xs[-1], ys[-1])) < .001, "Open outline")
    for x, y in zip(xs, ys):
        radius = math.hypot(max(103-x, x-157, 0), max(-112-y, y+83, 0))
        require(abs(radius-3) < .01, "Unexpected R3 perimeter")
    # EasyEDA POUR.width is in mil. A bare KiCad millimetre value is 39.37x too small.
    layers = {pcb.In1_Cu: 15, pcb.In2_Cu: 16}
    expected_pours = [(layers[z.GetLayer()], z.GetNetname().lstrip("/"),
                       round(pcb.ToMM(z.GetMinThickness()), 4)) for z in board.Zones()
                      if not z.GetIsRuleArea()]
    require(sorted(expected_pours) == [(15, "GND", 0.2), (16, "V33", 0.2)],
            "Wrong inner planes or minimum copper widths")
    compare("inner pours (layer, net, width in mm)", expected_pours, pours)
    sch_refs, sch_fp, sch_components = {}, {}, {}
    page = False
    for h, b in records("sch/OneKM/OneKM.esch2"):
        if h["type"] == "DOCHEAD":
            page = b["docType"] == "SCH_PAGE"
        if not page:
            continue
        if h["type"] == "DOCHEAD":
            schematic = profile["sheets"][b["uuid"]]["schematic_uuid"]
            require(profile["schematics"][schematic]["board"] == board_id, "Schematic not linked")
        if h["type"] == "COMPONENT":
            sch_components[h["id"]] = b["attrs"]
        if h["type"] == "ATTR" and b["key"] == "Designator":
            sch_refs[b["parentId"]] = b["value"]
        if h["type"] == "ATTR" and b["key"] == "Footprint":
            sch_fp[b["parentId"]] = b["value"]
    sch_map = {ref: sch_fp[key] for key, ref in sch_refs.items() if key in sch_fp}
    sch_models = {ref: sch_components[key] for key, ref in sch_refs.items() if key in sch_fp}
    refs = {c["attrs"]["Unique ID"] for c in comps.values()}
    require(len(refs) == len(comps) == 39 and refs == set(sch_map), "Incorrect component set")
    for part, comp in comps.items():
        angle = math.radians(comp["angle"])
        ref = comp["attrs"]["Unique ID"]
        if ref != "J3":  # solder holes for a custom cable
            for field in ("3D Model", "3D Model Title", "3D Model Transform"):
                value = comp["attrs"].get(field)
                require(value and sch_models[ref].get(field) == value, ref + " " + field)
            transform = list(map(float, comp["attrs"]["3D Model Transform"].split(",")))
            require(len(transform) == 9 and min(transform[:2]) > 0, ref + " model dimensions")
        require(fp_by_id[part] == sch_map[ref], ref + " footprint mismatch")
        for pad_id, pad in footprints[fp_by_id[part]].items():
            u, v = pad["centerX"], pad["centerY"]
            x = comp["x"] + u*math.cos(angle) - v*math.sin(angle)
            y = comp["y"] + u*math.sin(angle) + v*math.cos(angle)
            hole = pad["hole"]
            drill = (0, 0) if not hole else tuple(sorted((mil(hole["width"]), mil(hole["height"]))))
            if drill[0] != drill[1]:
                require(hole["holeType"] == "SLOT" and pad["relativeAngle"] == 90, ref + " slot")
            pads.append((ref, pad["num"], nets.get((part, pad_id), ""), (mil(x), -mil(y)), drill))
    print("39 local STEP links and 38 EasyEDA component model references checked")
    compare("pads and holes", expected_pads, pads)
    compare("tracks", expected_tracks, tracks)
    compare("vias", expected_vias, vias)


if __name__ == "__main__":
    main()
