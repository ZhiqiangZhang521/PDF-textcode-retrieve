import fitz
import re
import os

pdf_path = r"d:\大二下学期\Computer_version\174.数字图像处理及MATLAB实现 第4版.pdf"
base_dir = r"d:\大二下学期\Computer_version"

doc = fitz.open(pdf_path)

def clean_code(text):
    text = text.replace('，', ',').replace('；', ';').replace('（', '(').replace('）', ')')
    text = text.replace('：', ':').replace('。', '.')
    lines = text.split('\n')
    clean_lines = []
    
    for line in lines:
        l_stripped = line.strip()
        if not l_stripped:
            continue
        
        if re.match(r'^图\s*\d+\.\d+', l_stripped) or re.match(r'^（[a-z]）', l_stripped):    
            break
            
        if len(l_stripped) < 4 and not l_stripped.startswith('%') and not l_stripped.startswith('end'):
            if '=' not in l_stripped and '+' not in l_stripped and '-' not in l_stripped and '*' not in l_stripped:
                continue
                
        clean_lines.append(line)
        
    return "\n".join(clean_lines)

def clean_filename(name):
    name = re.sub(r'[\\/:*?"<>|\n\r\t]', '', name).strip()
    return name[:30] if name else "代码片段"

blocks_saved = 0
current_chapter = 1

for p_num in range(14, doc.page_count):
    page = doc.load_page(p_num)
    blocks = page.get_text("blocks")
    
    expect_code = False
    code_title = ""
    
    for b in blocks:
        if b[-1] != 0: continue
            
        block_text = b[4].strip()
        
        m = re.search(r'第\s*(\d+)\s*章', block_text)
        if m:
            c = int(m.group(1))
            if 0 < c <= 20: 
                current_chapter = c
                
        if "程序如下：" in block_text or "程序如下:" in block_text or "代码如下：" in block_text or "代码如下" in block_text:
            expect_code = True
            code_title = block_text
            continue
            
        is_matlab = False
        if expect_code:
            if '%' in block_text or 'imshow(' in block_text or 'subplot(' in block_text or '=' in block_text:
                is_matlab = True
        
        if not is_matlab:
            if '%' in block_text and ('=' in block_text or ';' in block_text or '[' in block_text):
                is_matlab = True
                
        if is_matlab:
            cleaned = clean_code(block_text)
            if not cleaned.strip(): continue
                
            chapter_folder = os.path.join(base_dir, f"第{current_chapter}章")
            os.makedirs(chapter_folder, exist_ok=True)
            
            name = ""
            m2 = re.search(r'图\s*\d+\.\d+', code_title)
            if m2: name = m2.group(0).replace(" ", "")
            else: name = code_title.replace("的MATLAB程序如下：", "").replace("程序如下：", "").replace("代码如下：", "")[-15:]
                
            if not name.strip() or "代码" in name:
                lines = cleaned.split('\n')
                fc = next((l.strip()[1:].strip() for l in lines if l.strip().startswith('%')), "")
                if fc: name = fc
                
            final_name = clean_filename(name)
            if "代码" in final_name or not final_name.strip(): 
                final_name = f"代码_{blocks_saved+1}"
                
            final_path = os.path.join(chapter_folder, f"{final_name}.m")
            counter = 1
            base_final = final_path[:-2]
            while os.path.exists(final_path):
                final_path = f"{base_final}_{counter}.m"
                counter += 1
                
            with open(final_path, "w", encoding="utf-8") as f:
                f.write(cleaned)
                
            blocks_saved += 1
            expect_code = False
            code_title = ""
            
print(f"Extraction completed cleanly. Total code files: {blocks_saved}")
