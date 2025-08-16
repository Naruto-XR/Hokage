import os
import json

img_dir = "img"
output_js = "js/all_images.js"

# تأكد من وجود مجلد js
os.makedirs("js", exist_ok=True)

files = [f for f in os.listdir(img_dir) if os.path.isfile(os.path.join(img_dir, f))]
with open(output_js, "w", encoding="utf-8") as f:
    f.write("const allImages = " + json.dumps(files, ensure_ascii=False, indent=2) + ";\n")
print(f"✅ تم إنشاء {output_js} بعدد {len(files)} صورة.") 