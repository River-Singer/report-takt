const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

function pxToIn(px) {
  return px / 96;
}

function color(value, fallback = "0F172A") {
  if (!value) return fallback;
  return String(value).replace(/^#/, "").toUpperCase();
}

function addText(slide, element) {
  const style = element.style || {};
  slide.addText(element.text || "", {
    x: pxToIn(element.x),
    y: pxToIn(element.y),
    w: pxToIn(element.w),
    h: pxToIn(element.h),
    fontFace: style.font_face || "Microsoft YaHei",
    fontSize: style.font_pt || 10.5,
    color: color(style.color),
    bold: Boolean(style.bold),
    align: style.align || "left",
    valign: "mid",
    fit: "shrink",
    margin: 0,
    breakLine: false,
  });
}

function addShape(slide, pptx, element) {
  const style = element.style || {};
  slide.addShape(pptx.ShapeType.rect, {
    x: pxToIn(element.x),
    y: pxToIn(element.y),
    w: pxToIn(element.w),
    h: pxToIn(element.h),
    fill: { color: color(style.fill, "FFFFFF") },
    line: { color: color(style.line, "CBD5E1"), width: 0.75 },
    radius: pxToIn(style.radius_px || 0),
  });
}

function addConnector(slide, pptx, element) {
  const style = element.style || {};
  slide.addShape(pptx.ShapeType.line, {
    x: pxToIn(element.x),
    y: pxToIn(element.y),
    w: pxToIn(element.w),
    h: pxToIn(element.h),
    line: {
      color: color(style.line, "2563EB"),
      width: style.width || 1.5,
      dashType: style.dash || "solid",
      endArrowType: style.arrow ? "triangle" : "none",
    },
  });
}

function addSvgPathAsNativeConnectors(slide, pptx, element) {
  const style = element.style || {};
  const points = element.points || [];
  for (let index = 0; index < points.length - 1; index += 1) {
    const start = points[index];
    const end = points[index + 1];
    slide.addShape(pptx.ShapeType.line, {
      x: pxToIn(element.x + start.x),
      y: pxToIn(element.y + start.y),
      w: pxToIn(end.x - start.x),
      h: pxToIn(end.y - start.y),
      line: {
        color: color(style.line, "2563EB"),
        width: style.width || 1.5,
        dashType: style.dash || "solid",
        endArrowType:
          style.arrow && index === points.length - 2 ? "triangle" : "none",
      },
    });
  }
}

function addImage(slide, element) {
  const style = element.style || {};
  const width = pxToIn(element.w);
  const height = pxToIn(element.h);
  const options = {
    path: element.source_path || element.src,
    x: pxToIn(element.x),
    y: pxToIn(element.y),
    w: width,
    h: height,
    sizing: {
      type: style.fit === "contain" ? "contain" : "cover",
      w: width,
      h: height,
    },
  };
  slide.addImage(options);
}

async function compile(layoutPath, outputPath) {
  const layoutIr = JSON.parse(fs.readFileSync(layoutPath, "utf8"));
  const pptx = new pptxgen();
  pptx.defineLayout({
    name: "CUSTOM_WIDE",
    width: pxToIn(layoutIr.canvas_px.w),
    height: pxToIn(layoutIr.canvas_px.h),
  });
  pptx.layout = "CUSTOM_WIDE";
  pptx.author = "AI PPT Generator";
  pptx.subject = "Editable enterprise report deck";
  pptx.title = "AI PPT Generator Output";
  pptx.company = "AI PPT Generator";
  pptx.lang = "zh-CN";

  for (const slideIr of layoutIr.slides) {
    const slide = pptx.addSlide();
    slide.background = { color: "FFFFFF" };
    for (const element of slideIr.elements) {
      if (element.type === "shape") addShape(slide, pptx, element);
      else if (element.type === "connector") addConnector(slide, pptx, element);
      else if (element.type === "svg_path") addSvgPathAsNativeConnectors(slide, pptx, element);
      else if (element.type === "image") addImage(slide, element);
      else addText(slide, element);
    }
  }

  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  await pptx.writeFile({ fileName: outputPath });
}

if (require.main === module) {
  const [, , layoutPath, outputPath] = process.argv;
  if (!layoutPath || !outputPath) {
    console.error("Usage: node core/compilers/pptx_compiler.js <layout_ir.json> <output.pptx>");
    process.exit(2);
  }
  compile(layoutPath, outputPath).catch((err) => {
    console.error(err);
    process.exit(1);
  });
}

module.exports = { compile };
