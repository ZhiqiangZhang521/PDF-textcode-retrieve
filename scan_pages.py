import fitz, re

doc = fitz.open(r"d:\大二下学期\Computer_version\174.数字图像处理及MATLAB实现 第4版.pdf")
print(f"Total pages: {doc.page_count}")

# 找所有页的前80字
for i in range(doc.page_count):
    t = doc.load_page(i).get_text("text").strip()[:80]
    if t:
        print(f"p{i+1}: {repr(t)}")
