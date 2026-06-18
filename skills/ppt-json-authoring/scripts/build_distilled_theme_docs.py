#!/usr/bin/env python3
"""Build clean, baseline-isomorphic enterprise theme design-system documents."""

from __future__ import annotations

import argparse
import html as html_lib
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Theme:
    filename: str
    template_id: str
    template_name: str
    display_name: str
    subtitle: str
    primary: str
    primary_dark: str
    primary_light: str
    primary_rgb: str
    success: str
    warning: str
    layout_family: str
    layout_summary: str
    typography_summary: str
    image_summary: str
    image_prompt: str
    css: str


EDITORIAL = Theme(
    filename="editorial_magazine_theme.html",
    template_id="editorial-magazine-theme",
    template_name="Editorial Magazine Theme",
    display_name="Editorial Magazine Theme",
    subtitle="电子杂志主题 · 企业汇报 UI Design System · SmartArt · DataViz · PPTX-aware",
    primary="#2563eb",
    primary_dark="#1e3a8a",
    primary_light="#dbeafe",
    primary_rgb="37,99,235",
    success="#059669",
    warning="#d97706",
    layout_family="EM01-EM10",
    layout_summary="EM01 封面、EM02 章节、EM03 大数字、EM04 引语图文、EM05 图片网格、EM06 流程、EM07 关键问题、EM08 金句、EM09 对比、EM10 主图侧文。",
    typography_summary="中文衬线标题建立编辑感；无衬线正文保障企业投影可读性；编号与来源使用等宽字体。",
    image_summary="图片强调纪实、证据与叙事节奏；允许纸感留白和轻量 framing，不生成企业页眉页脚。",
    image_prompt="生成企业汇报内容区配图，电子杂志编辑风，克制、纪实、纸面留白、清晰业务主体；纯白或浅灰背景，不包含 PPT 页眉、页脚、页码、Logo、保密级别或标题框。",
    css=r"""
        :root {
            --font-sans: "Inter", "Noto Sans SC", "Microsoft YaHei UI", "Microsoft YaHei", Arial, sans-serif;
            --font-display: "Noto Serif SC", "Source Han Serif SC", "Songti SC", serif;
            --font-num: "Inter", sans-serif;
            --color-primary: #2563eb;
            --color-primary-dark: #1e3a8a;
            --color-primary-light: #dbeafe;
            --color-success: #059669;
            --color-warning: #d97706;
            --color-dark: #0a0a0b;
            --color-ink: #0a0a0b;
            --color-muted: #475569;
            --color-soft: #f8fafc;
            --color-border: #cbd5e1;
            --color-border-light: #e2e8f0;
            --bg-canvas: #e9edf2;
            --bg-slide: #ffffff;
            --bg-muted: #f1efea;
            --text-title: #020617;
            --text-body: #334155;
            --text-muted: #64748b;
            --radius-sm: 4px;
            --radius-md: 8px;
            --radius-lg: 8px;
            --shadow-sm: 0 2px 8px rgba(15,23,42,.04);
            --shadow-md: 0 10px 30px rgba(15,23,42,.08);
        }
        .type-display, .type-h1, .type-h2, .t-h1, .spec-title, .chart-title {
            font-family: var(--font-display);
        }
        .spec-section { border-radius: 8px; }
        .slide, .slide-canvas, .enterprise-slide { background: #fff; }
        .slide-card, .card-filled { background: #f1efea; }
        .sa-card, .slide-card, .token-card { border-radius: 8px; }
        .sa-pyramid-tier { font-family: var(--font-display); font-weight: 800; }
        .sa-pyramid-tier:nth-child(1) { background: #0a0a0b; }
        .sa-pyramid-tier:nth-child(2) { background: #1e3a8a; }
        .sa-pyramid-tier:nth-child(3) { background: #2563eb; }
        .theme-swatch-1 { background: #0a0a0b; }
        .theme-swatch-2 { background: #0a1f3d; }
        .theme-swatch-3 { background: #1a2e1f; }
        .theme-swatch-4 { background: #2a1e13; }
        .theme-swatch-5 { background: #1f1a14; }
""",
)


