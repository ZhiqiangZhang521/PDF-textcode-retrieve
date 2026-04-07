"""
精准MATLAB代码提取脚本 v2
数字图像处理及MATLAB实现（第4版）

策略：通过 Courier New 字体识别代码行（不依赖触发词）
用法:
  python extract_chapter.py --chapter 2 --step index
  python extract_chapter.py --chapter 2 --step export
"""

import fitz
import re
import os
import json
import argparse
from dataclasses import dataclass, field, asdict
from typing import List

PDF_PATH = r"d:\大二下学期\Computer_version\174.数字图像处理及MATLAB实现 第4版.pdf"
BASE_DIR = r"d:\大二下学期\Computer_version"

# 代码字体关键词（不区分大小写）
CODE_FONTS = ['courier', 'mono', 'consolas', 'lucida console', 'typewriter']

def is_code_font(font_name: str) -> bool:
    fl = font_name.lower()
    return any(s in fl for s in CODE_FONTS)

# =============================================================
# 数据结构
# =============================================================
@dataclass
class CodeBlock:
    index: int
    chapter: int
    section: str
    section_title: str
    page_start: int
    page_end: int
    function_summary: str
    suggested_filename: str
    completeness: str        # complete / incomplete / suspicious
    raw_code: str
    fixme_lines: List[int] = field(default_factory=list)
    incomplete: bool = False

# =============================================================
# 全角 -> 半角
# =============================================================
_FW = [
    ('\uff0c', ','), ('\uff1b', ';'), ('\uff08', '('), ('\uff09', ')'),
    ('\uff1a', ':'), ('\u3002', '.'), ('\u300c', '['), ('\u300d', ']'),
    ('\u2018', "'"), ('\u2019', "'"), ('\u201c', '"'), ('\u201d', '"'),
]

def to_halfwidth(s: str) -> str:
    for full, half in _FW:
        s = s.replace(full, half)
    return s

# =============================================================
# 噪音行过滤（代码字体里出现的非代码内容）
# =============================================================
# 页码行（纯数字组成）
_PAGE_NUM = re.compile(r'^\s*\d{1,4}\s*$')
# 数据矩阵行（全是数字和空格，无字母操作符）- 保留，可能是MATLAB输出
# 但如果是书中插图数据（很多列数字）可以标记为suspicious

def is_output_result(text: str) -> bool:
    """
    判断是否为书中程序运行结果（不可执行），丢弃规则：
    - 全是纯数字行（矩阵输出）
    - 或形如 "VAR =\n  num  num ..." 的变量赋值输出
    - 包含注释 '程序运行结果' 且无任何函数调用
    """
    stripped = text.strip()
    lines = [l.strip() for l in stripped.split('\n') if l.strip()]
    if not lines:
        return False

    # 规则1: 全是纯数字行（多行）
    if len(lines) >= 2 and all(re.match(r'^[\d\s\.\-]+$', l) for l in lines):
        return True

    # 规则2: 形如 "VAR =\n  数字行..." 的输出格式
    # 例如: "x=\n0 0 1..." 或 "W =\n3.18 ..."
    if re.match(r'^\w+\s*=$', lines[0]) and len(lines) >= 2:
        data_lines = lines[1:]
        if all(re.match(r'^[\d\s\.\-]+$', l) for l in data_lines):
            return True

    # 规则3: 多变量输出块，如 "R=\n... G=\n... B=\n..."
    # 以单个字母或短变量名=开头的行，后跟数字行
    var_eq_pattern = re.compile(r'^[A-Za-z]\w{0,5}\s*=$')
    if any(var_eq_pattern.match(l) for l in lines):
        non_var_lines = [l for l in lines if not var_eq_pattern.match(l)]
        if non_var_lines and all(re.match(r'^[\d\s\.\-]+$', l) for l in non_var_lines):
            return True

    return False

# =============================================================
# OCR 问题检测
# =============================================================
_OCR = re.compile(
    r'[^\x00-\x7F]{3,}[=;()\[\]]'    # 多非ASCII后跟操作符
    r'|\bI\s*=\s*l\b'                 # I=l 混淆
)

def has_ocr_issue(line: str) -> bool:
    s = line.strip()
    if not s or s.startswith('%'):
        return False
    return bool(_OCR.search(s))

