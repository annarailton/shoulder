"""Partition the source bone along the annotated surface, preserving every face."""

import gzip
import hashlib
import json
import math
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent

# The annotation stores one signed field per landmark, in the order below.
REGIONS = [
    (
        "remainder",
        "Scapula",
        "Scapula",
        "",
        "",
        "",
    ),
    (
        "acromion",
        "Acromion",
        "Acromion",
        "Forms the bony roof over the shoulder and meets the outer end of the clavicle.",
        "Attachment for the middle deltoid and trapezius.",
        "",
    ),
    (
        "coracoid",
        "Coracoid process",
        "Processus coracoideus",
        "Projects forwards from the scapula and anchors muscles and ligaments that support the shoulder.",
        "The short head of biceps and coracobrachialis arise from its tip. Pectoralis minor attaches to its medial border and upper surface.",
        "",
    ),
    (
        "glenoid",
        "Glenoid fossa",
        "Cavitas glenoidalis",
        "Forms the shallow socket in which the head of the humerus moves.",
        "The glenoid labrum attaches around its rim.",
        "glenoid cavity shoulder socket",
    ),
    (
        "supraspinous",
        "Supraspinous fossa",
        "Fossa supraspinata",
        "The hollow above the scapular spine provides an origin for supraspinatus.",
        "Supraspinatus arises from the medial part of this fossa.",
        "supraspinatus fossa",
    ),
    (
        "infraspinous",
        "Infraspinous fossa",
        "Fossa infraspinata",
        "The broad hollow below the scapular spine provides an origin for infraspinatus.",
        "Infraspinatus arises from the medial part of this fossa.",
        "infraspinatus fossa",
    ),
]


def split_surface_contours(decoded):
    """Cut the bone surface along each landmark's interpolated zero contour."""
    contours = memoryview(
        gzip.decompress((HERE / "scapula-contours.bin.gz").read_bytes())
    ).cast("b")
    count = len(decoded["positions"])
    if len(contours) != count * (len(REGIONS) - 1) or 0 in contours:
        raise ValueError("Invalid scapular contour annotation")
    fields = {
        region: contours[(region - 1) * count : region * count]
        for region in range(1, len(REGIONS))
    }
    intersections = {}
    groups = [[] for _ in REGIONS]

    def intersection(i, j, region):
        edge = (region, min(i, j), max(i, j))
        if edge not in intersections:
            field = fields[region]
            t = field[i] / (field[i] - field[j])
            intersections[edge] = len(decoded["positions"])
            for key in ("positions", "normals"):
                values = decoded[key]
                point = [a + t * (b - a) for a, b in zip(values[i], values[j])]
                if key == "normals":
                    length = math.hypot(*point)
                    point = [component / length for component in point]
                values.append(point)
        return intersections[edge]

    for offset in range(0, len(decoded["indices"]), 3):
        triangle = decoded["indices"][offset : offset + 3]
        regions = [
            region
            for region, field in fields.items()
            if any(field[i] > 0 for i in triangle)
        ]
        if not regions:
            groups[0].extend(triangle)
            continue
        # Landmark contours are disjoint on this source mesh.
        (region,) = regions
        field = fields[region]
        polygons = {0: [], region: []}
        for i, j in zip(triangle, triangle[1:] + triangle[:1]):
            inside = field[i] > 0
            polygons[region if inside else 0].append(i)
            if inside != (field[j] > 0):
                crossing = intersection(i, j, region)
                for polygon in polygons.values():
                    polygon.append(crossing)
        for region, polygon in polygons.items():
            for k in range(1, len(polygon) - 1):
                groups[region].extend((polygon[0], polygon[k], polygon[k + 1]))
    return groups


def partition(gltf, node, path, binary):
    """Return child nodes and meshes with tight bounds for picking and framing."""
    decoded = json.loads(
        subprocess.check_output(["node", HERE / "read_scapula.mjs", path])
    )
    indices = decoded["indices"]
    index_bytes = struct.pack(f"<{len(indices)}H", *indices)
    if (
        hashlib.sha256(index_bytes).hexdigest()
        != "7f6f4e4bc2530d3bbc20243d8759d6992a19f28d8f68e7b6621dbd3cce51921d"
    ):
        raise ValueError("Scapula topology differs from the annotated atlas release")

    def accessor(values, component, shape, fmt, target):
        binary.extend(bytes(-len(binary) % 4))
        data = b"".join(struct.pack(fmt, *value) for value in values)
        view = dict(
            buffer=0, byteOffset=len(binary), byteLength=len(data), target=target
        )
        binary.extend(data)
        item = dict(
            bufferView=len(gltf["bufferViews"]),
            componentType=component,
            type=shape,
            count=len(values),
        )
        if shape == "VEC3":
            item.update(
                min=list(map(min, zip(*values))), max=list(map(max, zip(*values)))
            )
        gltf["bufferViews"].append(view)
        gltf["accessors"].append(item)
        return len(gltf["accessors"]) - 1

    parts = []
    for faces, (slug, *_) in zip(split_surface_contours(decoded), REGIONS, strict=True):
        originals = list(dict.fromkeys(faces))
        local = {v: i for i, v in enumerate(originals)}
        primitive = dict(gltf["meshes"][node["mesh"]]["primitives"][0])
        primitive.update(
            attributes={
                attr: accessor(
                    [decoded[source][v] for v in originals], 5126, "VEC3", "<3f", 34962
                )
                for attr, source in (("POSITION", "positions"), ("NORMAL", "normals"))
            },
            indices=accessor([(local[v],) for v in faces], 5123, "SCALAR", "<H", 34963),
        )
        name = node["name"] if slug == "remainder" else "Scapula_" + slug
        parts.append(({**node, "name": name}, dict(name=name, primitives=[primitive])))
    binary.extend(bytes(-len(binary) % 4))
    return parts
