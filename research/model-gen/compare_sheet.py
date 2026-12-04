"""compare.mjs 用：每個模型 9 格排成一列（9 欄），多個模型上下排；最左邊寫模型名稱。用法：compare_sheet.py <輸出> <模型數> <圖…>"""
import sys
from PIL import Image
out, n, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
per = len(files) // n
ims = [Image.open(f).convert('RGB') for f in files]
w, h = ims[0].size
sheet = Image.new('RGB', (w * per, h * n), (20, 20, 28))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % per) * w, (i // per) * h))
sheet.save(out)
