"""
后处理：修正 .m 文件注释头的功能摘要，并给纯输出块加标记
"""
import os, re

CH2 = r"d:\大二下学期\Computer_version\第2章"

# 手工校正表：文件名 -> (正确功能描述, 是否为纯输出块)
FIXES = {
    "ch2_1_2_code01.m": ("马赫带效应 - 灰度级演示 (imagesc)", False),
    "ch2_1_2_code02.m": ("马赫带效应 - 三种背景亮度对比 (dark/middle/bright)", False),
    "ch2_2_4_code03.m": ("二值图像 - 创建棋盘格并显示", False),
    "ch2_2_4_code04.m": ("二值图像 - 程序运行结果（矩阵输出，非可执行脚本）", True),
    "ch2_2_4_code05.m": ("灰度图像 - 读取lena.jpg并裁剪子图", False),
    "ch2_2_4_code06.m": ("灰度图像 - 显示裁剪子图并输出像素值", False),
    "ch2_2_4_code07.m": ("灰度图像 - 程序运行结果（矩阵输出，非可执行脚本）", True),
    "ch2_2_4_code08.m": ("彩色图像 - 读取smile.png并提取RGB三分量", False),
    "ch2_2_4_code09.m": ("彩色图像 - 程序运行结果（R/G/B分量矩阵，非可执行脚本）", True),
}

for fname, (new_func, is_output) in FIXES.items():
    path = os.path.join(CH2, fname)
    if not os.path.exists(path):
        print(f"  [跳过] {fname} 不存在")
        continue

    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 替换 Function 行
    content = re.sub(
        r'^% Function:.*$',
        f'% Function: {new_func}',
        content, flags=re.MULTILINE
    )

    # 纯输出块：在注释头后、代码前插入 %% OUTPUT ONLY
    if is_output:
        # 找到空行（注释头结束后的空行）之后插入标记
        content = re.sub(
            r'(% Function:.*\n\n)',
            r'\1%% OUTPUT ONLY - 书中程序运行结果，不可直接执行\n',
            content
        )

    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    tag = " [OUTPUT]" if is_output else ""
    print(f"  OK{tag}: {fname}")

print("\n注释头修正完成！")
