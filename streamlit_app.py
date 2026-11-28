import streamlit as st
import requests
from datetime import datetime
import time

st.set_page_config(page_title="آربیتراژ هوشمند", page_icon="🛒", layout="wide")

st.title("🛒 آربیتراژ هوشمند قیمت")
st.markdown("**مخصوص ساکنین تهران** | مقایسه خودکار ترب و دیجی‌کالا")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8"
}

CATEGORIES = {
    "📱 موبایل": ["گوشی سامسونگ", "گوشی شیائومی", "گوشی آیفون"],
    "💻 لپ‌تاپ": ["لپ‌تاپ ایسوس", "لپ‌تاپ لنوو", "لپ‌تاپ اچ‌پی"],
    "🎧 صوتی": ["هدفون بلوتوثی", "اسپیکر", "ایرپاد"],
    "🏠 خانگی": ["جاروبرقی", "اتو", "چای‌ساز"],
    "👟 مد": ["کفش نایک", "ساعت هوشمند", "کوله پشتی"]
}

def fetch_with_retry(url, params, max_retries=2):
    for attempt in range(max_retries):
        try:
            r = requests.get(url, headers=HEADERS, params=params, timeout=12)
            if r.status_code == 200:
                return r.json()
        except:
            time.sleep(1)
    return None

@st.cache_data(ttl=300)
def search_digikala(query):
    data = fetch_with_retry("https://api.digikala.com/v1/search/", {"q": query, "page": 1, "sort": "price_asc"})
    if not data:
        return []
    products = []
    for p in data.get("data", {}).get("products", [])[:5]:
        price = p.get("default_variant", {}).get("price", {}).get("selling_price", 0)
        if price > 0:
            products.append({
                "title": p.get("title_fa", "بدون عنوان")[:60],
                "price": price // 10,
                "url": f"https://www.digikala.com/product/dkp-{p.get('id')}/"
            })
    return products

@st.cache_data(ttl=300)
def search_torob(query):
    data = fetch_with_retry("https://api.torob.com/v4/base-product/search/", {"q": query, "page": 0})
    if not data:
        return []
    products = []
    for item in data.get("results", [])[:6]:
        price = item.get("price", 0)
        if isinstance(price, str):
            price = int(price.replace(",", "").replace("٫", "")) if price else 0
        if price > 0:
            products.append({
                "title": (item.get("name1") or item.get("name", ""))[:60],
                "price": int(price),
                "url": item.get("web_client_absolute_url", "#")
            })
    return products

def calc_profit(buy, sell):
    if buy <= 0 or sell <= 0:
        return None
    net = int(sell * 0.85 - 40000)
    profit = net - buy
    margin = round((profit / buy) * 100, 1) if buy else 0
    if margin >= 18:
        return {"profit": profit, "margin": margin, "rec": "✅ ارزش دارد", "good": True}
    elif margin >= 6:
        return {"profit": profit, "margin": margin, "rec": "⚠️ سود متوسط", "good": False}
    else:
        return {"profit": profit, "margin": margin, "rec": "❌ پیشنهاد نمی‌شود", "good": False}

# سایدبار
with st.sidebar:
    st.header("دسته‌بندی")
    cat = st.selectbox("انتخاب کن", list(CATEGORIES.keys()))
    if st.button("🔄 رفرش", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption(datetime.now().strftime("%Y-%m-%d %H:%M"))
    st.warning("اگر داده‌ای نیامد، سرور خارج از ایران است.")

# جستجو
st.subheader("جستجوی دستی")
query = st.text_input("نام کالا", placeholder="مثلاً هدفون بلوتوثی")
if query:
    with st.spinner("در حال جمع‌آوری قیمت..."):
        torob = search_torob(query)
        dk = search_digikala(query)
    if torob and dk:
        ct = min(torob, key=lambda x: x["price"])
        cd = min(dk, key=lambda x: x["price"])
        res = calc_profit(ct["price"], cd["price"])
        c1, c2, c3 = st.columns(3)
        c1.metric("ترب", f"{ct['price']:,} تومان")
        c2.metric("دیجی‌کالا", f"{cd['price']:,} تومان")
        if res:
            c3.metric("سود", f"{res['profit']:,}", f"{res['margin']}%")
            st.success(res["rec"]) if res["good"] else st.warning(res["rec"])
    else:
        st.error("دسترسی به دیجی‌کالا/ترب از این سرور ممکن نشد. اپ را روی کامپیوتر خودت در تهران اجرا کن.")

st.divider()
st.subheader(f"ارزان‌ترین‌های {cat}")

for q in CATEGORIES[cat]:
    with st.expander(q, expanded=True):
        t = search_torob(q)
        d = search_digikala(q)
        if t and d:
            ct = min(t, key=lambda x: x["price"])
            cd = min(d, key=lambda x: x["price"])
            res = calc_profit(ct["price"], cd["price"])
            col1, col2 = st.columns(2)
            col1.write(f"**ترب:** {ct['price']:,} تومان")
            col2.write(f"**دیجی‌کالا:** {cd['price']:,} تومان")
            if res:
                if res["good"]:
                    st.success(f"{res['rec']} — سود {res['margin']}%")
                else:
                    st.info(f"{res['rec']} — {res['margin']}%")
            st.link_button("ترب", ct["url"])
            st.link_button("دیجی‌کالا", cd["url"])
        else:
            st.warning("داده در دسترس نیست (محدودیت سرور خارج از ایران)")

st.caption("کارمزد تقریبی ۱۵٪ + هزینه بسته‌بندی در محاسبه سود لحاظ شده است. همیشه قیمت را دستی چک کنید.")
