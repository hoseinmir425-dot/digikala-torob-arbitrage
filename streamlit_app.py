import streamlit as st
import requests
from datetime import datetime

st.set_page_config(
    page_title="آربیتراژ هوشمند",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# استایل ساده
st.markdown("""
<style>
    .main-header {text-align: center; color: #1f77b4;}
    .card {background-color: #f8f9fa; padding: 15px; border-radius: 10px; margin-bottom: 10px;}
</style>
""", unsafe_allow_html=True)

st.markdown("<h1 class='main-header'>🛒 آربیتراژ هوشمند قیمت</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;'>مخصوص ساکنین تهران | پیدا کردن ارزان‌ترین قیمت و پیشنهاد خرید/فروش</p>", unsafe_allow_html=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
    "Accept-Language": "fa-IR,fa;q=0.9"
}

CATEGORIES = {
    "📱 موبایل و تبلت": ["گوشی سامسونگ", "گوشی شیائومی", "گوشی آیفون", "تبلت"],
    "💻 لپ‌تاپ": ["لپ‌تاپ ایسوس", "لپ‌تاپ لنوو", "لپ‌تاپ اچ‌پی", "لپ‌تاپ اپل"],
    "🎧 صوتی و تصویری": ["هدفون بلوتوثی", "اسپیکر", "ایرپاد", "هدفون گیمینگ"],
    "🏠 لوازم خانگی": ["جاروبرقی", "اتو بخار", "چای‌ساز", "پنکه"],
    "👟 مد و پوشاک": ["کفش نایک", "کفش آدیداس", "ساعت هوشمند", "کوله پشتی"],
    "🎮 گیمینگ": ["دسته بازی", "کیبورد مکانیکی", "ماوس گیمینگ", "هدست"]
}

@st.cache_data(ttl=600)
def search_digikala(query):
    try:
        r = requests.get(
            "https://api.digikala.com/v1/search/",
            headers=HEADERS,
            params={"q": query, "page": 1, "sort": "price_asc"},
            timeout=10
        )
        if r.status_code != 200:
            return []
        items = []
        for p in r.json().get("data", {}).get("products", [])[:4]:
            price = p.get("default_variant", {}).get("price", {}).get("selling_price", 0)
            if price > 0:
                items.append({
                    "title": p.get("title_fa", "")[:65],
                    "price": price // 10,
                    "url": f"https://www.digikala.com/product/dkp-{p.get('id')}/"
                })
        return items
    except:
        return []

@st.cache_data(ttl=600)
def search_torob(query):
    try:
        r = requests.get(
            "https://api.torob.com/v4/base-product/search/",
            headers=HEADERS,
            params={"q": query, "page": 0},
            timeout=10
        )
        if r.status_code != 200:
            return []
        items = []
        for item in r.json().get("results", [])[:5]:
            price = item.get("price", 0)
            if isinstance(price, str):
                price = int(price.replace(",", "").replace("٫", "")) if price else 0
            if price > 0:
                items.append({
                    "title": (item.get("name1") or item.get("name", ""))[:65],
                    "price": int(price),
                    "url": item.get("web_client_absolute_url", "#")
                })
        return items
    except:
        return []

def calc_profit(buy, sell):
    if buy <= 0 or sell <= 0:
        return None
    net = int(sell * 0.85 - 40000)
    profit = net - buy
    margin = round((profit / buy) * 100, 1) if buy else 0
    if margin >= 20:
        rec, color = "✅ ارزش خرید و فروش دارد", "green"
    elif margin >= 8:
        rec, color = "⚠️ سود متوسط", "orange"
    else:
        rec, color = "❌ پیشنهاد نمی‌شود", "red"
    return {"profit": profit, "margin": margin, "rec": rec, "color": color}

# سایدبار
with st.sidebar:
    st.header("⚙️ تنظیمات")
    selected = st.selectbox("دسته‌بندی", list(CATEGORIES.keys()))
    st.markdown("---")
    if st.button("🔄 رفرش داده‌ها", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption(f"آخرین تلاش: {datetime.now().strftime('%H:%M:%S')}")
    st.info("اگر داده‌ای نیامد، سرور خارج از ایران است و APIها محدود شده‌اند.")

# جستجوی دستی
st.subheader("🔍 جستجوی دستی")
q = st.text_input("نام کالا", placeholder="مثلاً هدفون سونی WH-1000XM5")
if q:
    with st.spinner("در حال دریافت قیمت..."):
        t = search_torob(q)
        d = search_digikala(q)
    if t and d:
        ct = min(t, key=lambda x: x["price"])
        cd = min(d, key=lambda x: x["price"])
        res = calc_profit(ct["price"], cd["price"])
        col1, col2, col3 = st.columns(3)
        col1.metric("ارزان‌ترین ترب", f"{ct['price']:,} تومان")
        col2.metric("ارزان‌ترین دیجی‌کالا", f"{cd['price']:,} تومان")
        if res:
            col3.metric("سود تقریبی", f"{res['profit']:,} تومان", f"{res['margin']}%")
            st.success(res["rec"]) if res["margin"] >= 8 else st.warning(res["rec"])
    else:
        st.error("در حال حاضر از این سرور به دیجی‌کالا و ترب دسترسی نداریم. برای نتیجه واقعی اپ را روی کامپیوتر خودت در تهران اجرا کن.")

st.divider()

# نمایش دسته‌بندی
st.subheader(f"ارزان‌ترین‌های {selected}")

queries = CATEGORIES[selected]
cols = st.columns(2)

for idx, query in enumerate(queries):
    with cols[idx % 2]:
        with st.container(border=True):
            st.markdown(f"### {query}")
            t_items = search_torob(query)
            d_items = search_digikala(query)
            
            if t_items and d_items:
                ct = min(t_items, key=lambda x: x["price"])
                cd = min(d_items, key=lambda x: x["price"])
                res = calc_profit(ct["price"], cd["price"])
                
                st.write(f"**ترب:** {ct['price']:,} تومان")
                st.write(f"**دیجی‌کالا:** {cd['price']:,} تومان")
                if res:
                    if res["margin"] >= 8:
                        st.success(f"{res['rec']} ({res['margin']}%)")
                    else:
                        st.warning(f"{res['rec']} ({res['margin']}%)")
                c1, c2 = st.columns(2)
                c1.link_button("مشاهده در ترب", ct["url"])
                c2.link_button("مشاهده در دیجی‌کالا", cd["url"])
            else:
                st.warning("⚠️ داده در دسترس نیست\n\nسرور خارج از ایران است. برای کارکرد واقعی، اپ را لوکال اجرا کنید.")

st.markdown("---")
st.caption("⚠️ این ابزار فقط جهت تحقیق است. کارمزد تقریبی ۱۵٪ + هزینه بسته‌بندی لحاظ شده. قبل از هر تصمیم، قیمت‌ها را دستی بررسی کنید.")
