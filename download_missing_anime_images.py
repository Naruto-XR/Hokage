import os
import json
import requests
import re
import hashlib
import urllib.parse
import time

IMG_DIR = 'img'
DATA_FILE = 'anime_data.json'
EXTS = ['.jpg', '.png', '.jpeg', '.webp']

# --- إعدادات Google Custom Search API ---
# للحصول على مفتاح API: https://developers.google.com/custom-search/v1/overview
# للحصول على cx (معرّف محرك البحث): https://programmablesearchengine.google.com/
GOOGLE_API_KEY = ''  # ضع مفتاحك هنا
GOOGLE_CX = ''       # ضع معرف محرك البحث هنا

# تحميل صورة من url وحفظها
def download_image(url, path):
    try:
        print(f'📥 جاري تحميل: {url}')
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            with open(path, 'wb') as f:
                f.write(r.content)
            print(f'✔️ تم تحميل الصورة: {path}')
            return True
        else:
            print(f'❌ فشل تحميل {url} (status: {r.status_code})')
            return False
    except Exception as e:
        print(f'❌ خطأ أثناء تحميل {url}: {e}')
        return False

def image_exists(base_name):
    for ext in EXTS:
        if os.path.exists(os.path.join(IMG_DIR, base_name + ext)):
            return True
    return False

# دالة تنظيف اسم الملف من الرموز غير المسموحة
def clean_filename(title):
    # إزالة الرموز غير المسموحة في أسماء الملفات
    clean_name = re.sub(r'[<>:"/\\|?*]', '', title)
    # استبدال المسافات المتعددة بمسافة واحدة
    clean_name = re.sub(r'\s+', ' ', clean_name)
    # إزالة المسافات من البداية والنهاية
    clean_name = clean_name.strip()
    return clean_name

# دالة حساب نسبة التشابه البسيطة بين عنوانين
def simple_similarity(a, b):
    a, b = a.lower(), b.lower()
    a, b = ''.join(c for c in a if c.isalnum() or c in '_-'), ''.join(c for c in b if c.isalnum() or c in '_-')
    matches = sum(1 for x, y in zip(a, b) if x == y)
    return matches / max(len(a), len(b), 1)

# دالة جلب صورة الأنمي من Jikan API
def get_image_from_jikan(title):
    try:
        print(f'🔍 جاري البحث عن: {title}')
        url = f'https://api.jikan.moe/v4/anime?q={requests.utils.quote(title)}&limit=10'
        r = requests.get(url, timeout=20)
        if r.status_code == 200:
            data = r.json()
            best_score = 0
            best_img = None
            best_title = None
            
            for item in data.get('data', []):
                jikan_title = item.get('title')
                score = simple_similarity(title, jikan_title)
                
                # البحث عن الصورة في مختلف الأحجام
                images = item.get('images', {})
                img_url = None
                
                # جرب webp أولاً (أفضل جودة)
                if 'webp' in images:
                    img_url = images['webp'].get('large_image_url') or images['webp'].get('image_url')
                
                # إذا لم توجد webp، جرب jpg
                if not img_url and 'jpg' in images:
                    img_url = images['jpg'].get('large_image_url') or images['jpg'].get('image_url')
                
                # إذا لم توجد jpg، جرب أي صورة متاحة
                if not img_url:
                    for ext in ['webp', 'jpg', 'jpeg', 'png']:
                        if ext in images:
                            img_url = images[ext].get('large_image_url') or images[ext].get('image_url')
                            if img_url:
                                break
                
                if score > best_score and img_url:
                    best_score = score
                    best_img = img_url
                    best_title = jikan_title
            
            if best_img:
                print(f'✅ تم العثور على صورة (تشابه: {int(best_score*100)}%): {best_title}')
                return best_img, best_title
            else:
                print(f'❌ لم يتم العثور على صورة مناسبة')
                return None, None
                
    except Exception as e:
        print(f'❌ خطأ أثناء جلب صورة من Jikan للأنمي {title}: {e}')
        return None, None

# دالة تنظيف العنوان من الكلمات الزائدة والرموز
def clean_title(title):
    # إزالة الكلمات الزائدة
    title = re.sub(r'مدبلج|جميع|Movies|أفلام|اونلاين|مترجم|عربي', '', title, flags=re.I)
    # إزالة الأقواس والمحتوى داخلها
    title = re.sub(r'\(.*?\)', '', title)
    # إزالة الأقواس المربعة والمحتوى داخلها
    title = re.sub(r'\[.*?\]', '', title)
    # تنظيف المسافات المتعددة
    title = re.sub(r'\s+', ' ', title)
    return title.strip()

