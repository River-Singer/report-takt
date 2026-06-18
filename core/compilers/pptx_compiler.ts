import pptxgen from "pptxgenjs";
import fs from "node:fs";
import path from "node:path";

type ElementIR = {
  element_id: string;
  type: "text" | "rich_text" | "shape" | "connector" | "svg_path" | "image";
  x: number;
  y: number;
  w: number;
  h: number;
  text?: string;
  shape?: string;
  style?: Record<string, any>;
  points?: Array<{ x: number; y: number }>;
  src?: string;
  source_path?: string;
};

function pxToIn(px: number): number {
  return px / 96;
}

function color(value?: string, fallback = "0F172A"): string {
  return (value || fallback).replace(/^#/, "").toUpperCase();
}

export async function compileLayoutToPptx(layoutPath: string, outputPath: string) {
  const layoutIr = JSON.parse(fs.readFileSync(layoutPath, "utf8"));
  const pptx = new pptxgen();
  pptx.defineLayout({
    name: "CUSTOM_WIDE",
    width: pxToIn(layoutIr.canvas_px.w),
    height: pxToIn(layoutIr.canvas_px.h),
  });
  pptx.layout = "CUSTOM_WIDE";
  pptx.author = "AI PPT Generator";

  for (const slideIr of layoutIr.slides) {
    const slide = pptx.addSlide();
    slide.background = { color: "FFFFFF" };
    for (const el of slideIr.elements as ElementIR[]) {
      const x = pxToIn(el.x);
      const y = pxToIn(el.y);
      const w = pxToIn(el.w);
      const h = pxToIn(el.h);
      const style = el.style || {};

      if (el.type === "shape") {
        slide.addShape(pptx.ShapeType.rect, {
          x, y, w, h,
          fill: { color: color(style.fill, "FFFFFF") },
          line: { color: color(style.line, "CBD5E1"), width: 0.75 },
        });
      } else if (el.type === "connector") {
        slide.addShape(pptx.ShapeType.line, {
          x, y, w, h,
          line: {
            color: color(style.line, "2563EB"),
            width: style.width || 1.5,
            dashType: style.dash || "solid",
            endArrowType: style.arrow ? "triangle" : "none",
          },
        });
      } else if (el.type === "svg_path") {
        const points = el.points || [];
        for (let index = 0; index < points.length - 1; index += 1) {
          const start = points[index];
          const end = points[index + 1];
          slide.addShape(pptx.ShapeType.line, {
            x: pxToIn(el.x + start.x),
            y: pxToIn(el.y + start.y),
            w: pxToIn(end.x - start.x),
            h: pxToIn(end.y - start.y),
            line: {
              color: color(style.line, "2563EB"),
              width: style.width || 1.5,
              dashType: style.dash || "solid",
              endArrowType:
                style.arrow && index === points.length - 2
                  ? "triangle"
                  : "none",
            },
          });
        }
      } else if (el.type === "image") {
        slide.addImage({
          path: el.source_path || el.src || "",
          x, y, w, h,
          sizing: {
            type: style.fit === "contain" ? "contain" : "cover",
            w,
            h,
          },
        });
      } else {
        slide.addText(el.text || "", {
          x, y, w, h,
          fontFace: style.font_face || "Microsoft YaHei",
          fontSize: style.font_pt || 10.5,
          color: color(style.color),
          bold: Boolean(style.bold),
          align: style.align || "left",
          valign: "mid",
          fit: "shrink",
          margin: 0,
        });
      }
    }
  }

  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  return pptx.writeFile({ fileName: outputPath });
}