SWISS = Theme(
    filename="swiss_theme.html",
    template_id="swiss-theme",
    template_name="Swiss Theme",
    display_name="Swiss Theme",
    subtitle="瑞士主题 · 企业汇报 UI Design System · SmartArt · DataViz · PPTX-aware",
    primary="#002fa7",
    primary_dark="#001d6c",
    primary_light="#e8efff",
    primary_rgb="0,47,167",
    success="#65a30d",
    warning="#ff6b35",
    layout_family="SW01-SW22",
    layout_summary="SW01-SW22 为锁定版式族：封面、时间线、分栏陈述、六格、分层、KPI、横向条形、对比/地图、矩阵、系统图、图片主视觉等。",
    typography_summary="无衬线字体、12/16 列网格、左上内容轴、直角模块、发丝线和单一锚点色构成统一秩序。",
    image_summary="图片使用直角裁切、无圆角、无阴影；主视觉、矩阵证据图和截图分别绑定固定比例 slot。",
    image_prompt="生成企业汇报内容区配图，Swiss International Typographic Style，12/16 列网格、1px 发丝线、单一 IKB 蓝锚点色、直角模块；纯白背景，不包含 PPT 页眉、页脚、页码、Logo、保密级别、标题框、圆角或阴影。",
    css=r"""
        :root {
            --font-sans: "Inter", "Helvetica Neue", "Noto Sans SC", "Microsoft YaHei UI", "Microsoft YaHei", Arial, sans-serif;
            --font-display: var(--font-sans);
            --font-num: "Inter", sans-serif;
            --color-primary: #002fa7;
            --color-primary-dark: #001d6c;
            --color-primary-light: #e8efff;
            --color-success: #65a30d;
            --color-warning: #ff6b35;
            --color-dark: #0a0a0a;
            --color-ink: #0a0a0a;
            --color-muted: #525252;
            --color-soft: #f5f5f3;
            --color-border: #cfcfcb;
            --color-border-light: #e5e5e1;
            --bg-canvas: #e9edf2;
            --bg-slide: #ffffff;
            --bg-muted: #f5f5f3;
            --text-title: #0a0a0a;
            --text-body: #303030;
            --text-muted: #737373;
            --radius-sm: 0;
            --radius-md: 0;
            --radius-lg: 0;
            --shadow-sm: none;
            --shadow-md: 0 8px 24px rgba(0,0,0,.07);
        }
        .type-display, .type-h1, .type-h2, .t-h1, .spec-title, .chart-title {
            font-family: var(--font-sans);
            letter-spacing: 0;
        }
        .spec-section, .card, .card-filled, .slide-card, .sa-card, .token-card,
        .chart-frame, .sa-table-wrapper, .image-slot-frame, .enterprise-slide {
            border-radius: 0;
        }
        .spec-section { box-shadow: none; }
        .slide, .slide-canvas, .enterprise-slide { background: #fff; }
        .slide-head, .slide-header { border-bottom-color: #0a0a0a; }
        .sa-process { gap: 0; }
        .sa-process-step { clip-path: none; border-right: 0; }
        .sa-process-step + .sa-process-step { border-left: 0; }
        .sa-r-center { border-radius: 0; box-shadow: none; background: #002fa7; }
        .sa-t-dot { border-radius: 0; }
        .sa-pyramid { gap: 0; }
        .sa-pyramid-tier { border-top: 1px solid rgba(255,255,255,.7); font-weight: 500; }
        .sa-pyramid-tier:nth-child(1) { background: #002fa7; }
        .sa-pyramid-tier:nth-child(2) { background: #0a0a0a; }
        .sa-pyramid-tier:nth-child(3) { background: #303030; }
        .theme-swatch-1 { background: #002fa7; }
        .theme-swatch-2 { background: #ffd500; }
        .theme-swatch-3 { background: #c5e803; }
        .theme-swatch-4 { background: #ff6b35; }
        .theme-swatch-5 { background: #0a0a0a; }
""",
)


THEMES = (EDITORIAL, SWISS)


