# -*- coding: utf-8 -*-
from docx import Document
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

path = r'c:\Users\smirn\Downloads\Telegram Desktop\курсач ТРПО.docx'
try:
    doc = Document(path)
    with open(r'c:\Kyrsach\docs\ref_content.txt', 'w', encoding='utf-8') as f:
        for i, para in enumerate(doc.paragraphs):
            t = para.text[:200] if para.text else ""
            f.write(f"{i}: {t}\n")
        f.write("\n--- TABLES ---\n")
        for i, table in enumerate(doc.tables):
            f.write(f"\nTable {i}: {len(table.rows)} rows, {len(table.columns)} cols\n")
            for ri, row in enumerate(table.rows[:8]):
                cells = [c.text[:50].replace('\n',' ') for c in row.cells]
                f.write(f"  Row {ri}: {cells}\n")
        f.write(f"\n--- TOTAL: {len(doc.paragraphs)} paras, {len(doc.tables)} tables ---\n")
except Exception as e:
    import traceback
    with open(r'c:\Kyrsach\docs\ref_error.txt', 'w', encoding='utf-8') as f:
        f.write(str(e) + "\n" + traceback.format_exc())
    sys.exit(1)
print("Done. Check docs/ref_content.txt")