# =============================================================
# 摘要 & 文件名
# =============================================================
_NAME_MAP = [
    (r'马赫带',                'mach_band_effect'),
    (r'直方图均[衡化]',        'histogram_equalization'),
    (r'对比度[增强拉伸]',      'contrast_stretch'),
    (r'灰度变换',              'gray_transform'),
    (r'[Ll]og变换|对数变换',   'log_transform'),
    (r'幂律|[Gg]amma|伽马',    'gamma_correction'),
    (r'中值滤波',              'median_filter'),
    (r'均值滤波',              'mean_filter'),
    (r'高斯滤波',              'gaussian_filter'),
    (r'锐化|拉普拉斯',         'laplacian_sharpen'),
    (r'[Ss]obel',              'sobel_edge'),
    (r'[Cc]anny',              'canny_edge'),
    (r'傅里叶|[Ff][Ff][Tt]2?', 'fourier_transform'),
    (r'imread|imshow',         'image_read_display'),
    (r'彩色.*增强|真彩色',     'color_enhancement'),
    (r'采样|量化',             'sampling_quantization'),
    (r'噪声',                  'noise_processing'),
    (r'分割',                  'image_segmentation'),
    (r'膨胀|腐蚀|形态',        'morphology_op'),
    (r'水印',                  'watermark'),
    (r'DCT|压缩',              'dct_compression'),
    (r'神经网络|BP',           'neural_network'),
    (r'模板匹配',              'template_match'),
    (r'图像[读取入]+',         'image_read_display'),
    (r'like?ness|similar',     'image_similarity'),
]

def make_filename(summary: str, section: str, idx: int) -> str:
    for pat, name in _NAME_MAP:
        if re.search(pat, summary, re.IGNORECASE):
            return name
    sec = re.sub(r'[^\d]', '_', section).strip('_')
    return f"ch{sec}_code{idx:02d}" if sec else f"code_{idx:02d}"

def dedupe_name(name: str, used: set) -> str:
    if name not in used:
        used.add(name)
        return name
    i = 2
    while f"{name}_v{i}" in used:
        i += 1
    r = f"{name}_v{i}"
    used.add(r)
    return r

def infer_summary(code: str, ctx: str = "") -> str:
    if ctx:
        t = re.sub(r'[的其]?主?要?MATLAB[程序代码]*[如下是为：:]*$', '', ctx).strip()
        t = re.sub(r'[程序代码如下：:]+$', '', t).strip()
        if 4 < len(t) < 60 and not t.endswith(('章', '节', '：', ':')):
            return t
    for line in code.split('\n'):
        s = line.strip()
        if s.startswith('%') and len(s) > 3:
            cleaned = s[1:].strip()
            # 过滤只有"第X块"这类的注释
            if not re.match(r'^第[一二三四五六七八九十\d]+块$', cleaned):
                return cleaned[:50]
    return "MATLAB程序"

# =============================================================
# 章节边界 & 小节检测
# =============================================================
_CH_HDR = re.compile(r'^第\s*(\d+)\s*章', re.MULTILINE)
_SEC_HDR = re.compile(r'^(\d+\.\d+(?:\.\d+)?)\s+(\S.{1,30})', re.MULTILINE)

def find_chapter_bounds(doc, ch: int):
    """
    找章节起止页（0-indexed）。
    - 跳过前11页（目录/前言）
    - 要求章标题出现在页面前300字符内（排除目录中的章节引用）
    - 检测到章标题的页视为该章起始页
    """
    start = end = None
    TOC_SKIP = 11  # 目录/前言页数
    for i in range(TOC_SKIP, doc.page_count):
        text = doc.load_page(i).get_text("text")
        # 只看页面前300字，避免被页中引用的章节标题干扰
        head = text[:300]
        for m in _CH_HDR.finditer(head):
            n = int(m.group(1))
            if n == ch and start is None:
                start = i
                break
            elif n == ch + 1 and start is not None:
                end = i
                break
        if end is not None:
            break
    if start is None:
        raise ValueError(f"找不到第{ch}章（跳过了前{TOC_SKIP}页）")
    return start, (end if end is not None else doc.page_count)