SECTION_RULES: dict[str, list[tuple[str, str, str, str, str, str]]] = {
    "editorial-magazine-theme": [
        ("0. 规范文档定位：PPTX-aware UI Design System", "design-positioning", "baseline 提供能力目录，电子杂志主题提供编辑式叙事语法；每页先确定主叙事对象，再安排边注、证据和留白。", "避免把主题缩减为衬线字体和暖灰色，视觉差异必须落实到信息编排。", "所有文字、图片、表格和图表仍映射为可编辑原生对象，纸面感通过填充、线条和留白实现。", "禁止整页截图、装饰性旧纸纹和不可编辑的文字图片。"),
        ("1. 标题与文本层级（Typography System — 严格分级）", "title-text-hierarchy", "H1 使用中文衬线并允许 1 个语义断句；H2、正文使用无衬线；编号、页眉标签和来源使用等宽数字形成编辑索引。", "衬线标题承担观点和叙事，无衬线正文承担证据，字体对比本身就是层级。", "标题拆成独立 textbox；强调词使用独立 run，不用 SVG 文字。", "H1 最多 2 行；单行不超过 22 个汉字；禁止同时使用三种以上字重。"),
        ("2. 文本框与段落规则（Text Box & Paragraph）", "textbox-paragraph", "正文段落采用短段、首句结论、后续证据；边注与图注使用窄栏，段间距大于行间距，形成杂志式停顿。", "编辑式页面依赖阅读节奏，不用大段连续文字填满卡片。", "段落、边注、引语分别使用独立 textbox，显式设置 margin、line spacing 和 vertical anchor。", "正文每段 2–4 行；边注最多 5 行；超出时先改写，再拆栏或拆页。"),
        ("3. 栅格、边距与安全区（Grid / Margin / Safe Area）", "grid-margin-safe-area", "采用 12 列编辑网格，常用 7:5、8:4 和 5:7 非对称分栏；外边距保持宽松，图片可在内容区内出血但不得进入 company chrome。", "非对称留白为主叙事对象提供舞台，同时保留企业页眉页脚安全区。", "用确定性 x/y/w/h 映射列线；图片裁切绑定 slot，不能用 CSS overflow 模拟不可控出血。", "正文区占用不超过安全区 88%；任一窄栏宽度不得小于 220px。"),
        ("4. PPTX 对象映射（HTML/CSS → PowerPoint Object）", "pptx-object-mapping", "引语、边注、编号、图片框、细分隔线必须拆成可独立编辑对象；纸面层次不依赖滤镜。", "编辑部式层级需要对象间可调，而不是合成一张大图。", "textbox + picture placeholder + native line + group；图表优先 native chart。", "禁用 blend-mode、复杂 mask、SVG 内文字和整页位图。"),
        ("1. 排版阶层（Typography Scale）", "typography-scale", "页面只保留一个主标题层、一个证据层和一个注释层；大数字可跨越两列，但说明文字保持常规正文尺度。", "少数强层级比均匀放大更接近杂志版面。", "字号由 role token 映射到 textbox 样式，大数字与单位拆分为不同 run。", "同页视觉字号层级不超过 5 级；正文不得低于 14px。"),
        ("2. 基础原子组件（Pills / Lists / Metrics）", "atomic-components", "胶囊标签降级为细框眉标；列表使用编号、短横线和边注；KPI 使用大数字 + 小单位 + 一句解释。", "主题依赖编辑符号和文字层级，而不是大量彩色胶囊。", "眉标映射为 line + textbox；KPI 使用多个 textbox 组成 group。", "每页彩色标签不超过 3 个；KPI 组不超过 4 个。"),
        ("3. 网格容器（Bento Box Layout）", "grid-containers", "容器以图文跨栏、主图侧文、引语插页和证据拼贴为主；卡片边框弱化，依靠留白与基线对齐分区。", "减少统一卡片感，保留编辑排版的主次和节奏变化。", "容器映射为无填充 group 或轻底色 shape；图片与文字保持独立对象。", "同页最多 2 种容器尺度；禁止六个完全相同的圆角卡片。"),
        ("4. 容量约束速查表（Capacity Rules）", "capacity-rules", "主图页文字控制在 90–160 字；引语页正文不超过 70 字；图文网格最多 6 图；对比页每侧最多 4 个论点。", "留白是主题结构的一部分，不能用更多文字填满空白。", "超过容量时优先拆成跨页叙事，不缩小正文或压缩行距。", "正文低于 14px、图注低于 11px或栏宽低于 220px时必须拆页。"),
        ("5. SmartArt 组件代码骨架（保留，不可压缩）", "smartart-skeleton", "原子拓扑保留，但节点改造成编号条目、边注、证据图和引语块；连接线克制，优先用对齐和阅读顺序表达关系。", "电子杂志主题把拓扑视为叙事结构，不把所有关系都画成流程箭头。", "节点为 textbox/shape group；关系必要时使用 native connector。", "禁止在同一页同时使用粗箭头、圆角卡和多色节点。"),
        ("7. 企业汇报 Slide Chrome（标题区 / 页脚 / Company Lock / 输出模式）", "company-slide-chrome", "公司 Logo、页脚、页码和保密文本完全跟随 company；主题只影响标题内容层的字体对比、编号和内容区分隔线。", "参考模板的编辑感不能替换企业身份。", "chrome 对象从 company_ir 生成并锁定；主题对象放在 content layer。", "禁止复制参考模板页眉、出版物标志、版权脚注和页码系统。"),
        ("2. 色彩令牌（Color Tokens）", "color-system", "黑墨色承担标题，暖灰承担纸面层，深蓝只用于关键索引与数据强调；成功/风险色仅在业务语义需要时出现。", "颜色角色服务于阅读层级，不做均匀彩虹分配。", "颜色以 theme token 写入 native fill/line/font color。", "主强调色面积不超过 18%；同页高饱和色不超过 2 种。"),
        ("3. 信息架构（Info Architecture）", "information-architecture", "页面按“观点—证据—边注”组织；主图、引语或数字只选一个作为视觉主语，其他组件为其服务。", "明确主语能避免 baseline 式组件平均分配。", "阅读顺序写入对象层级和 tab order；相关对象组成 group。", "禁止同页出现两个同权重主视觉或四个以上独立阅读入口。"),
        ("1. 报表组件设计令牌（Chart Tokens）", "dataviz-tokens", "图表使用墨色主体、单一蓝色强调、暖灰网格和编辑式注释；标题先写洞察，来源与口径放在下方脚注。", "图表应像报道中的证据，而不是独立仪表盘。", "优先 native chart；注释、来源和关键数字使用独立 textbox。", "最多 2 个高亮系列；水平网格线保持浅色虚线。"),
        ("2. 图表类型与 PPTX 映射规则", "dataviz-table-mapping", "柱线图用于趋势/对比，表格用于精确核对，图片与数据并置时只保留一个关键指标；表头使用细线而非重色块。", "让数据承担证据角色，同时保持编辑版面轻量。", "native chart/native table；必要时用 editable shape chart，但必须保留数据标签。", "禁止 3D、渐变、厚重阴影、超过 8 类或 3 个系列。"),
    ],
    "swiss-theme": [
        ("0. 规范文档定位：PPTX-aware UI Design System", "design-positioning", "baseline 提供能力目录，瑞士主题提供严格的网格、对齐、比例和信息压缩语法；每个对象必须能解释其列线和阅读顺序。", "瑞士风格的核心是秩序，不是简单使用 IKB 蓝和直角。", "所有规则落到 native textbox/shape/connector/table/chart 的确定性坐标。", "禁止依赖浏览器自适应、随机居中和视觉近似。"),
        ("1. 标题与文本层级（Typography System — 严格分级）", "title-text-hierarchy", "全无衬线；标题左对齐并落在统一内容轴；编号使用等宽大写；粗体只用于主结论，正文使用常规字重。", "单一字体家族通过尺度、字重和位置建立纪律性层级。", "每个文本角色映射独立 textbox style；编号与标题可拆框对齐。", "标题最多 2 行；禁止居中长标题、装饰性斜体和任意字距。"),
        ("2. 文本框与段落规则（Text Box & Paragraph）", "textbox-paragraph", "文本框使用紧凑内边距、左上对齐和短段落；段落首句直接给结论，列表以网格对齐的短行表达。", "紧凑文本块和稳定左边界保证快速扫描。", "显式设置 textbox margin、paragraph spacing、bullet indent 和 vertical anchor。", "正文块最多 6 行；单条列表不超过 2 行；溢出先删改再拆页。"),
        ("3. 栅格、边距与安全区（Grid / Margin / Safe Area）", "grid-margin-safe-area", "标准页使用 12 或 16 列网格、24px gutter、统一左上内容轴；主区域常用 8:4、9:3、6:6 和 4×3 模块组合。", "固定列线让不同页面共享同一种结构秩序。", "列线转换为确定性 x/w；group 的边界必须落在列线上并避开 company chrome。", "任一对象跨列必须是整数列；安全区外只允许 company chrome。"),
        ("4. PPTX 对象映射（HTML/CSS → PowerPoint Object）", "pptx-object-mapping", "直角块、1px 发丝线、标签、KPI、矩阵和系统连接均使用原生对象；背景装饰保持可删除。", "主题特色必须在 PowerPoint 中继续可编辑和可对齐。", "native textbox/rect/line/connector/table/chart/group；图片使用 picture placeholder + crop。", "禁用 WebGL、滤镜、SVG 文字、不可编辑整页背景和伪装成线条的位图。"),
        ("1. 排版阶层（Typography Scale）", "typography-scale", "使用 12/14/16/20/32/48/72 的受控尺度；KPI 可放大，但说明文字回到 14–16px；同层级保持同字号同基线。", "比例对比制造层级，统一基线维持秩序。", "字号和基线由 role token 映射；数字采用 tabular nums。", "同页字号不超过 6 级；正文不得低于 14px。"),
        ("2. 基础原子组件（Pills / Lists / Metrics）", "atomic-components", "胶囊改为直角标签或上划线眉标；列表用编号和发丝分隔；KPI 使用巨数、短标签和一条基线。", "减少装饰性容器，让信息本身形成几何关系。", "rect/line/textbox group；KPI 数字和单位拆分。", "标签不超过 4 个；KPI 塔不超过 5 层。"),
        ("3. 网格容器（Bento Box Layout）", "grid-containers", "容器使用无圆角矩形、等距网格和非等高 KPI 塔；常见组合为 2 栏、3×2、4×1、6×2 矩阵。", "稳定网格承载复杂信息，局部尺寸差形成主次。", "每个容器为 rect + textbox group，尺寸必须映射到列宽。", "同页容器间距只允许 16/24/32px；禁止阴影和漂浮卡片。"),
        ("4. 容量约束速查表（Capacity Rules）", "capacity-rules", "六格页每格 1 结论 + 2 行解释；KPI 页最多 5 指标；矩阵页最多 12 单元；系统图主节点不超过 7 个。", "容量是网格成立的前提，超载会破坏对齐和扫描。", "超限时按语义分组拆页或切换到表格/附录版式。", "不得靠缩字、压 gutter 或叠放标签解决超载。"),
        ("5. SmartArt 组件代码骨架（保留，不可压缩）", "smartart-skeleton", "保留十种原子拓扑，但统一为直角节点、1px 连接线、单锚点色和网格化标签；文本永远放在原生文本框。", "同一构造语言让流程、矩阵和系统图属于同一家族。", "shape group + native connector；复杂系统图按层级分组。", "禁止圆形节点泛滥、粗箭头、渐变和 SVG 内文字。"),
        ("7. 企业汇报 Slide Chrome（标题区 / 页脚 / Company Lock / 输出模式）", "company-slide-chrome", "企业页眉页脚完全跟随 company；主题只提供内容区列线、标题内容轴和细分隔线，不能覆盖 Logo、页码和保密文本。", "瑞士网格需要服从企业外壳，而不是替换企业外壳。", "chrome 使用锁定 group；内容区从 safe area 起算。", "禁止参考模板 Logo、页脚色块、页码样式和版权声明进入输出。"),
        ("2. 色彩令牌（Color Tokens）", "color-system", "黑白灰承担 80% 以上面积，IKB 蓝作为默认锚点；柠檬黄、绿、橙仅作单页可选主题色且一份 deck 只选一套。", "颜色用于定位和强调，不用于给每个模块分类上色。", "颜色映射到 native fill/line/font color，保持高对比度。", "同页主强调色只允许 1 种；禁止四种高饱和色同时出现。"),
        ("3. 信息架构（Info Architecture）", "information-architecture", "页面按“标题轴—主拓扑—证据栏”组织；阅读顺序优先左到右、上到下，必要时用编号明确跳转。", "稳定路径降低复杂企业信息的认知成本。", "对象层级、group 顺序和 connector 方向与阅读顺序一致。", "禁止蛇形阅读、无编号跳跃和两个同权重视觉中心。"),
        ("1. 报表组件设计令牌（Chart Tokens）", "dataviz-tokens", "图表使用黑灰基线、浅灰虚线网格和一个锚点色；数据标签直接贴近图形，图例能直标则省略。", "减少非数据墨水，突出比较关系和关键值。", "native chart 优先；标签和洞察可用独立 textbox 精确定位。", "最多 8 类、3 系列；网格线固定 1px dashed。"),
        ("2. 图表类型与 PPTX 映射规则", "dataviz-table-mapping", "横向条形用于排名，折线用于趋势，矩阵用于结构，KPI ledger 用于精确值；表格使用无竖线或极少竖线。", "图表类型直接对应信息任务，避免装饰性选择。", "native bar/line/table；复杂矩阵使用 editable shapes + textboxes。", "禁止 3D、渐变、圆角柱、饼图超过 5 片和重色表头。"),
    ],
}


