"""
第4章 .m 文件后处理：
1. 合并跨页截断的代码块
2. 标记纯输出块
3. 修正 OCR 错误（#18 有一行换行错误）
4. 修正 Function 注释头
"""
import os, re

CH4 = r"d:\大二下学期\Computer_version\第4章"

def read(fname):
    path = os.path.join(CH4, fname)
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def write(fname, content):
    path = os.path.join(CH4, fname)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"  OK: {fname}")

def fix_func(content, new_func):
    return re.sub(r'^% Function:.*$', f'% Function: {new_func}', content, flags=re.MULTILINE)

def strip_header(content):
    lines = content.splitlines()
    for i, l in enumerate(lines):
        if not l.strip().startswith('%') and l.strip():
            return '\n'.join(lines[i:])
    return content

# ─── 1. 合并 fourier_transform.m + ch4_4_4_code02.m（傅里叶旋转性，跨页截断）
c1 = read("fourier_transform.m")
c2 = read("ch4_4_4_code02.m")
merged1 = (
    "% Source: 数字图像处理及MATLAB实现（第4版）\n"
    "% Chapter: 第4章\n"
    "% Section: 4.4.3 / 4.4.4\n"
    "% Pages: 63-64\n"
    "% Function: 傅里叶变换旋转性 - 构造矩形图像、旋转315度、对比频谱\n\n"
    + strip_header(c1) + "\n"
    + strip_header(c2) + "\n"
)
write("fourier_rotation.m", merged1)
os.remove(os.path.join(CH4, "fourier_transform.m"))
os.remove(os.path.join(CH4, "ch4_4_4_code02.m"))
print("  DEL: fourier_transform.m  ch4_4_4_code02.m")

# ─── 2. 合并 ch4_4_4_code03.m + ch4_4_6_code04.m（比例尺度展宽，跨页截断）
c3 = read("ch4_4_4_code03.m")
c4 = read("ch4_4_6_code04.m")
merged2 = (
    "% Source: 数字图像处理及MATLAB实现（第4版）\n"
    "% Chapter: 第4章\n"
    "% Section: 4.4.4 / 4.4.6\n"
    "% Pages: 64-65\n"
    "% Function: 傅里叶变换尺度性 - 比例尺度展宽对频谱的影响\n\n"
    + strip_header(c3) + "\n"
    + strip_header(c4) + "\n"
)
write("fourier_scale.m", merged2)
os.remove(os.path.join(CH4, "ch4_4_4_code03.m"))
os.remove(os.path.join(CH4, "ch4_4_6_code04.m"))
print("  DEL: ch4_4_4_code03.m  ch4_4_6_code04.m")

# ─── 3. 合并 ch4_4_8_code08.m + ch4_5_code09.m（相位幅值互换，跨页截断）
c8 = read("ch4_4_8_code08.m")
c9 = read("ch4_5_code09.m")
merged3 = (
    "% Source: 数字图像处理及MATLAB实现（第4版）\n"
    "% Chapter: 第4章\n"
    "% Section: 4.4.8 / 4.5\n"
    "% Pages: 67-68\n"
    "% Function: 傅里叶变换相位与幅值分析 - 分离幅值谱/相位谱并重建图像\n\n"
    + strip_header(c8) + "\n"
    + strip_header(c9) + "\n"
)
write("fourier_phase_amplitude.m", merged3)
os.remove(os.path.join(CH4, "ch4_4_8_code08.m"))
os.remove(os.path.join(CH4, "ch4_5_code09.m"))
print("  DEL: ch4_4_8_code08.m  ch4_5_code09.m")

# ─── 4. 合并 ch4_6_4_code17.m + ch4_6_4_code18.m（小波变换，跨页截断）
c17 = read("ch4_6_4_code17.m")
c18 = read("ch4_6_4_code18.m")

# code18 有 OCR 换行错误：第371行 "数维数一致" 是上一行的延续
c18_body = strip_header(c18)
# 修正：把孤立的 "数维数一致" 接回上一行
c18_body = c18_body.replace(
    '%填充一级小波高频系数数组,使两级系\n数维数一致',
    '%填充一级小波高频系数数组,使两级系数维数一致'
)

merged4 = (
    "% Source: 数字图像处理及MATLAB实现（第4版）\n"
    "% Chapter: 第4章\n"
    "% Section: 4.6.4\n"
    "% Pages: 80-81\n"
    "% Function: 小波变换 - db4小波一级/二级分解与重构 (dwt2/wavedec2)\n\n"
    + strip_header(c17) + "\n"
    + c18_body + "\n"
)
write("wavelet_transform.m", merged4)
os.remove(os.path.join(CH4, "ch4_6_4_code17.m"))
os.remove(os.path.join(CH4, "ch4_6_4_code18.m"))
print("  DEL: ch4_6_4_code17.m  ch4_6_4_code18.m")

# ─── 5. 标记纯输出块（#14, #16）
for fname, func in [
    ("ch4_6_2_code14.m", "Walsh-Hadamard变换 - 程序运行结果（矩阵W，非可执行脚本）"),
    ("ch4_6_2_code16.m", "Walsh-Hadamard变换 - 程序运行结果（复原矩阵f，非可执行脚本）"),
]:
    c = read(fname)
    c = fix_func(c, func)
    c = c.replace(
        re.search(r'(% Function:.*\n\n)', c).group(1),
        re.search(r'(% Function:.*\n\n)', c).group(1) + "%% OUTPUT ONLY - 书中程序运行结果，不可直接执行\n"
    )
    write(fname, c)

# ─── 6. 修正其余文件的 Function 注释头
FIXES = {
    "ch4_4_6_code05.m":    "傅里叶变换平均值性质 - 图像乘exp(-1)后的频谱变化",
    "fourier_transform_v2.m": "傅里叶卷积定理 - 用fft2实现二维卷积并与conv2验证",
    "ch4_4_8_code07.m":    "傅里叶变换实例 - 加高斯噪声图像的频谱显示",
    "ch4_5_code10.m":      "傅里叶幅值/相位互换 - lena与boy图像的幅值谱和相位谱互换重建",
    "ch4_6_1_code11.m":    "离散余弦变换 - dct2正变换与idct2反变换",
    "dct_compression.m":   "DCT图像压缩 - 8x8分块DCT、量化、反量化、IDCT重建",
    "ch4_6_2_code13.m":    "Walsh-Hadamard变换 - 手动矩阵运算计算WHT",
    "ch4_6_2_code15.m":    "Walsh-Hadamard反变换 - 由变换结果W反求原矩阵f",
}

for fname, func in FIXES.items():
    c = read(fname)
    c = fix_func(c, func)
    write(fname, c)

print("\n第4章后处理完成！\n最终文件列表:")
for f in sorted(os.listdir(CH4)):
    if f.endswith('.m'):
        print(f"  {f}")
