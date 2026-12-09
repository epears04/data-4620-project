"""Draw boxes on an uploaded photo and download each one as a 150x150 JPEG.

Python 3.10 or newer:

    streamlit run cropping-tool/annotate.py
"""

from __future__ import annotations

import base64
import io
import json
import zipfile

import streamlit as st
from PIL import Image, ImageOps

PATCH = 150
MAX_CANVAS_WIDTH = 900
MAX_CANVAS_HEIGHT = 700
LABELS = ("empty", "occupied")

_CANVAS = st.components.v2.component(
    "patch_canvas",
    html='<canvas id="photo"></canvas>',
    css="canvas { cursor: crosshair; touch-action: none; display: block; }",
    js="""
export default function (component) {
  const { data, parentElement, setTriggerValue } = component
  const canvas = parentElement.querySelector("#photo")
  const ctx = canvas.getContext("2d")
  const memory = canvas._memory || (canvas._memory = { url: "", image: null, drag: null })

  const width = data.width
  const height = data.height
  canvas.width = width
  canvas.height = height

  function color(label) {
    return label === "occupied" ? "#b42318" : "#1b7f3a"
  }

  function draw() {
    ctx.clearRect(0, 0, width, height)
    if (memory.image) ctx.drawImage(memory.image, 0, 0, width, height)
    ctx.lineWidth = 2
    ctx.font = "14px sans-serif"
    for (const box of data.boxes || []) {
      ctx.strokeStyle = color(box.label)
      ctx.fillStyle = "rgba(0, 0, 0, 0.12)"
      ctx.fillRect(box.left, box.top, box.width, box.height)
      ctx.strokeRect(box.left, box.top, box.width, box.height)
      ctx.fillStyle = ctx.strokeStyle
      ctx.fillText(box.label, box.left + 4, Math.max(14, box.top - 4))
    }
    const drag = memory.drag
    if (!drag) return
    ctx.strokeStyle = color(data.label)
    ctx.strokeRect(drag.x, drag.y, drag.w, drag.h)
  }

  function point(event) {
    const rect = canvas.getBoundingClientRect()
    return {
      x: (event.clientX - rect.left) * (canvas.width / rect.width),
      y: (event.clientY - rect.top) * (canvas.height / rect.height),
    }
  }

  if (memory.url !== data.imageUrl) {
    memory.url = data.imageUrl
    memory.image = null
    const image = new Image()
    image.onload = () => {
      if (memory.url !== data.imageUrl) return
      memory.image = image
      draw()
    }
    image.src = data.imageUrl
  }

  canvas.onpointerdown = (event) => {
    const start = point(event)
    memory.drag = { x0: start.x, y0: start.y, x: start.x, y: start.y, w: 0, h: 0 }
    canvas.setPointerCapture(event.pointerId)
  }
  canvas.onpointermove = (event) => {
    const drag = memory.drag
    if (!drag) return
    const current = point(event)
    drag.x = Math.min(drag.x0, current.x)
    drag.y = Math.min(drag.y0, current.y)
    drag.w = Math.abs(current.x - drag.x0)
    drag.h = Math.abs(current.y - drag.y0)
    draw()
  }
  canvas.onpointerup = () => {
    const drag = memory.drag
    memory.drag = null
    if (!drag || drag.w < 3 || drag.h < 3) {
      draw()
      return
    }
    setTriggerValue("added", {
      label: data.label,
      left: drag.x,
      top: drag.y,
      width: drag.w,
      height: drag.h,
    })
  }

  draw()
}
""",
)


def canvas_size(width: int, height: int) -> tuple[int, int]:
    scale = min(MAX_CANVAS_WIDTH / width, MAX_CANVAS_HEIGHT / height, 1)
    return max(1, round(width * scale)), max(1, round(height * scale))


def to_image_boxes(
    boxes: list[dict], image_size: tuple[int, int], displayed: tuple[int, int]
) -> list[dict]:
    """Map canvas-pixel boxes onto the original image.

    The photo is stretched to the canvas, so x and y scale separately.
    """
    scale_x = image_size[0] / displayed[0]
    scale_y = image_size[1] / displayed[1]
    return [
        {
            "label": box.get("label") or "empty",
            "left": box["left"] * scale_x,
            "top": box["top"] * scale_y,
            "width": box["width"] * scale_x,
            "height": box["height"] * scale_y,
        }
        for box in boxes
    ]


