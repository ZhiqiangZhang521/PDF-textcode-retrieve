"""
第3章 .m 文件后处理：
1. 合并跨页截断的代码块
2. 修正 OCR 错误
3. 修正 Function 注释头
"""
import os, re

CH3 = r"d:\大二下学期\Computer_version\第3章"

def read(fname):
    path = os.path.join(CH3, fname)
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def write(fname, content):
    path = os.path.join(CH3, fname)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"  OK: {fname}")

def fix_function_line(content, new_func):
    return re.sub(r'^% Function:.*$', f'% Function: {new_func}', content, flags=re.MULTILINE)

# ─── 1. 合并 code02 + code03（线性/非线性点运算，跨页截断）───────────────────
# code02: imread pout.tif + subplot(1,4,1) + subplot(1,4,2) [截断]
# code03: imshow(imadjust...) + subplot(1,4,3) + subplot(1,4,4) [后半]
# 合并为 gamma_correction.m，删掉 code02/code03，重命名

c2 = read("ch3_1_1_code02.m")
c3 = read("ch3_1_2_code03.m")

# 提取 code02 的代码体（去掉注释头）
def strip_header(content):
    """去掉前6行注释头及空行，返回纯代码"""
    lines = content.splitlines()
    # 找到第一个非注释、非空行
    i = 0
    for i, l in enumerate(lines):
        if not l.strip().startswith('%') and l.strip():
            break
    return '\n'.join(lines[i:])

code2_body = strip_header(c2)
code3_body = strip_header(c3)

merged = f"""\
% Source: 数字图像处理及MATLAB实现（第4版）
% Chapter: 第3章
% Section: 3.1.1 / 3.1.2
% Pages: 38-39
% Function: 非线性点运算 - Gamma变换对比 (imadjust, gamma=0.5/1/1.5)

{code2_body}
{code3_body}
"""

# 保存为语义文件名
write("gamma_correction.m", merged)
# 删掉原来两个截断文件
for f in ["ch3_1_1_code02.m", "ch3_1_2_code03.m"]:
    os.remove(os.path.join(CH3, f))
    print(f"  DEL: {f}")

# ─── 2. 合并 code07 + code08（图像除法，跨页截断）────────────────────────────
# code07: 4 imshow 只有前1行 subplot(1,4,1)
# code08: 后3行 subplot(1,4,2~4)
c7 = read("ch3_2_2_code07.m")
c8 = read("ch3_2_4_code08.m")

code7_body = strip_header(c7)
code8_body = strip_header(c8)

merged2 = f"""\
% Source: 数字图像处理及MATLAB实现（第4版）
% Chapter: 第3章
% Section: 3.2.2 / 3.2.4
% Pages: 43-44
% Function: 图像除法运算 - 对moon图像进行不同比例的除法并对比显示

{code7_body}
{code8_body}
"""

write("image_division.m", merged2)
for f in ["ch3_2_2_code07.m", "ch3_2_4_code08.m"]:
    os.remove(os.path.join(CH3, f))
    print(f"  DEL: {f}")

# ─── 3. 修正 code12：OCR错误 "crop');5" -> "crop');" ─────────────────────────
c12 = read("ch3_3_2_code12.m")
c12_fixed = c12.replace("'crop');5", "'crop');")
# 同时修正 Function 行
c12_fixed = fix_function_line(c12_fixed, "图像旋转 - imrotate 60度，bilinear插值，crop与不crop对比")
write("ch3_3_2_code12.m", c12_fixed)

# ─── 4. 修正其他 Function 注释头 ─────────────────────────────────────────────
FIXES = {
    "ch3_1_1_code01.m": "线性点运算 - 对比度/亮度调节与图像反色 (a*I + b)",
    "ch3_2_1_code04.m": "加法运算 - 高斯噪声叠加与100次平均去噪",
    "ch3_2_2_code05.m": "减法运算 - 两幅图像相减提取噪声 (imsubtract)",
    "ch3_2_2_code06.m": "乘法运算 - 图像与二值掩膜相乘 (immultiply)",
    "ch3_2_4_code09.m": "逻辑运算 - 两幅二值图像的与/或/非运算 (and, or, not)",
    "ch3_3_1_code10.m": "图像平移 - 向右下平移20像素，超出区域置0",
    "ch3_3_2_code11.m": "图像镜像 - 水平镜像翻转",
    "ch3_3_4_code13.m": "图像缩放 - imresize放大2倍/缩小0.5倍",
    "ch3_3_5_code14.m": "灰度重采样 - 最近邻/双线性/三次内插三种插值法放大对比",
}

for fname, func in FIXES.items():
    content = read(fname)
    content = fix_function_line(content, func)
    write(fname, content)

print("\n第3章后处理完成！")
print("\n最终文件列表:")
for f in sorted(os.listdir(CH3)):
    if f.endswith('.m'):
        print(f"  {f}")
