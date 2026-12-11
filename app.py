import os
import requests
import json
from flask import Flask, render_template, request, jsonify, send_file
from dotenv import load_dotenv
from datetime import datetime
import io

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

app = Flask(__name__)

# دیتابیس دانشنامه
encyclopedia = {
    "پلاستیک": "پلاستیک‌ها از پلیمرهای مصنوعی ساخته می‌شوند که تجزیه آن‌ها در طبیعت صدها سال طول می‌کشد. بازیافت آن‌ها به کاهش مصرف سوخت‌های فسیلی و آلودگی محیط زیست کمک شایانی می‌کند.",
    "کاغذ": "کاغذ از الیاف سلولز درختان تهیه می‌شود. با بازیافت هر تن کاغذ، می‌توان از قطع شدن تعداد زیادی درخت جلوگیری کرد و مصرف آب و انرژی را به شدت کاهش داد.",
    "شیشه": "شیشه از ذوب کردن شن و ماسه، سودا و سنگ آهک ساخته می‌شود. شیشه قابلیت بازیافت بی‌نهایت بدون افت کیفیت را دارد و فرآیند ذوب آن صرفه‌جویی بالایی در انرژی دارد.",
    "فلزات": "فلزات مانند آلومینیوم و آهن قابلیت بازیافت بسیار بالایی دارند. بازیافت آلومینیوم نسبت به تولید دوباره آن از سنگ معدن، تا ۹۵ درصد انرژی کمتری مصرف می‌کند.",
    "مواد آلی": "مواد آلی و پسماندهای تر از پسماندهای گیاهی و جانوری تولید می‌شوند. این مواد با روش کمپوست تبدیل به کود بسیار غنی برای کشاورزی و تقویت خاک می‌شوند.",
    "الکترونیک": "قطعات الکترونیکی شامل فلزات گرانبها (طلا، نقره، مس) و مواد سمی هستند. بازیافت اصولی آن‌ها از ورود مواد خطرناک به طبیعت جلوگیری کرده و فلزات را بازمی‌گرداند.",
    "بافتنی": "مواد نساجی و لباس‌ها از الیاف طبیعی یا مصنوعی تهیه می‌شوند. بازیافت پوشاک به کاهش حجم سایت‌های دفن زباله و صرفه‌جویی در صنایع نساجی کمک می‌کند.",
    "شیشه‌ای": "ظروف و بطری‌های شیشه‌ای پس از جمع‌آوری، شسته، خرد و ذوب می‌شوند تا محصولات جدید شیشه‌ای ساخته شوند و از انباشت زباله جلوگیری گردد."
}

history_data = []

def call_gemini_api(prompt, image_data=None):
    """
    این تابع از یک واسطه (Proxy) استفاده می‌کند تا بدون نیاز به VPN در سیستم شما، 
    به گوگل متصل شود.
    """
    # استفاده از یک سرویس واسطه برای دور زدن فیلترینگ
    # این آدرس یک نمونه از پروکسی‌های عمومی است.
    proxy_url = "https://api.allorigins.win/raw?url="
    target_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={API_KEY}"
    
    full_url = proxy_url + target_url

    headers = {'Content-Type': 'application/json'}
    
    if image_data:
        import base64
        base64_image = base64.b64encode(image_data).decode('utf-8')
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/jpeg", "data": base64_image}}
                ]
            }]
        }
    else:
        payload = {
            "contents": [{"parts": [{"text": f"لطفاً به فارسی پاسخ بده: {prompt}"}]}]
        }

    try:
        # ارسال درخواست به واسطه (Proxy)
        response = requests.post(full_url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            res_json = response.json()
            # در برخی واسطه‌ها ساختار JSON ممکن است کمی متفاوت باشد، اما این استاندارد است
            return res_json['candidates'][0]['content']['parts'][0]['text']
        else:
            return f"خطای سرویس واسطه: {response.status_code} - {response.text}"
    except Exception as e:
        return f"خطای اتصال: {str(e)}"

@app.route('/')
def index():
    current_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    return render_template('index.html', date=current_date, encyclopedia=encyclopedia)

@app.route('/chat', methods=['POST'])
def chat():
    user_msg = request.json.get('message')
    if not user_msg:
        return jsonify({"error": "پیام خالی است"}), 400
    
    answer = call_gemini_api(user_msg)
    if "خطا" in answer:
        return jsonify({"answer": answer}), 500
        
    history_data.append({"user": user_msg, "bot": answer, "time": datetime.now().strftime("%H:%M")})
    return jsonify({"answer": answer})

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'image' not in request.files:
        return jsonify({"error": "تصویری یافت نشد"}), 400
    
    file = request.files['image']
    img_bytes = file.read()
    
    prompt = "این تصویر را تحلیل کن و بگو چه نوع پسماندی است و چطور باید بازیافت شود؟ پاسخ فقط به فارسی باشد."
    answer = call_gemini_api(prompt, img_bytes)
    
    if "خطا" in answer:
        return jsonify({"answer": answer}), 500

    history_data.append({"user": "📷 تحلیل تصویر", "bot": answer, "time": datetime.now().strftime("%H:%M")})
    return jsonify({"answer": answer})

@app.route('/history/download', methods=['GET'])
def download_history():
    if not history_data:
        return "تاریخچه‌ای وجود ندارد", 404
    content = "تاریخچه بازیافت EcoCycle\n" + "="*30 + "\n"
    for item in history_data:
        content += f"[{item['time']}] کاربر: {item['user']}\nبات: {item['bot']}\n{'-'*20}\n"
    proxy = io.BytesIO(content.encode('utf-8'))
    return send_file(proxy, download_name="history.txt", as_attachment=True)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
