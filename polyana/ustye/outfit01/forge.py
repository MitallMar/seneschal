"""Common metalwork blanks for E16, E39 and EQ17, built before any individual fitting."""

import sys
from pathlib import Path

from base import SCULTA, fresh, save
from equipment.pipeline import sculta
from equipment.primitives import box, circle, loft, prism, shift, spin


def program(low):
    pieces = {}

    def put(name, shape):
        pieces[name] = shape + " | flat()"

    def pin(name, x, z, r, d):
        k = 8 if low else 16
        shape = loft(
            [
                (-1, circle(r, k * 0 + r, k)),
                (d * 0.6, circle(r, r, k)),
                (d, circle(0.72 * r, 0.72 * r, k)),
            ]
        )
        put(name, shape + spin(x=90) + shift(x, -3, z))

    # A pass between two peaks and a rising sun. The same cut appears on the brow and the buckle.
    outer = [
        (-40, 31),
        (-31, 40),
        (31, 40),
        (40, 31),
        (40, -4),
        (30, -20),
        (0, -44),
        (-30, -20),
        (-40, -4),
    ]
    put("Bronze_plate", prism(outer[::-1], 0, 6, 0.07 if not low else 0))
    put("Midnight_inset", prism([(x * 0.865, z * 0.865) for x, z in outer[::-1]], -3.6, 3))
    peak = [(-32, -13), (-16, 15), (0, -2), (16, 15), (32, -13), (16, 3), (0, -17), (-16, 3)]
    put("Gold_pass", prism(peak[::-1], -6.2, 3.8, 0.05 if not low else 0))
    pin("Gold_sun", 0, 20, 8.5, 6.3)
    if not low:
        for i, x in enumerate((-31, 31)):
            pin("Gold_pin" + str(i), x, 28, 2.4, 3.7)
        pin("Gold_rivet", 0, -26, 3.8, 4)
        for i, z in enumerate((-23, 23)):
            put("Bronze_strut" + str(i), box([57, 9, 7], [0, 0, z], 1))
        for i, x in enumerate((-26, 26)):
            put("Bronze_bar" + str(i), box([7, 9, 46], [x, 0, 0], 1))
        put("Gold_tongue", box([45, 8, 7], [5, -4, 0], 1))
    else:
        put(
            "Bronze_frame",
            box([58, 8, 53], [0, 0, 0]) + " | cut(" + box([46, 20, 40], [0, 0, 0]) + ")",
        )
        put("Gold_tongue", box([45, 8, 7], [5, -4, 0]))
    return 'units("m")\n' + "\n".join(
        name + " = " + formula for name, formula in pieces.items()
    ) + "\n", pieces


def build(out):
    folder = fresh(out)
    results = {}
    for low, tag in [(False, "hardware"), (True, "hardware_lod")]:
        scene, parts = program(low)
        results[tag] = sculta(scene, parts, folder, tag, SCULTA)
    save(folder / "receipt.json", results)
    print(results)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
