"""Offline geometric checks for the A1 EasyEDA PCB. Requires Shapely 2.x."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from shapely import LineString, Point, Polygon, box
from shapely.affinity import rotate, translate
from shapely.ops import unary_union

from verify import connections, check

PCB = Path(__file__).resolve().parent / "lceda/pcb/PCB1.epcb2"
LAYERS = (1, 15, 16, 2)
MIN_MIL = 10


def pad_shape(pad):
    shape = pad["defaultPad"]
    w, h = shape["width"], shape["height"]
    if shape["padType"] == "RECT":
        return box(-w/2, -h/2, w/2, h/2)
    check(shape["padType"] in ("OVAL", "ELLIPSE"), "Unexpected pad shape")
    if w == h:
        return Point(0, 0).buffer(w/2, quad_segs=64)
    dx, dy = max(w-h, 0)/2, max(h-w, 0)/2
    return LineString([(-dx, -dy), (dx, dy)]).buffer(min(w, h)/2, quad_segs=64)


def cached_fill(data):
    # EasyEDA's cached polygons use 10 mil units, unlike tracks and pads.
    shapes = []
    for part in data["pourFill"]:
        check(part["fill"] and part["strokeWidth"] == 0, "Unexpected fill style")
        for path in part["path"]:
            check(path[2] == "L", "Expected linear fill path")
            coords = [10*x for x in path[:2] + path[3:]]
            check(len(coords) % 2 == 0, "Truncated polygon")
            # KiCad connects internal cutouts to the outline with retraced edges.
            shapes.append(Polygon(zip(coords[::2], coords[1::2])).buffer(0))
    return unary_union(shapes)


def audit(path):
    libs = defaultdict(dict)
    parts, footprints, pin_nets, pours, fills = {}, {}, {}, {}, {}
    declared = set()
    copper = defaultdict(list)
    holes, floating = [], []
    for line in path.read_text().splitlines():
        head, b = map(json.loads, line.removesuffix("|").split("||", 1))
        t, key = head["type"], head.get("id")
        if t == "DOCHEAD":
            doc, uid = b["docType"], b["uuid"]
        if doc == "FOOTPRINT" and t == "PAD":
            libs[uid][key] = b
        if doc != "PCB":
            continue
        if t == "NET":
            declared.add(json.loads(key)[1])
        elif t == "COMPONENT":
            parts[key] = b
        elif t == "ATTR" and b["key"] == "Footprint":
            footprints[b["parentId"]] = b["value"]
        elif t == "PAD_NET":
            _, part, num, pid = json.loads(key)
            pin_nets[part, pid] = (num, b["padNet"])
        elif t == "LINE" and b["layerId"] in LAYERS:
            segment = LineString([(b["startX"], b["startY"]), (b["endX"], b["endY"])])
            copper[b["netName"]].append(((b["layerId"],), segment.buffer(b["width"]/2, quad_segs=64)))
        elif t == "VIA":
            at = Point(b["centerX"], b["centerY"])
            shape = at.buffer(b["viaDiameter"]/2, quad_segs=64)
            holes.append((b["netName"], key, shape))
            copper[b["netName"]].append((LAYERS, shape))
        elif t == "POUR":
            pours[key] = (b["layerId"], b["netName"], b["width"])
        elif t == "POURED":
            fills[json.loads(key)[1]] = cached_fill(b)

    actual = {}
    for part, comp in parts.items():
        ref = comp["attrs"]["Unique ID"]
        for pid, pad in libs[footprints[part]].items():
            num, net = pin_nets.pop((part, pid), (pad["num"], ""))
            check(num == pad["num"], f"{ref}.{num} pad number mismatch")
            name = f"{ref}.{num}"
            s = rotate(pad_shape(pad), pad["padAngle"], origin=(0, 0))
            s = translate(s, pad["centerX"], pad["centerY"])
            s = rotate(s, comp["angle"], origin=(0, 0))
            s = translate(s, comp["x"], comp["y"])
            if pad["hole"]:
                holes.append((net, name, s))  # pad envelope includes its drill
            if not net and (num or pad["hole"]):
                floating.append((LAYERS if pad["hole"] else (pad["layerId"],), s))
            if net:
                check(actual.setdefault((ref, num), net) == net, name + " conflicting nets")
                copper[net].append((LAYERS if pad["layerId"] == 12 else (pad["layerId"],), s))
    check(not pin_nets, "Orphan PAD_NET")
    expected = connections()
    check(expected == actual, str(expected.items() ^ actual.items()))
    check(declared == set(expected.values()) == set(copper), "NET table mismatch")
    check(pours.keys() == fills.keys() and len(pours) == 2, "Missing or orphan fill")
    for key, (layer, net, width) in pours.items():
        plane = fills[key]
        check(plane.geom_type == "Polygon" and not plane.is_empty, net + " split plane")
        copper[net].append(((layer,), plane))
        gaps = [(plane.distance(s), ref) for other, ref, s in holes if other != net]
        gap, ref = min(gaps)
        # Conservatively reserve another half outline width for editor rendering.
        margin = gap - width/2
        print(f"{net}: {len(gaps)} checks, minimum {gap:.3f} mil, after reserve {margin:.3f} mil")
        check(margin >= MIN_MIL, f"{net} clearance near {ref} below {MIN_MIL} mil")

    # Include floating pads and locating holes in spacing checks.
    for layer in LAYERS:
        items = [(net, s) for net, shapes in copper.items() for layers, s in shapes if layer in layers]
        items.extend((None, s) for layers, s in floating if layer in layers)
        gap = min(s.distance(other) for i, (net, s) in enumerate(items)
                  for name, other in items[:i] if not net or name != net)
        print(f"Layer {layer}: minimum spacing {gap * .0254:.4f} mm")
        check(gap * .0254 >= .2 - 1e-5, f"Layer {layer} spacing below 0.2 mm")

    # A through pad or via joins only its own copper on the different layers.
    for net, shapes in copper.items():
        seen, pending = {0}, [0]
        while pending:
            layers, shape = shapes[pending.pop()]
            for i, (other_layers, other) in enumerate(shapes):
                if i not in seen and set(layers).intersection(other_layers) and shape.intersects(other):
                    seen.add(i)
                    pending.append(i)
        check(len(seen) == len(shapes), f"Disconnected copper on {net}")
    print(f"{len(declared)} declared nets match the schematic and are geometrically connected.")


if __name__ == "__main__":
    audit(Path(sys.argv[1]) if len(sys.argv) > 1 else PCB)