# دالة جلب أفضل صورة للأنمي
def get_best_image(title):
    print(f'\n🎬 جاري البحث عن صورة للأنمي: {title}')
    
    # جرب البحث بالعنوان الأصلي
    img, jikan_title = get_image_from_jikan(title)
    if img:
        return img, jikan_title
    
    # جرب البحث بعد تنظيف العنوان
    cleaned = clean_title(title)
    if cleaned != title:
        print(f'🔄 جاري البحث بالعنوان المنظف: {cleaned}')
        img, jikan_title = get_image_from_jikan(cleaned)
        if img:
            return img, jikan_title
    
    # جرب البحث بأول كلمتين من العنوان المنظف
    words = cleaned.split()
    if len(words) >= 2:
        part = ' '.join(words[:2])
        print(f'🔄 جاري البحث بأول كلمتين: {part}')
        img, jikan_title = get_image_from_jikan(part)
        if img:
            return img, jikan_title
    
    # جرب البحث بأول كلمة فقط
    if len(words) >= 1:
        first_word = words[0]
        print(f'🔄 جاري البحث بالكلمة الأولى: {first_word}')
        img, jikan_title = get_image_from_jikan(first_word)
        if img:
            return img, jikan_title
    
    # إذا لم يتم العثور، جرب Google
    print(f'🔍 جاري البحث عبر Google...')
    google_img = search_image_google(cleaned)
    if google_img:
        print(f'✅ تم العثور على صورة عبر Google')
        return google_img, None
    
    print(f'❌ لم يتم العثور على صورة للأنمي: {title}')
    return None, None

def search_image_google(title):
    if not GOOGLE_API_KEY or not GOOGLE_CX:
        print('⚠️ لم يتم ضبط GOOGLE_API_KEY أو GOOGLE_CX. تخطى البحث عبر Google.')
        return None
    
    query = urllib.parse.quote(title + ' anime')
    url = f'https://www.googleapis.com/customsearch/v1?q={query}&cx={GOOGLE_CX}&key={GOOGLE_API_KEY}&searchType=image&num=3'
    
    try:
        r = requests.get(url, timeout=20)
        if r.status_code == 200:
            data = r.json()
            items = data.get('items', [])
            for item in items:
                link = item.get('link')
                if link and any(link.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    return link
                # إذا لم يوجد امتداد، جرب أول صورة
                if link:
                    return link
        else:
            print(f'❌ فشل البحث عبر Google (status: {r.status_code})')
    except Exception as e:
        print(f'❌ خطأ أثناء البحث عبر Google: {e}')
    return None

def main():
    print('🚀 بدء تحميل صور الأنميات...')
    print('=' * 50)
    
    # التأكد من وجود مجلد الصور
    if not os.path.exists(IMG_DIR):
        os.makedirs(IMG_DIR)
        print(f'📁 تم إنشاء مجلد: {IMG_DIR}')
    
    # قراءة ملف JSON
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f'📖 تم قراءة {len(data)} أنمي من ملف JSON')
    except Exception as e:
        print(f'❌ خطأ في قراءة ملف JSON: {e}')
        return
    
    downloaded = 0
    skipped = 0
    failed = 0
    failed_titles = []
    
    total_anime = len(data)
    
    for i, (title, info) in enumerate(data.items(), 1):
        print(f'\n[{i}/{total_anime}] جاري معالجة: {title}')
        
        # تنظيف اسم الملف
        clean_name = clean_filename(title)
        base_name = clean_name.replace(' ', '_')
        
        # التحقق من وجود الصورة
        if image_exists(base_name):
            print(f'⏭️ الصورة موجودة مسبقاً: {base_name}')
            skipped += 1
            continue
        
        # جلب الصورة
        img_url, jikan_title = get_best_image(title)
        
        if img_url:
            # تحديد امتداد الملف
            ext = os.path.splitext(img_url)[1].lower()
            if ext not in EXTS:
                ext = '.jpg'  # افتراضي
            
            save_path = os.path.join(IMG_DIR, base_name + ext)
            
            # تحميل الصورة
            if download_image(img_url, save_path):
                downloaded += 1
                print(f'✅ تم تحميل صورة: {base_name + ext}')
            else:
                failed += 1
                failed_titles.append(title)
                print(f'❌ فشل تحميل صورة: {title}')
        else:
            failed += 1
            failed_titles.append(title)
            print(f'❌ لم يتم العثور على صورة: {title}')
        
        # انتظار قليل لتجنب حظر API
        time.sleep(1)
    
    # ملخص النتائج
    print('\n' + '=' * 50)
    print('📊 ملخص النتائج:')
    print(f'✅ تم تحميل: {downloaded} صورة')
    print(f'⏭️ تم تخطي: {skipped} صورة (موجودة مسبقاً)')
    print(f'❌ فشل تحميل: {failed} صورة')
    print(f'📁 إجمالي الأنميات: {total_anime}')
    
    if failed_titles:
        print(f'\n❌ الأنميات التي فشل تحميل صورها:')
        for title in failed_titles:
            print(f'  - {title}')
    
    print(f'\n🎉 تم الانتهاء من تحميل الصور!')

if __name__ == '__main__':
    main() 