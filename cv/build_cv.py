#!/usr/bin/env python3
"""Generate 2-page Editorial Minimal A4 CV in FigCraft from cv.json and export PDF/PNG.

Usage:
  python3 cv/build_cv.py --lang en --variant ats
  python3 cv/build_cv.py --lang id --variant hrd
  python3 cv/build_cv.py --lang all --variant ats
"""

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_CLI = "/Users/amarkhoirudin/Kantor/belajar/figcraft/target/release/figcraft-cli"
PAGE_W, PAGE_H = 595, 842
PAD_X, PAD_TOP = 44, 38
CONTENT_W = PAGE_W - PAD_X * 2  # 507 pt

FONT = "Avenir Next"
COLORS = {
    "paper": "#FFFFFF",
    "surface": "#F8FAFC",
    "ink": "#111827",
    "body": "#374151",
    "muted": "#4B5563",
    "subtle": "#6B7280",  # 4.83:1 on #FFFFFF (WCAG AA pass)
    "border": "#E5E7EB",
    "accent": "#0F766E",
}


class FigCraftMCP:
    def __init__(self, cli_path: str, port: int):
        self.proc = subprocess.Popen(
            [cli_path, "mcp", "--attach", str(port)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self._id = 0
        self._send(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "cv-builder", "version": "1.0"},
            },
        )
        self._notify("notifications/initialized")

    def _notify(self, method: str, params: dict | None = None):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def _send(self, method: str, params: dict):
        self._id += 1
        req = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        self.proc.stdin.write(json.dumps(req) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read()
            raise RuntimeError(f"FigCraft MCP closed unexpectedly: {err.strip()}")
        resp = json.loads(line)
        if "error" in resp:
            raise RuntimeError(f"MCP error on {method}: {resp['error']}")
        return resp["result"]

    def call(self, tool: str, arguments: dict):
        res = self._send("tools/call", {"name": tool, "arguments": arguments})
        if res.get("isError"):
            raise RuntimeError(f"Tool {tool} failed: {res.get('content')}")
        for item in res.get("content", []):
            if item.get("type") == "text":
                try:
                    return json.loads(item["text"])
                except json.JSONDecodeError:
                    return item["text"]
        return res

    def close(self):
        if self.proc.stdin:
            self.proc.stdin.close()
        self.proc.wait(timeout=5)


def txt(
    text: str,
    size: float,
    color: str,
    style: str = "Regular",
    width: float | None = None,
    line_height: float | None = None,
    letter_spacing: float | None = None,
    name: str = "Text",
) -> dict:
    props = {
        "fontFamily": FONT,
        "fontStyle": style,
        "fontSize": size,
        "fill": color,
    }
    if line_height is not None:
        props["lineHeight"] = line_height
    if letter_spacing is not None:
        props["letterSpacing"] = letter_spacing
    node = {"type": "text", "name": name, "text": text, "props": props}
    if width is not None:
        node["width"] = width
    return node


def divider(width: float = CONTENT_W) -> dict:
    return {
        "type": "rectangle",
        "name": "Divider",
        "width": width,
        "height": 1,
        "props": {"fill": COLORS["border"]},
    }


def section_heading(label: str) -> dict:
    return txt(
        label,
        size=8.5,
        color=COLORS["accent"],
        style="Bold",
        letter_spacing=1.1,
        width=CONTENT_W,
        name=f"Heading {label}",
    )


def footer_node(name: str, page_label: str) -> dict:
    return {
        "type": "frame",
        "name": "Footer",
        "x": PAD_X,
        "y": PAGE_H - 32,
        "width": CONTENT_W,
        "height": 16,
        "props": {
            "layout": "horizontal",
            "mainAlign": "max",
            "crossAlign": "center",
        },
        "children": [
            {**txt(name, size=8, color=COLORS["subtle"], name="Footer Name"), "props": {**txt(name, size=8, color=COLORS["subtle"], name="Footer Name")["props"], "visible": False}},
            txt(page_label, size=8, color=COLORS["subtle"], name="Footer Page"),
        ],
    }


def build_page1_tree(shared: dict, loc: dict, variant: str, tag: str, x_offset: float) -> dict:
    labels = loc["labels"]
    profile_text = loc["profiles"][variant]

    # Header: asymmetric 2-column (identity + contacts left, profile photo right)
    header = {
        "type": "frame",
        "name": "Header",
        "width": CONTENT_W,
        "props": {
            "layout": "horizontal",
            "mainAlign": "spaceBetween",
            "crossAlign": "center",
            "sizingV": "hug",
        },
        "children": [
            {
                "type": "frame",
                "name": "Identity",
                "width": CONTENT_W - 86,
                "props": {"layout": "vertical", "gap": 4, "sizingV": "hug"},
                "children": [
                    txt(
                        shared["name"],
                        size=24,
                        color=COLORS["ink"],
                        style="Bold",
                        width=CONTENT_W - 86,
                        name="Full Name",
                    ),
                    txt(
                        loc["role"],
                        size=11,
                        color=COLORS["accent"],
                        style="Medium",
                        width=CONTENT_W - 86,
                        name="Role",
                    ),
                    {
                        "type": "frame",
                        "name": "Contacts",
                        "width": CONTENT_W - 86,
                        "props": {"layout": "vertical", "gap": 2, "padding": [4, 0, 0, 0], "sizingV": "hug"},
                        "children": [
                            txt(
                                f"{shared['email']}   |   {shared['location']}",
                                size=8.5,
                                color=COLORS["muted"],
                                width=CONTENT_W - 86,
                                name="Contact Line 1",
                            ),
                            txt(
                                f"{shared['linkedin']}   |   {shared['github']}",
                                size=8.5,
                                color=COLORS["accent"],
                                style="Medium",
                                width=CONTENT_W - 86,
                                name="Contact Line 2",
                            ),
                        ],
                    },
                ],
            },
            {
                "type": "ellipse",
                "name": "Profile Photo",
                "width": 70,
                "height": 70,
                "props": {
                    "fill": COLORS["border"],
                    "stroke": COLORS["border"],
                    "strokeWeight": 1,
                },
            },
        ],
    }

    # Profile summary
    profile_section = {
        "type": "frame",
        "name": "Profile Section",
        "width": CONTENT_W,
        "props": {"layout": "vertical", "gap": 5, "sizingV": "hug"},
        "children": [
            section_heading(labels["profile"]),
            txt(
                profile_text,
                size=8.8,
                color=COLORS["body"],
                line_height=13.4,
                width=CONTENT_W,
                name="Profile Copy",
            ),
        ],
    }

    # Work Experience (2-column editorial timeline)
    exp_items = []
    period_w = 88
    detail_w = CONTENT_W - period_w - 14
    for exp in loc["experience"]:
        right_children = [
            txt(exp["role"], size=10, color=COLORS["ink"], style="Demi Bold", width=detail_w, name="Exp Role"),
            txt(exp["company"], size=8.8, color=COLORS["muted"], style="Medium", width=detail_w, name="Exp Company"),
        ]
        if exp.get("links"):
            right_children.append(
                txt(exp["links"], size=8, color=COLORS["accent"], style="Medium", width=detail_w, name="Exp Links")
            )
        bullets_frame = {
            "type": "frame",
            "name": "Bullets",
            "width": detail_w,
            "props": {"layout": "vertical", "gap": 2.5, "padding": [2, 0, 0, 0], "sizingV": "hug"},
            "children": [
                txt(f"•  {b}", size=8.5, color=COLORS["body"], line_height=12.6, width=detail_w, name="Bullet")
                for b in exp["bullets"]
            ],
        }
        right_children.append(bullets_frame)
        exp_items.append(
            {
                "type": "frame",
                "name": exp["company"],
                "width": CONTENT_W,
                "props": {"layout": "horizontal", "gap": 14, "crossAlign": "min", "sizingV": "hug"},
                "children": [
                    txt(
                        exp["period"],
                        size=8.5,
                        color=COLORS["subtle"],
                        style="Medium",
                        width=period_w,
                        name="Period",
                    ),
                    {
                        "type": "frame",
                        "name": "Details",
                        "width": detail_w,
                        "props": {"layout": "vertical", "gap": 2, "sizingV": "hug"},
                        "children": right_children,
                    },
                ],
            }
        )

    exp_section = {
        "type": "frame",
        "name": "Experience Section",
        "width": CONTENT_W,
        "props": {"layout": "vertical", "gap": 9, "sizingV": "hug"},
        "children": [section_heading(labels["experience"]), *exp_items],
    }

    # Technical Skills (aligned 2-column rows)
    cat_w = 112
    val_w = CONTENT_W - cat_w - 14
    skill_rows = [
        {
            "type": "frame",
            "name": f"Skill {s['category']}",
            "width": CONTENT_W,
            "props": {"layout": "horizontal", "gap": 14, "crossAlign": "min", "sizingV": "hug"},
            "children": [
                txt(s["category"], size=8.6, color=COLORS["ink"], style="Demi Bold", width=cat_w, name="Category"),
                txt(s["items"], size=8.6, color=COLORS["body"], line_height=12.6, width=val_w, name="Items"),
            ],
        }
        for s in loc["skills"]
    ]
    skills_section = {
        "type": "frame",
        "name": "Skills Section",
        "width": CONTENT_W,
        "props": {"layout": "vertical", "gap": 5, "sizingV": "hug"},
        "children": [section_heading(labels["skills"]), *skill_rows],
    }

    body_col = {
        "type": "frame",
        "name": "Page 1 Content",
        "x": PAD_X,
        "y": PAD_TOP,
        "width": CONTENT_W,
        "props": {"layout": "vertical", "gap": 14, "sizingV": "hug"},
        "children": [header, divider(), profile_section, divider(), exp_section, divider(), skills_section],
    }

    return {
        "type": "frame",
        "name": f"CV Page 1 ({tag})",
        "x": x_offset,
        "y": 0,
        "width": PAGE_W,
        "height": PAGE_H,
        "props": {"fill": COLORS["paper"], "clip": True},
        "children": [body_col, footer_node(shared["name"], f"{labels['page']} 1 / 2")],
    }


def build_page2_tree(shared: dict, loc: dict, variant: str, x_offset: float) -> dict:
    labels = loc["labels"]

    mini_header = {
        "type": "frame",
        "name": "Mini Header",
        "width": CONTENT_W,
        "props": {
            "layout": "horizontal",
            "mainAlign": "max",
            "crossAlign": "center",
            "sizingV": "hug",
        },
        "children": [
            {**txt(shared["name"], size=9.5, color=COLORS["ink"], style="Demi Bold", name="Mini Name"), "props": {**txt(shared["name"], size=9.5, color=COLORS["ink"], style="Demi Bold", name="Mini Name")["props"], "visible": False}},
            txt(loc["role"], size=8.5, color=COLORS["accent"], style="Medium", name="Mini Role"),
        ],
    }

    # 2-column grid of project blocks
    card_w = (CONTENT_W - 14) / 2  # 246.5 pt
    inner_w = card_w - 24
    projects = loc["projects"]
    rows = []
    for i in range(0, len(projects), 2):
        pair = projects[i : i + 2]
        row_cards = []
        for p in pair:
            row_cards.append(
                {
                    "type": "frame",
                    "name": f"Project {p['name']}",
                    "width": card_w,
                    "height": 116,
                    "props": {
                        "fill": COLORS["surface"],
                        "stroke": COLORS["border"],
                        "strokeWeight": 1,
                        "cornerRadius": 6,
                        "layout": "vertical",
                        "mainAlign": "spaceBetween",
                        "gap": 4,
                        "padding": 12,
                    },
                    "children": [
                        {
                            "type": "frame",
                            "name": "Top",
                            "width": inner_w,
                            "props": {"fills": [], "layout": "vertical", "gap": 3, "sizingV": "hug"},
                            "children": [
                                txt(p["name"], size=10, color=COLORS["ink"], style="Demi Bold", width=inner_w, name="Title"),
                                txt(p["tag"], size=8, color=COLORS["accent"], style="Medium", width=inner_w, name="Tag"),
                                txt(
                                    p["summary"],
                                    size=8.6,
                                    color=COLORS["body"],
                                    line_height=13,
                                    width=inner_w,
                                    name="Summary",
                                ),
                            ],
                        },
                        txt(
                            p["stack"],
                            size=8,
                            color=COLORS["muted"],
                            style="Medium",
                            width=inner_w,
                            name="Stack",
                        ),
                    ],
                }
            )
        rows.append(
            {
                "type": "frame",
                "name": f"Project Row {i // 2 + 1}",
                "width": CONTENT_W,
                "props": {"layout": "horizontal", "gap": 14, "crossAlign": "min", "sizingV": "hug"},
                "children": row_cards,
            }
        )

    projects_section = {
        "type": "frame",
        "name": "Projects Section",
        "width": CONTENT_W,
        "props": {"layout": "vertical", "gap": 10, "sizingV": "hug"},
        "children": [section_heading(labels["projects"]), *rows],
    }

    # Education & Training (same 2-column timeline as Work Experience)
    period_w = 88
    detail_w = CONTENT_W - period_w - 14
    edu_rows = [
        {
            "type": "frame",
            "name": e["institution"],
            "width": CONTENT_W,
            "props": {"layout": "horizontal", "gap": 14, "crossAlign": "min", "sizingV": "hug"},
            "children": [
                txt(e["period"], size=8.5, color=COLORS["subtle"], style="Medium", width=period_w, name="Period"),
                {
                    "type": "frame",
                    "name": "Edu Details",
                    "width": detail_w,
                    "props": {"layout": "vertical", "gap": 2, "sizingV": "hug"},
                    "children": [
                        txt(e["institution"], size=10, color=COLORS["ink"], style="Demi Bold", width=detail_w, name="School"),
                        txt(e["program"], size=8.8, color=COLORS["body"], line_height=13, width=detail_w, name="Program"),
                    ],
                },
            ],
        }
        for e in loc["education"]
    ]

    edu_section = {
        "type": "frame",
        "name": "Education Section",
        "width": CONTENT_W,
        "props": {"layout": "vertical", "gap": 10, "sizingV": "hug"},
        "children": [section_heading(labels["education"]), *edu_rows],
    }

    body_col = {
        "type": "frame",
        "name": "Page 2 Content",
        "x": PAD_X,
        "y": PAD_TOP,
        "width": CONTENT_W,
        "props": {"layout": "vertical", "gap": 18, "sizingV": "hug"},
        "children": [mini_header, divider(), projects_section, divider(), edu_section],
    }

    return {
        "type": "frame",
        "name": f"CV Page 2 ({variant})",
        "x": x_offset,
        "y": 0,
        "width": PAGE_W,
        "height": PAGE_H,
        "props": {"fill": COLORS["paper"], "clip": True},
        "children": [body_col, footer_node(shared["name"], f"{labels['page']} 2 / 2")],
    }


def render_language(mcp: FigCraftMCP, data: dict, lang: str, variant: str, base_dir: Path, y_row: int):
    shared = data["shared"]
    loc = data["locales"][lang]
    tag = f"{lang.upper()}-{variant}"

    page1 = build_page1_tree(shared, loc, variant, tag, x_offset=0)
    page2 = build_page2_tree(shared, loc, tag, x_offset=PAGE_W + 45)
    page1["y"] = y_row * (PAGE_H + 60)
    page2["y"] = y_row * (PAGE_H + 60)

    # Remove previous frames with the same names so re-runs stay clean
    doc = mcp.call("inspect_document", {"depth": 1})
    existing_ids = []
    for page in doc.get("pages", []):
        for child in page.get("children", []):
            if child.get("name") in (page1["name"], page2["name"]):
                existing_ids.append(child["id"])

    commands = []
    if existing_ids:
        commands.append({"command": "edit.delete", "params": {"ids": existing_ids}})
    commands.append({"command": "node.create", "as": "p1", "params": page1})
    commands.append({"command": "node.create", "as": "p2", "params": page2})

    photo_path = base_dir / shared["photo"]
    if photo_path.exists():
        b64 = base64.b64encode(photo_path.read_bytes()).decode("ascii")
        # children/0 = body_col -> children/0 = header -> children/1 = Profile Photo ellipse
        commands.append(
            {
                "command": "image.place",
                "params": {
                    "data": b64,
                    "target": {"$ref": "p1", "field": "children/0/children/0/children/1/id"},
                    "mode": "fill",
                },
            }
        )

    res = mcp.call("batch", {"label": f"Build CV ({tag})", "commands": commands})
    offset = 1 if existing_ids else 0
    p1_id = res[offset]["id"]
    p2_id = res[offset + 1]["id"]

    # Export each page to PNG for quick visual verification + PDF per page
    out_dir = base_dir / "out"
    out_dir.mkdir(exist_ok=True)
    p1_png = out_dir / f"CV_{lang.upper()}_{variant}_p1.png"
    p2_png = out_dir / f"CV_{lang.upper()}_{variant}_p2.png"
    p1_pdf = out_dir / f"CV_{lang.upper()}_{variant}_p1.pdf"
    p2_pdf = out_dir / f"CV_{lang.upper()}_{variant}_p2.pdf"

    mcp.call("export", {"ids": [p1_id], "format": "png", "scale": 2, "path": str(p1_png)})
    mcp.call("export", {"ids": [p2_id], "format": "png", "scale": 2, "path": str(p2_png)})
    mcp.call("export", {"ids": [p1_id], "format": "pdf", "path": str(p1_pdf)})
    mcp.call("export", {"ids": [p2_id], "format": "pdf", "path": str(p2_pdf)})

    merged_pdf = out_dir / f"CV_Amar_Khoirudin_{lang.upper()}_{variant}.pdf"
    join_bin = "/System/Library/Automator/Combine PDF Pages.action/Contents/MacOS/join"
    if os.path.exists(join_bin):
        subprocess.run([join_bin, "-o", str(merged_pdf), str(p1_pdf), str(p2_pdf)], check=True)
        p1_pdf.unlink(missing_ok=True)
        p2_pdf.unlink(missing_ok=True)
        print(f"[{tag}] Created frames {p1_id}, {p2_id} -> {merged_pdf.name}")
    else:
        print(f"[{tag}] Created frames {p1_id}, {p2_id} -> {out_dir}")
    return p1_id, p2_id, p1_png, p2_png, merged_pdf


def main():
    parser = argparse.ArgumentParser(description="Build 2-page A4 CV in FigCraft from cv.json")
    parser.add_argument("--data", default=str(Path(__file__).parent / "cv.json"))
    parser.add_argument("--lang", choices=["en", "id", "all"], default="en")
    parser.add_argument("--variant", choices=["ats", "hrd", "startup"], default="ats")
    parser.add_argument("--port", type=int, default=47800)
    parser.add_argument("--cli", default=shutil.which("figcraft-cli") or DEFAULT_CLI)
    args = parser.parse_args()

    data_path = Path(args.data).resolve()
    data = json.loads(data_path.read_text(encoding="utf-8"))
    langs = ["en", "id"] if args.lang == "all" else [args.lang]

    mcp = FigCraftMCP(args.cli, args.port)
    try:
        for idx, lang in enumerate(langs):
            render_language(mcp, data, lang, args.variant, data_path.parent, y_row=idx)
    finally:
        mcp.close()


if __name__ == "__main__":
    main()