LAYOUT_RECIPES: dict[str, list[tuple[str, str, str, str, str, str, str, str]]] = {
    "editorial-magazine-theme": [
        ("EM01", "INDEX COVER", "编号栏 + 主标题 + 摘要 + 元信息", "编号建立系列感，标题承担观点，摘要只交代阅读入口。", "封面、目录封面、专题开篇", "标题≤18字；摘要≤60字", "标题过长时改用 EM02 章节页", "native textboxes + lines + group"),
        ("EM02", "SECTION OPENER", "大章节号 + 短标题 + 引语/导语", "大编号制造编辑停顿，短导语完成章节转场。", "章节页、叙事转折", "导语≤70字", "信息过多拆为 EM07 关键问题页", "native textboxes + line"),
        ("EM03", "KPI SPREAD", "1 个主巨数 + 2–3 辅 KPI + 解释边注", "主数字给结论，辅指标提供上下文，边注解释口径。", "经营摘要、成果页", "KPI≤4", "指标同权时改用 EM09 对比", "textbox groups + optional native chart"),
        ("EM04", "QUOTE + IMAGE", "引语 + 纪实图片 + 来源/说明", "图片提供情境，引语提供人物观点，来源保证可信度。", "客户声音、管理层观点、案例", "引语≤55字；1 张主图", "无可靠图片时改用 EM08 金句", "picture placeholder + textboxes"),
        ("EM05", "IMAGE GRID", "1 张主图 + 3–5 张证据图 + 短图注", "主图建立场景，证据图补细节，图注控制阅读顺序。", "产品、现场、案例证据", "图片≤6", "图片不足改用 EM10 主图侧文", "picture placeholders + caption textboxes"),
        ("EM06", "EDITORIAL PROCESS", "编号流程 + 里程碑 + 侧栏说明", "流程主线讲顺序，侧栏解释方法或责任，避免箭头占满整页。", "实施路径、方法论", "步骤≤5", "超过 5 步拆双页", "shape/textbox groups + connectors"),
        ("EM07", "KEY QUESTIONS", "主问题 + 3–5 子问题 + 证据脚注", "主问题锁定决策，子问题形成审阅清单，脚注承载依据。", "诊断、风险、决策前提", "子问题≤5", "答案型内容改用 EM09 对比", "textboxes + divider lines"),
        ("EM08", "MANIFESTO QUOTE", "大句 + 小注释 + 页边编号", "用单一强观点形成章节高潮，留白提高记忆度。", "愿景、原则、结论", "主句≤32字", "需要证据时改用 EM03", "native textboxes + line"),
        ("EM09", "DUO COMPARE", "左右对照 + 中央判断 + 结论脚注", "对照区展示差异，中央判断明确取舍，脚注解释口径。", "方案比较、前后对比", "每侧≤4点", "维度超过 4 个改用表格", "textbox/shape groups + native table fallback"),
        ("EM10", "IMAGE HERO + SIDEBAR", "大图 + 窄侧栏 + 1–2 KPI", "主图承担故事，侧栏提供结论和数字，不让文字覆盖图片。", "案例、产品、现场成果", "侧栏≤110字；KPI≤2", "无主图改用 EM03", "picture placeholder + textboxes"),
    ],
    "swiss-theme": [
        ("SW01", "INDEX COVER", "三行索引 + 左编号 + 右标题", "索引先建立章节坐标，标题后给主题，适合系列化封面。", "封面、目录封面", "索引≤3行", "标题过长改用 SW03", "native textboxes + 1px lines"),
        ("SW02", "VERTICAL TIMELINE", "垂直时间线 + 4 KPI", "时间线解释进程，KPI 同步交代每阶段结果，避免过程与结果分离。", "里程碑、项目进展", "节点≤5；KPI≤4", "节点多时改 SW11", "connectors + textbox/shape groups"),
        ("SW03", "SPLIT STATEMENT", "左侧巨字/结论 + 右侧解释", "巨字先形成判断，右栏补证据，适合单一强观点。", "章节结论、核心判断", "左侧≤12字；右侧≤120字", "证据复杂时改 SW21", "native textboxes + divider line"),
        ("SW04", "SIX CELLS", "3×2 六格要素", "等权网格用于完整盘点，不放大任何单项。", "能力地图、要素清单", "固定 6 格；每格≤45字", "少于 4 项改 SW19", "rect/textbox groups"),
        ("SW05", "THREE LAYERS", "三层结构 + 每层解释", "垂直层级表达依赖与支撑关系，阅读方向明确。", "架构分层、战略分解", "层级=3；每层≤3项", "超过 3 层改 SW17", "shape groups + connectors"),
        ("SW06", "KPI TOWER", "不等高 KPI 塔 + 基线", "高度差突出优先级，统一基线保证数值可比。", "经营指标、成果摘要", "KPI≤5", "指标同权改 SW20", "textbox/rect groups"),
        ("SW07", "HORIZONTAL BAR", "横向条形图 + 结论注释", "条形长度支持排名，注释解释最大差异，必须基于真实可比数值。", "排名、预算、差距", "类别≤8", "无真实数值改 SW19", "native bar chart + textbox"),
        ("SW08", "DUO COMPARE", "两列对照 + 可扩展图组", "同一列线下比较两套方案，视觉差异直接对应语义差异。", "方案对比、现状/目标", "每列≤5项", "维度多改 native table", "shape/textbox groups"),
        ("SW09", "DOT MATRIX STATEMENT", "大 statement + 点阵/计数证据", "强观点负责记忆，点阵把数量或覆盖范围转为可视证据。", "规模、覆盖率、宣言", "点阵≤100单元", "无计数依据时去除点阵", "textboxes + repeated shapes"),
        ("SW10", "SPLIT CLOSING", "上下或左右封底分屏", "一侧总结、一侧行动，形成清晰收束。", "封底、下一步", "行动项≤3", "需要路线图改 SW11", "native textboxes + rects"),
        ("SW11", "HORIZONTAL TIMELINE", "横向时间线 + 里程碑说明", "横向轴适合季度/年度推进，节点间距直接表达节奏。", "路线图、计划", "节点≤6", "节点说明过长改 SW02", "native connectors + groups"),
        ("SW12", "MANIFESTO BANNER", "大字宣言 + ink banner", "大句建立组织立场，色带提供唯一视觉锚点。", "愿景、原则、口号", "主句≤26字", "需要论据改 SW03", "textbox + rect"),
        ("SW13", "THREE FORCES", "左主视觉块 + 右侧三卡", "左侧定义核心命题，右侧拆成三股驱动力，主从关系明确。", "驱动力、三项策略", "右卡固定 3 个", "四项以上改 SW04", "rect/textbox groups"),
        ("SW14", "LOOP FORM", "闭环节点 + 反馈路径", "环路表达持续反馈而非一次性流程，方向和回流点必须明确。", "运营闭环、治理循环", "节点 4–6", "线性过程改 sa-process", "native connectors + shape groups"),
        ("SW15", "MATRIX + STAT", "6×2 矩阵 + 巨数", "矩阵提供结构全貌，巨数锁定最重要结论，避免矩阵没有重点。", "能力评估、组合盘点", "矩阵≤12格；巨数=1", "格数多改附录表格", "shape matrix + textboxes"),
        ("SW16", "MULTI-CARD BRIEF", "3×2 微卡/证据卡", "六张小卡支持并列证据，统一模板便于快速扫读。", "事实清单、案例摘要", "卡片≤6；每卡≤55字", "需要主次时改 SW13", "rect/textbox groups"),
        ("SW17", "SYSTEM DIAGRAM", "系统图 + 三列解释", "主图表达关系，三列解释分别回答层级、责任和接口，避免图中塞满文字。", "系统架构、生态关系", "主节点≤7；解释列=3", "节点更多拆为两页", "shape groups + native connectors + textboxes"),
        ("SW18", "WHY NOW", "三列递进 + 底部巨数", "三列建立因果递进，底部巨数把紧迫性量化。", "趋势、时机、必要性", "递进=3；巨数=1", "无数字证据时改 SW13", "textboxes + rects"),
        ("SW19", "FOUR CARDS", "蓝线 + 四列均分", "四项等权时用均分列，顶部蓝线提供统一锚点而不增加卡片重量。", "原则、重点、收益", "固定 4 列", "项目不等权改 SW06", "lines + textbox groups"),
        ("SW20", "KPI LEDGER", "纵向账单式巨数", "账单结构支持精确核对，数字、单位和口径逐行对齐。", "财务、经营指标", "指标≤7", "需要趋势改 native chart", "textboxes + divider lines"),
        ("SW21", "TECH SPEC", "大标题 + 三 KPI + 矩阵", "标题定义技术命题，KPI 给规模，矩阵展开规格，适合高密度技术说明。", "技术方案、产品规格", "KPI≤3；矩阵≤8格", "内容更复杂拆架构页", "textboxes + shape matrix"),
        ("SW22", "IMAGE HERO", "顶部 21:9 主图 + 三 KPI", "宽图先建立场景，KPI 在下方完成量化，不在图片上叠长文。", "产品、现场、案例", "1 张主图；KPI≤3", "无高质量图片改 SW13", "picture placeholder + textbox groups"),
    ],
}


