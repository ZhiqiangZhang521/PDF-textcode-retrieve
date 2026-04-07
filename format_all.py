"""
全书 .m 文件格式化脚本
修复：
1. 将孤立注释行合并到上一行代码末尾（行内注释）
2. 为 for/if/while/switch/function/else/elseif/end 添加标准缩进
3. 统一行尾：去掉多余空格，确保语句有分号或逗号
4. 删除 _dup 文件（重复文件，保留正本）
5. 规范化 Function 注释头（去掉残留中文碎片）
"""

import os
import re

BASE = r"d:\大二下学期\Computer_version"
CHAPTERS = [f"第{i}章" for i in range(2, 13)]

# ──────────────────────────────────────────────────────────────
# 1. 将孤立注释合并到上一行
# ──────────────────────────────────────────────────────────────
def merge_trailing_comments(lines):
    """
    如果第 i 行是纯注释（以 % 开头），且第 i-1 行是代码行（非注释、非空、非控制语句），
    则把注释合并到第 i-1 行末尾。
    """
    # 不合并注释的行类型（控制流，合并会破坏缩进）
    NO_MERGE = re.compile(
        r'^\s*(for|if|while|else|elseif|end|switch|case|otherwise|'
        r'function|try|catch|return|break|continue)\b'
    )

    result = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 当前行是纯注释（%开头）
        if stripped.startswith('%') and not stripped.startswith('%%'):
            if result:
                prev = result[-1]
                prev_stripped = prev.rstrip()
                # 前一行是代码行（非空、非注释、非控制语句）
                if (prev_stripped
                        and not prev_stripped.lstrip().startswith('%')
                        and not NO_MERGE.match(prev_stripped)
                        and len(prev_stripped) + len(stripped) < 100):  # 不超过100字符
                    # 合并：在前一行末尾加两空格然后注释
                    result[-1] = prev_stripped + '  ' + stripped + '\n'
                    i += 1
                    continue
        result.append(line)
        i += 1
    return result

# ──────────────────────────────────────────────────────────────
# 2. 为代码块添加缩进
# ──────────────────────────────────────────────────────────────
INDENT = '    '  # 4空格

# 增加缩进的关键字
INDENT_INC = re.compile(
    r'^\s*(for|if|while|switch|function|try|parfor)\b.*(?<!end)$'
)
# 减少缩进的关键字（在该行之前先减）
INDENT_DEC_PRE = re.compile(
    r'^\s*(end|else|elseif|catch|case|otherwise)\b'
)
# 不缩进的关键字（函数头部的 end 只减不增）
INDENT_DEC_POST = re.compile(
    r'^\s*(end)\b'
)

def add_indentation(lines):
    """基于控制流关键字重建缩进"""
    result = []
    depth = 0

    for line in lines:
        stripped = line.strip()

        # 空行或注释头，保持原样
        if not stripped or stripped.startswith('%'):
            result.append(line)
            continue

        # 先判断是否需要减少缩进（else/end/catch等）
        if INDENT_DEC_PRE.match(stripped):
            depth = max(0, depth - 1)

        # 输出当前行（带新缩进）
        new_line = INDENT * depth + stripped + '\n'
        result.append(new_line)

        # 判断是否需要增加缩进（for/if/while等）
        # 注意：单行 if cond, stmt, end 不增加
        single_line = re.match(
            r'^\s*(for|if|while)\b.*,\s*.+,\s*end\s*$', stripped, re.IGNORECASE
        )
        if INDENT_INC.match(stripped) and not single_line:
            # 行末是否已有 end（防止单行 if）
            if not re.search(r'\bend\s*$', stripped):
                depth += 1

    return result

# ──────────────────────────────────────────────────────────────
# 3. 修正 Function 行碎片
# ──────────────────────────────────────────────────────────────
FUNC_GARBAGE = re.compile(
    r'(的|，其|，MATLAB$|其MATLAB$|程序如下|代码如下|，其主要|第\d+\s*章\s+.{0,30}$)'
)

def clean_function_line(line):
    """清理 % Function: 行里的中文残留碎片"""
    if not line.startswith('% Function:'):
        return line
    func = line[len('% Function:'):].strip()
    # 如果摘要是纯垃圾（以MATLAB/章节/碎片词结尾）
    func = re.sub(r'，?其?主?要?MATLAB[程序代码]*[如下是为：:]*$', '', func).strip()
    func = re.sub(r'，?[程序代码如下：:]+$', '', func).strip()
    func = re.sub(r'第\d+\s*章\s+.{0,40}$', '', func).strip()
    func = re.sub(r'数字图像处理及MATLAB\s*实现.*$', '', func).strip()
    if not func or len(func) < 3:
        func = 'MATLAB程序'
    return f'% Function: {func}\n'

# ──────────────────────────────────────────────────────────────
# 4. 主处理函数
# ──────────────────────────────────────────────────────────────
def format_m_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Windows换行统一
    content = content.replace('\r\n', '\n').replace('\r', '\n')
    lines = content.split('\n')

    # 分离注释头（前6行）和代码体
    header_lines = []
    code_start = 0
    for i, l in enumerate(lines):
        if l.startswith('% ') or l.startswith('%Source') or l == '':
            header_lines.append(l)
            code_start = i + 1
            if i >= 7:  # 超过8行说明头部结束
                break
        elif not l.startswith('%'):
            code_start = i
            break

    # 修正 Function 行
    header_lines = [clean_function_line(l + '\n').rstrip('\n') if l.startswith('% Function:') else l
                    for l in header_lines]

    code_lines = [l + '\n' for l in lines[code_start:]]

    # 步骤1：合并孤立注释
    code_lines = merge_trailing_comments(code_lines)

    # 步骤2：添加缩进
    code_lines = add_indentation(code_lines)

    # 步骤3：去掉每行末尾多余空格（保留换行）
    code_lines = [l.rstrip() + '\n' for l in code_lines]

    # 重新组合
    header = '\n'.join(header_lines)
    code = ''.join(code_lines).rstrip('\n')

    new_content = header + '\n\n' + code + '\n'

    with open(path, 'w', encoding='utf-8') as f:
        f.write(new_content)

# ──────────────────────────────────────────────────────────────
# 5. 批量处理
# ──────────────────────────────────────────────────────────────
total_formatted = 0
total_deleted = 0

for chapter in CHAPTERS:
    ch_dir = os.path.join(BASE, chapter)
    if not os.path.isdir(ch_dir):
        continue

    m_files = [f for f in os.listdir(ch_dir) if f.endswith('.m')]

    print(f"\n=== {chapter} ({len(m_files)} 个文件) ===")

    for fname in m_files:
        path = os.path.join(ch_dir, fname)

        # 删除 _dup 文件（有同名正本时）
        if '_dup' in fname:
            base_name = fname.replace('_dup', '')
            base_path = os.path.join(ch_dir, base_name)
            if os.path.exists(base_path):
                os.remove(path)
                print(f"  DEL(dup): {fname}")
                total_deleted += 1
                continue
            else:
                # 没有正本就重命名为正本
                os.rename(path, base_path)
                print(f"  RENAME: {fname} -> {base_name}")
                path = base_path
                fname = base_name

        try:
            format_m_file(path)
            print(f"  OK: {fname}")
            total_formatted += 1
        except Exception as e:
            print(f"  ERR: {fname} -> {e}")

print(f"\n{'='*50}")
print(f"格式化完成: {total_formatted} 个文件")
print(f"删除 _dup:   {total_deleted} 个文件")
