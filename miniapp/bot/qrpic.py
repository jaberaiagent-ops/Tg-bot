"""The connect QR as a picture, quickly (2026-12-27).

The styled drawer of the qrcode package took 1.0-1.2 s on the server and gave a 60-110 KB file, so the
QR came late, above all on slow phone networks. This draws the same look (red in the middle, navy at the
corners) in a few hundredths of a second, in a file of a few KB.
"""
import os

from PIL import Image
import qrcode

BOX, BORDER, STEPS = 9, 3, 24
CENTER, EDGE = (214, 32, 39), (27, 36, 84)


def draw(data):
    qr = qrcode.QRCode(version=None, box_size=1, border=BORDER,
                       error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(data)
    qr.make(fit=True)
    n = qr.modules_count + 2 * BORDER
    dark = Image.new("L", (n, n), 0)
    dark.putdata([255 if v else 0 for row in qr.get_matrix() for v in row])   # with its white border
    # one colour per module keeps the file small
    step = Image.radial_gradient("L").resize((n, n), Image.BILINEAR).point(
        [1 + min(STEPS - 1, i * STEPS // 256) for i in range(256)])
    pal = [255, 255, 255]
    for i in range(STEPS):
        pal += [a + (b - a) * i // (STEPS - 1) for a, b in zip(CENTER, EDGE)]
    img = Image.new("P", (n, n), 0)
    img.putpalette(pal)
    img.paste(step, (0, 0), dark)
    return img.resize((n * BOX, n * BOX), Image.NEAREST)


def save(data, path):
    tmp = path + ".part"
    draw(data).save(tmp, "PNG", optimize=True)
    os.replace(tmp, path)
    return True