def strip_comments(html: str) -> str:
    html = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    html = re.sub(r"/\*.*?\*/", "", html, flags=re.DOTALL)
    return html


def render_layout_registry(theme: Theme) -> str:
    recipes = LAYOUT_RECIPES[theme.template_id]
    cards = []
    for layout_id, name, mix, why, use_when, capacity, fallback, mapping in recipes:
        cards.append(
            f"""
                <article class="theme-layout-card" data-topology-recipe="{html_lib.escape(layout_id)}"
                    data-component-mix="{html_lib.escape(mix)}"
                    data-composition-rationale="{html_lib.escape(why)}"
                    data-use-when="{html_lib.escape(use_when)}"
                    data-capacity="{html_lib.escape(capacity)}"
                    data-fallback="{html_lib.escape(fallback)}"
                    data-pptx-mapping="{html_lib.escape(mapping)}">
                    <div class="theme-layout-id">{html_lib.escape(layout_id)} · {html_lib.escape(name)}</div>
                    <div class="theme-layout-mix"><b>组合</b><span>{html_lib.escape(mix)}</span></div>
                    <div><b>为什么</b><span>{html_lib.escape(why)}</span></div>
                    <div><b>适用</b><span>{html_lib.escape(use_when)}</span></div>
                    <div><b>容量 / 降级</b><span>{html_lib.escape(capacity)}；{html_lib.escape(fallback)}</span></div>
                    <div><b>PPTX</b><span>{html_lib.escape(mapping)}</span></div>
                </article>
            """
        )
    return f"""
        <div class="theme-layout-registry" data-topology-composition-grammar="{theme.template_id}">
            <div class="theme-registry-head">
                <div class="theme-registry-kicker">Topology Composition Grammar</div>
                <div class="theme-registry-title">版式不是名称清单，而是可选择、可降级、可映射的整页组合配方</div>
                <div class="theme-registry-note">每个配方明确组件组合、组合原因、适用场景、容量与 PPTX 对象映射。</div>
            </div>
            <div class="theme-layout-grid">{''.join(cards)}</div>
        </div>
    """