def crop_patch(image: Image.Image, box: dict) -> Image.Image | None:
    left = max(0, round(box["left"]))
    top = max(0, round(box["top"]))
    right = min(image.width, round(box["left"] + box["width"]))
    bottom = min(image.height, round(box["top"] + box["height"]))
    if right - left < 1 or bottom - top < 1:
        return None
    return image.crop((left, top, right, bottom)).resize(
        (PATCH, PATCH), Image.Resampling.LANCZOS
    )


def export_zip(image: Image.Image, boxes: list[dict]) -> bytes:
    archive = io.BytesIO()
    lines = []
    saved = []
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for box in boxes:
            patch = crop_patch(image, box)
            if patch is None:
                continue
            name = f"{len(lines):03d}.jpg"
            payload = io.BytesIO()
            patch.save(payload, format="JPEG", quality=95)
            zf.writestr(name, payload.getvalue())
            code = 1 if box["label"] == "occupied" else 0
            lines.append(f"{name} {code}")
            saved.append(
                {
                    "file": name,
                    "label": code,
                    "xyxy": [
                        round(box["left"], 1),
                        round(box["top"], 1),
                        round(box["left"] + box["width"], 1),
                        round(box["top"] + box["height"], 1),
                    ],
                }
            )
        zf.writestr("labels.txt", ("\n".join(lines) + "\n") if lines else "")
        zf.writestr(
            "boxes.json",
            json.dumps(
                {"width": image.width, "height": image.height, "boxes": saved},
                indent=2,
            ),
        )
    return archive.getvalue()


def _load_image(upload) -> Image.Image:
    return ImageOps.exif_transpose(Image.open(upload)).convert("RGB")


def _jpeg_data_url(image: Image.Image, size: tuple[int, int]) -> str:
    preview = image if image.size == size else image.resize(size, Image.Resampling.LANCZOS)
    payload = io.BytesIO()
    preview.save(payload, format="JPEG", quality=85)
    encoded = base64.b64encode(payload.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _canvas_key() -> str:
    return f"boxes-{st.session_state.get('file_id', '')}"


def _remember_box() -> None:
    added = st.session_state[_canvas_key()]["added"]
    if added:
        st.session_state.setdefault("patches", []).append(dict(added))


def undo_box() -> None:
    patches = st.session_state.get("patches") or []
    if patches:
        st.session_state.patches = patches[:-1]


def clear_boxes() -> None:
    st.session_state.patches = []


def main() -> None:
    st.set_page_config(page_title="150x150 patches")
    st.title("150x150 patches")
    st.caption(
        "Drag a rectangle around each spot. New boxes use the label below. "
        "Undo removes the last box."
    )

    upload = st.file_uploader("Image", type=["png", "jpg", "jpeg", "webp"])
    if upload is None:
        st.stop()

    image = _load_image(upload)
    displayed = canvas_size(*image.size)
    file_id = f"{upload.name}:{upload.size}"
    if st.session_state.get("file_id") != file_id:
        st.session_state.file_id = file_id
        st.session_state.patches = []

    label = st.segmented_control(
        "Label for new boxes",
        LABELS,
        default="empty",
        required=True,
        key="next-label",
    )
    boxes = list(st.session_state.get("patches") or [])
    _CANVAS(
        key=_canvas_key(),
        data={
            "imageUrl": _jpeg_data_url(image, displayed),
            "width": displayed[0],
            "height": displayed[1],
            "label": label or "empty",
            "boxes": boxes,
        },
        width=displayed[0],
        height=displayed[1],
        on_added_change=_remember_box,
    )

    with st.container(horizontal=True):
        st.button("Undo", disabled=not boxes, on_click=undo_box)
        st.button("Clear", disabled=not boxes, on_click=clear_boxes)

    kept = []
    patches = []
    captions = []
    alts = []
    for box in to_image_boxes(boxes, image.size, displayed):
        patch = crop_patch(image, box)
        if patch is None:
            continue
        kept.append(box)
        patches.append(patch)
        captions.append(f"{len(patches) - 1:03d} {box['label']}")
        alts.append(f"Crop {len(patches)} labeled {box['label']}")

    if not patches:
        return

    st.image(patches, caption=captions, width=PATCH, alt=alts)
    st.download_button(
        "Download patches",
        data=export_zip(image, kept),
        file_name="patches.zip",
        mime="application/zip",
    )


if __name__ == "__main__":
    main()
