import base64
import io
import os
import socket

from flask import Flask, render_template, request
from PIL import Image, ImageDraw, ImageFont, ImageOps

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MAX_WIDTH = 1000


def load_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default(size)


def wrap_text(draw, text, font, max_width):
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=font) <= max_width:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def fit_text(draw, text, img_w, img_h):
    size = max(img_h // 8, 16)
    while True:
        font = load_font(size)
        lines = wrap_text(draw, text, font, img_w * 0.94)
        if len(lines) * size * 1.15 <= img_h * 0.10 or size <= 8:
            return font, lines, size
        size -= 2


def draw_block(draw, text, img_w, img_h, top):
    text = text.strip().upper()
    if not text:
        return
    font, lines, size = fit_text(draw, text, img_w, img_h)
    line_h = int(size * 1.15)
    margin = int(img_h * 0.02)
    y = margin if top else img_h - margin - line_h * len(lines)
    for line in lines:
        draw.text(
            (img_w / 2, y), line, font=font, fill="white",
            stroke_width=max(2, size // 12), stroke_fill="black", anchor="ma",
        )
        y += line_h


def make_meme(file_storage, top_text, bottom_text):
    img = Image.open(file_storage.stream)
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width > MAX_WIDTH:
        img.thumbnail((MAX_WIDTH, MAX_WIDTH * 4))
    draw = ImageDraw.Draw(img)
    draw_block(draw, top_text, img.width, img.height, top=True)
    draw_block(draw, bottom_text, img.width, img.height, top=False)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@app.route("/", methods=["GET", "POST"])
def index():
    meme, error = None, None
    if request.method == "POST":
        file = request.files.get("image")
        if not file or file.filename == "":
            error = "Please choose an image."
        else:
            try:
                meme = make_meme(
                    file,
                    request.form.get("top_text", ""),
                    request.form.get("bottom_text", ""),
                )
            except Exception:
                error = "That file could not be read as an image."
    return render_template(
        "index.html", meme=meme, error=error, hostname=socket.gethostname()
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