def render_dimension_registry(theme: Theme) -> str:
    cards = []
    for _, dimension, decision, rationale, mapping, constraint in SECTION_RULES[theme.template_id]:
        cards.append(render_section_rule(dimension, decision, rationale, mapping, constraint))
    return f"""
        <div class="theme-dimension-registry" data-theme-signature-manifest="{theme.template_id}">
            <div class="theme-registry-head">
                <div class="theme-registry-kicker">Theme Signature Manifest</div>
                <div class="theme-registry-title">主题规则独立于 16:9 示例画布，避免规范说明挤占生产版式容量</div>
                <div class="theme-registry-note">以下规则由模板分析器、版式选择器和 PPTX 编译器消费；示例 slide 只展示组件本身。</div>
            </div>
            <div class="theme-dimension-grid">{''.join(cards)}</div>
        </div>
    """


def render_section_rule(
    dimension: str,
    decision: str,
    rationale: str,
    mapping: str,
    constraint: str,
) -> str:
    return f"""
        <div class="theme-section-rule" data-distilled-dimension="{html_lib.escape(dimension)}">
            <div><b>主题决策</b><span>{html_lib.escape(decision)}</span></div>
            <div><b>为什么</b><span>{html_lib.escape(rationale)}</span></div>
            <div><b>PPTX 落地</b><span>{html_lib.escape(mapping)}</span></div>
            <div><b>容量 / 禁用</b><span>{html_lib.escape(constraint)}</span></div>
        </div>
    """