# =============================================================
# 主提取：基于字体的代码行收集
# =============================================================
# 两行代码间最大垂直间距（pt），超过则视为不同代码块
MAX_GAP = 20.0

def extract_blocks(doc, chapter: int) -> List[CodeBlock]:
    pg0, pg1 = find_chapter_bounds(doc, chapter)
    print(f"  第{chapter}章: PDF页 {pg0+1} ~ {pg1}")

    # —— Pass 1: 收集所有 Courier New 行，带坐标和页码 ——
    # 同时收集正文文本上下文（用于推断摘要）
    CodeLine = dict  # {y0, y1, text, page, x0}

    raw_code_lines = []   # list of {page, y0, y1, x0, text}
    page_context = {}     # page -> list of {y0, text, is_code}

    # 小节状态
    cur_section = str(chapter)
    cur_title = f"第{chapter}章"
    # 记录每行的小节（按页）
    line_sections = []   # parallel to raw_code_lines

    for p in range(pg0, pg1):
        page = doc.load_page(p)
        pn = p + 1  # 1-based

        d = page.get_text("dict")
        ctx_lines = []  # 本页所有行 {y0, text, is_code}

        for blk in d["blocks"]:
            if blk.get("type") != 0:
                continue
            for line in blk["lines"]:
                y0 = line["bbox"][1]
                y1 = line["bbox"][3]
                x0 = line["bbox"][0]
                # 拼接行文本，检查字体
                line_text = ""
                line_fonts = set()
                for span in line["spans"]:
                    line_text += span["text"]
                    line_fonts.add(span["font"])

                line_text_stripped = line_text.strip()
                if not line_text_stripped:
                    continue

                code = any(is_code_font(f) for f in line_fonts)
                ctx_lines.append({"y0": y0, "text": line_text_stripped, "is_code": code})

                if code:
                    raw_code_lines.append({
                        "page": pn,
                        "y0": y0,
                        "y1": y1,
                        "x0": x0,
                        "text": line_text_stripped,
                    })
                    line_sections.append((cur_section, cur_title))

        # 更新小节（从正文行检测）
        full_page_text = page.get_text("text")
        for m in _SEC_HDR.finditer(full_page_text):
            sec = m.group(1)
            if sec.startswith(str(chapter) + '.'):
                cur_section = sec
                cur_title = m.group(2).strip()

        page_context[pn] = sorted(ctx_lines, key=lambda x: x["y0"])

    print(f"  共收集到 {len(raw_code_lines)} 行 Courier New 文本")

    if not raw_code_lines:
        print("  警告：未找到任何代码字体行！")
        return []

    # —— Pass 2: 将连续代码行分组为代码块 ——
    # 同一页内 y 间距 < MAX_GAP 归为同一块；跨页自动断开
    groups = []   # list of (code_lines, sections)
    current_group = [raw_code_lines[0]]
    current_sections = [line_sections[0]]

    for i in range(1, len(raw_code_lines)):
        prev = raw_code_lines[i - 1]
        curr = raw_code_lines[i]
        gap = curr["y0"] - prev["y1"]
        same_page = curr["page"] == prev["page"]

        if same_page and gap < MAX_GAP:
            current_group.append(curr)
            current_sections.append(line_sections[i])
        else:
            if current_group:
                groups.append((current_group[:], current_sections[:]))
            current_group = [curr]
            current_sections = [line_sections[i]]

    if current_group:
        groups.append((current_group, current_sections))

    print(f"  分组后原始代码块数: {len(groups)}")

    # —— Pass 2.5: 自动合并跨页截断的相邻块 ——
    # 规则: 若块A的代码不完整（括号/end不配对），且块B紧跟其后（页码相差<=1），
    #       则将A+B合并为一个块。
    def is_incomplete_code(text: str) -> bool:
        """快速检测代码是否明显被截断"""
        if abs(text.count('(') - text.count(')')) > 1:
            return True
        if abs(text.count('[') - text.count(']')) > 1:
            return True
        need = len(re.findall(r'\b(for|if|while|switch|function)\b', text))
        have = len(re.findall(r'\bend\b', text))
        if need > 0 and have < need:
            return True
        # 末尾是逗号或运算符，说明语句未结束
        last = text.rstrip().splitlines()[-1].rstrip() if text.strip() else ''
        if last.endswith(',') or last.endswith('...'):
            return True
        return False

    merged_groups = []
    skip_next = False
    for gi in range(len(groups)):
        if skip_next:
            skip_next = False
            continue
        grp, secs = groups[gi]
        raw_text = '\n'.join(cl["text"] for cl in grp)
        # 检查是否截断且下一块存在
        if gi + 1 < len(groups) and is_incomplete_code(raw_text):
            next_grp, next_secs = groups[gi + 1]
            # 页码相差 <= 2 才合并（防止误合并跨章内容）
            page_gap = next_grp[0]["page"] - grp[-1]["page"]
            if page_gap <= 2:
                merged_groups.append((grp + next_grp, secs + next_secs))
                skip_next = True
                print(f"  [跨页合并] p.{grp[0]['page']} + p.{next_grp[0]['page']}")
                continue
        merged_groups.append((grp, secs))

    print(f"  合并后代码块数: {len(merged_groups)}")

    # —— Pass 3: 为每组构建 CodeBlock，丢弃输出结果块 ——
    blocks: List[CodeBlock] = []
    used_names: set = set()
    from collections import Counter

    for idx, (grp, secs) in enumerate(merged_groups):
        sec_counter = Counter(secs)
        best_sec, best_title = sec_counter.most_common(1)[0][0]

        page_start = grp[0]["page"]
        page_end = grp[-1]["page"]

        raw = '\n'.join(cl["text"] for cl in grp)

        # 丢弃程序运行结果（纯数字矩阵输出）
        if is_output_result(raw):
            print(f"  [丢弃输出结果] p.{page_start} | {repr(raw[:60])}")
            continue

        # 半角转换
        code = to_halfwidth(raw)

        # OCR 标注
        fixme = []
        out_lines = []
        for li, line in enumerate(code.split('\n')):
            if has_ocr_issue(line):
                out_lines.append('%% FIXME: possible OCR error')
                fixme.append(li)
            out_lines.append(line)
        code = '\n'.join(out_lines)

        # 完整性检测（合并后再检测）
        inc = False
        if abs(code.count('(') - code.count(')')) > 2:
            inc = True
        if abs(code.count('[') - code.count(']')) > 2:
            inc = True
        need = len(re.findall(r'\b(for|if|while|switch|function)\b', code))
        have = len(re.findall(r'\bend\b', code))
        if need > 0 and have < need:
            inc = True

        # 上下文摘要
        ctx_hint = ""
        pg_ctx = page_context.get(page_start, [])
        code_y0 = grp[0]["y0"]
        before_lines = [c["text"] for c in pg_ctx if not c["is_code"] and c["y0"] < code_y0]
        if before_lines:
            ctx_hint = before_lines[-1]

        status = "incomplete" if inc else ("suspicious" if fixme else "complete")
        summary = infer_summary(code, ctx_hint)
        fname = dedupe_name(make_filename(summary, best_sec, idx + 1), used_names)

        blocks.append(CodeBlock(
            index=len(blocks) + 1,
            chapter=chapter,
            section=best_sec,
            section_title=best_title,
            page_start=page_start,
            page_end=page_end,
            function_summary=summary,
            suggested_filename=fname + ".m",
            completeness=status,
            raw_code=code,
            fixme_lines=fixme,
            incomplete=inc,
        ))

    return blocks

