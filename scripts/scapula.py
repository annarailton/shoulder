"""Partition the source bone along the annotated surface, preserving every face."""

import gzip
import hashlib
import json
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Order corresponds to the byte values in the per-triangle surface annotation.
REGIONS = [
    (
        "remainder",
        "Remaining scapular surface",
        "Scapula",
        "Includes the blade, spine and borders outside the five labelled regions.",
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
    labels = gzip.decompress((HERE / "scapula-surface.bin.gz").read_bytes())
    assert len(labels) * 3 == len(indices) and set(labels) == set(range(len(REGIONS)))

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
    for group, (slug, *_) in enumerate(REGIONS):
        faces = [
            v
            for face, label in enumerate(labels)
            if label == group
            for v in indices[3 * face : 3 * face + 3]
        ]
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
        name = "Scapula_" + slug
        parts.append(({**node, "name": name}, dict(name=name, primitives=[primitive])))
    binary.extend(bytes(-len(binary) % 4))
    return parts