def inject_section_rules(html: str, theme: Theme) -> str:
    for heading, dimension, decision, rationale, mapping, constraint in SECTION_RULES[theme.template_id]:
        pattern = rf"(<h2\b[^>]*>{re.escape(heading)}</h2>)"
        html, count = re.subn(
            pattern,
            lambda match: match.group(1) + render_section_rule(dimension, decision, rationale, mapping, constraint),
            html,
            count=1,
        )
        if count != 1:
            raise ValueError(f"Could not inject theme rule for heading: {heading}")
    return html


def theme_profile(theme: Theme) -> str:
    swatches = "".join(
        f'<span class="theme-swatch theme-swatch-{index}" aria-label="palette-{index}"></span>'
        for index in range(1, 6)
    )
    return f"""
        <div class="theme-profile" data-template-id="{theme.template_id}" data-layout-family="{theme.layout_family}">
            <div class="theme-profile-row">
                <div><span class="theme-profile-label">Template</span><strong>{theme.template_name}</strong></div>
                <div><span class="theme-profile-label">Layout family</span><strong>{theme.layout_family}</strong></div>
                <div class="theme-palette" aria-label="{theme.template_name} palette">{swatches}</div>
            </div>
            <div class="theme-profile-grid">
                <div><b>Typography</b><span>{theme.typography_summary}</span></div>
                <div><b>Layout registry</b><span>{theme.layout_summary}</span></div>
                <div><b>Image system</b><span>{theme.image_summary}</span></div>
                <div><b>Quality gate</b><span>P0 企业外壳；P1 baseline 结构；P2 视觉参数；P3 资产与交付。</span></div>
            </div>
        </div>
        {render_layout_registry(theme)}
        {render_dimension_registry(theme)}
"""


COMMON_PROFILE_CSS = r"""
        .theme-profile {
            margin-top: 24px;
            border: 1px solid var(--color-border);
            background: #fff;
            padding: 18px;
        }
        .theme-profile-row {
            display: grid;
            grid-template-columns: 1fr 1fr 1.5fr;
            gap: 20px;
            align-items: center;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--color-border-light);
        }
        .theme-profile-row > div { display: flex; flex-direction: column; gap: 4px; }
        .theme-profile-label {
            font-family: var(--font-num);
            color: var(--text-muted);
            font-size: 10px;
            font-weight: 700;
            letter-spacing: .08em;
            text-transform: uppercase;
        }
        .theme-palette { display: grid !important; grid-template-columns: repeat(5, 1fr); gap: 6px !important; }
        .theme-swatch { display: block; height: 24px; border: 1px solid rgba(15,23,42,.12); }
        .theme-profile-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px 24px;
            padding-top: 16px;
        }
        .theme-profile-grid > div { display: grid; grid-template-columns: 112px 1fr; gap: 12px; font-size: 12px; line-height: 1.55; }
        .theme-profile-grid b { color: var(--text-title); }
        .theme-profile-grid span { color: var(--text-body); }
        .theme-layout-registry {
            margin-top: 24px;
            border-top: 1px solid var(--color-border);
            padding-top: 22px;
        }
        .theme-dimension-registry {
            margin-top: 24px;
            border-top: 1px solid var(--color-border);
            padding-top: 22px;
        }
        .theme-registry-head { max-width: 900px; margin-bottom: 18px; }
        .theme-registry-kicker, .theme-layout-id {
            font-family: var(--font-num);
            font-size: 11px;
            font-weight: 800;
            letter-spacing: .08em;
            text-transform: uppercase;
            color: var(--color-primary);
        }
        .theme-registry-title {
            margin-top: 6px;
            font-size: 18px;
            line-height: 1.35;
            font-weight: 800;
            color: var(--text-title);
        }
        .theme-registry-note { margin-top: 6px; font-size: 12px; line-height: 1.55; color: var(--text-muted); }
        .theme-layout-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 14px;
        }
        .theme-layout-card {
            min-width: 0;
            border: 1px solid var(--color-border-light);
            background: var(--bg-soft, #fff);
            padding: 15px;
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        .theme-layout-card > div:not(.theme-layout-id) {
            display: grid;
            grid-template-columns: 58px minmax(0, 1fr);
            gap: 8px;
            font-size: 11px;
            line-height: 1.5;
        }
        .theme-layout-card b { color: var(--text-title); }
        .theme-layout-card span { color: var(--text-body); }
        .theme-layout-mix {
            padding-top: 8px;
            border-top: 1px solid var(--color-border-light);
        }
        .theme-section-rule {
            margin: 0;
            padding: 14px 16px;
            border-left: 3px solid var(--color-primary);
            background: var(--bg-muted);
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px 18px;
        }
        .theme-section-rule > div {
            display: grid;
            grid-template-columns: 82px minmax(0, 1fr);
            gap: 8px;
            font-size: 12px;
            line-height: 1.55;
        }
        .theme-section-rule b { color: var(--text-title); }
        .theme-section-rule span { color: var(--text-body); }
        .theme-dimension-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px;
        }
        @media (max-width: 1344px) {
            .slide, .slide-canvas {
                width: calc(100% - 32px);
                height: auto;
                aspect-ratio: 16 / 9;
                padding: clamp(24px, 4vw, 56px);
            }
            .enterprise-slide.preview-responsive .enterprise-title {
                width: calc(100% - 112px);
                max-width: none;
            }
        }
        @media (max-width: 900px) {
            .theme-profile-row, .theme-profile-grid, .theme-layout-grid,
            .theme-dimension-grid, .theme-section-rule { grid-template-columns: 1fr; }
        }
"""