# =============================================================
# code_index.md
# =============================================================
def write_index(blocks: List[CodeBlock], chapter: int, out_dir: str):
    rows = [
        "| # | 小节 | 小节标题 | 页码 | 功能摘要 | 建议文件名 | 状态 |",
        "|---|------|----------|------|----------|------------|------|",
    ]
    for b in blocks:
        pr = f"p.{b.page_start}" if b.page_start == b.page_end else f"p.{b.page_start}-{b.page_end}"
        rows.append(
            f"| {b.index} | {b.section} | {b.section_title} | {pr} "
            f"| {b.function_summary} | `{b.suggested_filename}` | {b.completeness} |"
        )

    previews = []
    for b in blocks:
        previews += [
            f"### [{b.index}] `{b.suggested_filename}`",
            f"- **小节**: {b.section} {b.section_title}",
            f"- **页码**: p.{b.page_start}-{b.page_end}",
            f"- **功能**: {b.function_summary}",
            f"- **状态**: {b.completeness}",
            "",
            "```matlab",
            b.raw_code,
            "```",
            "",
        ]

    md = "\n".join([
        f"# 第{chapter}章 MATLAB代码清单",
        "",
        "> 来源：数字图像处理及MATLAB实现（第4版）",
        "> 状态说明：complete | incomplete | suspicious",
        "",
        "---",
        "",
        *rows,
        "",
        "---",
        "",
        "## 代码预览",
        "",
        *previews,
    ])

    path = os.path.join(out_dir, "code_index.md")
    with open(path, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"  -> {path}")