def build_document(baseline: str, theme: Theme) -> str:
    html = baseline
    html = html.replace(
        '<html lang="zh-CN">',
        f'<html lang="zh-CN" data-template-id="{theme.template_id}" data-template-name="{theme.template_name}">',
        1,
    )
    html = re.sub(
        r"<title>.*?</title>",
        f"<title>{theme.template_name} — Enterprise Presentation UI Design System</title>",
        html,
        count=1,
        flags=re.DOTALL,
    )
    html = html.replace(
        "<body>",
        f'<body data-template-id="{theme.template_id}" data-template-name="{theme.template_name}" data-layout-family="{theme.layout_family}">',
        1,
    )

    html = html.replace("#2563eb", theme.primary)
    html = html.replace("#1e3a8a", theme.primary_dark)
    html = html.replace("#dbeafe", theme.primary_light)
    html = html.replace("#059669", theme.success)
    html = html.replace("#f5a623", theme.warning)
    html = html.replace("37,99,235", theme.primary_rgb)

    html = html.replace(
        "</style>",
        f"\n{COMMON_PROFILE_CSS}\n{theme.css}\n    </style>",
        1,
    )
    html = html.replace(
        '<h1 class="t-h1">SmartArt + DataViz 原子组件字典</h1>',
        f'<h1 class="t-h1">{theme.display_name}</h1>',
        1,
    )
    html = html.replace(
        "汇报材料制作基座 · UI Design System · SmartArt 拓扑样例 · PPTX-aware 编译规范",
        theme.subtitle,
        1,
    )
    html = html.replace('<div class="spec-kicker">v2.3 Correction</div>', f'<div class="spec-kicker">{theme.template_name}</div>', 1)

    spec_lead = (
        '<p class="spec-lead">'
        f'本设计系统是 <strong>{theme.template_name}</strong> 的企业汇报视觉契约、组件契约与 PPTX 编译契约。'
        '标题层级、文本框、间距、颜色、SmartArt 拓扑、图表与表格规则由同一组设计令牌约束，'
        '并由 AI 提示词、HTML 预览渲染器和原生 PPTX 编译器共同消费。'
        "</p>"
    )
    html = re.sub(r'<p class="spec-lead">.*?</p>', spec_lead, html, count=1, flags=re.DOTALL)
    html = html.replace(
        '<div class="spec-grid-4" style="margin-top:24px;">',
        theme_profile(theme) + '\n        <div class="spec-grid-4" style="margin-top:24px;">',
        1,
    )

    html = html.replace("Design System Spec", f"{theme.template_name} / Design System")
    html = html.replace("Data Visualization Spec", f"{theme.template_name} / Data Visualization")
    html = html.replace("前端设计规范：视觉底座与组件字典", f"{theme.display_name}：视觉底座与组件字典")
    html = html.replace("前端设计规范：数据可视化与表格", f"{theme.display_name}：数据可视化与表格")

    codex_note = (
        f'安装在 Codex 上且 imagegen 可用时，按本主题的图片规则生成内容区配图。'
        f'推荐提示词：{theme.image_prompt} 生成资产必须绑定 image slot，并登记为内部中间产物。'
    )
    html = re.sub(
        r"安装在 Codex 上时，可由 Codex 生成内容区配图。生成图不得包含 PPT 页眉、页脚、页码、Logo、保密级别或标题框。",
        codex_note,
        html,
        count=1,
    )

    replacements = {
        "风格蒸馏只能生成内容区风格 delta": "主题配置只能作用于内容区",
        "风格蒸馏来源只影响内容区，不影响企业外壳。": "内容主题只影响内容区，不影响企业外壳。",
        "style_source": "theme_source",
        "style_sources_may_influence": "theme_may_influence",
        "style_sources_must_not_influence": "theme_must_not_influence",
        "VLM 风格蒸馏时识别拓扑": "模板分析器识别拓扑",
    }
    for old, new in replacements.items():
        html = html.replace(old, new)

    html = strip_comments(html)
    html = re.sub(r"\n{3,}", "\n\n", html)
    return html.strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build clean theme design-system HTML files from the baseline.")
    parser.add_argument("baseline_html", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()

    baseline = args.baseline_html.read_text(encoding="utf-8-sig")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        output_path = args.output_dir / theme.filename
        output_path.write_text(build_document(baseline, theme), encoding="utf-8", newline="\n")
        print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