# =============================================================
# .m 文件导出
# =============================================================
_HDR = """\
% Source: 数字图像处理及MATLAB实现（第4版）
% Chapter: 第{chapter}章
% Section: {section}
% Pages: {ps}-{pe}
% Function: {summary}

"""

def export_m(blocks: List[CodeBlock], out_dir: str):
    saved = 0
    for b in blocks:
        hdr = _HDR.format(
            chapter=b.chapter, section=b.section,
            ps=b.page_start, pe=b.page_end, summary=b.function_summary,
        )
        content = ("%% INCOMPLETE BLOCK\n" if b.incomplete else "") + hdr + b.raw_code
        path = os.path.join(out_dir, b.suggested_filename)
        if os.path.exists(path):
            base, ext = os.path.splitext(path)
            path = base + "_dup" + ext
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  {b.suggested_filename}")
        saved += 1
    print(f"  -> {saved} .m files exported")

# =============================================================
# review_report.md
# =============================================================
def write_review(blocks: List[CodeBlock], out_dir: str):
    issues = [b for b in blocks if b.completeness != 'complete']
    total = len(blocks)
    n_ok = sum(1 for b in blocks if b.completeness == 'complete')
    n_inc = sum(1 for b in blocks if b.completeness == 'incomplete')
    n_sus = sum(1 for b in blocks if b.completeness == 'suspicious')

    lines = [
        "# Review Report",
        "",
        f"总块数: {total}  |  complete: {n_ok}  |  incomplete: {n_inc}  |  suspicious: {n_sus}",
        "",
        "---",
        "",
        "## 问题清单",
        "",
    ]
    if not issues:
        lines.append("_无问题，所有代码块状态为 complete_")
    for b in issues:
        lines += [
            f"### [{b.index}] `{b.suggested_filename}` [{b.completeness}]",
            f"- 小节: {b.section} {b.section_title}  |  页码: p.{b.page_start}-{b.page_end}",
        ]
        if b.incomplete:
            lines.append("- 原因: 括号或 end 不配对，代码块可能被截断")
        if b.fixme_lines:
            lines.append(f"- 原因: 含 {len(b.fixme_lines)} 处疑似OCR错误（已标注 FIXME）")
        if b.completeness == "suspicious":
            lines.append("- 原因: 无法确认是否为有效 MATLAB 代码")
        lines.append("")

    path = os.path.join(out_dir, "review_report.md")
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f"  -> {path}")

# =============================================================
# 入口
# =============================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', type=int, required=True, help='章节号')
    ap.add_argument('--step', choices=['index', 'export', 'both'], default='index')
    args = ap.parse_args()

    ch = args.chapter
    out = os.path.join(BASE_DIR, f"第{ch}章")
    os.makedirs(out, exist_ok=True)

    print(f"\n=== 第{ch}章 | step={args.step} ===")
    doc = fitz.open(PDF_PATH)

    print("提取代码块...")
    blocks = extract_blocks(doc, ch)
    print(f"有效代码块: {len(blocks)} 个\n")

    # 缓存
    cache = os.path.join(out, "_cache.json")
    with open(cache, 'w', encoding='utf-8') as f:
        json.dump([asdict(b) for b in blocks], f, ensure_ascii=False, indent=2)

    if args.step in ('index', 'both'):
        print("生成 code_index.md ...")
        write_index(blocks, ch, out)

    if args.step in ('export', 'both'):
        print("导出 .m 文件 ...")
        export_m(blocks, out)
        print("生成 review_report.md ...")
        write_review(blocks, out)

    doc.close()
    print("\n完成!")

if __name__ == '__main__':
    main()
