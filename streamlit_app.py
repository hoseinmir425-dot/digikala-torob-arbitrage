import streamlit as st
import requests
from datetime import datetime

st.set_page_config(page_title="آربیتراژ هوشمند", layout="wide", page_icon="🛒")

st.title("🛒 آربیتراژ هوشمند قیمت")
st.markdown("**مخصوص ساکنین تهران** — پیدا کردن خودکار ارزان‌ترین کالاها و پیشنهاد خرید/فروش")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
    "Accept-Language": "fa-IR,fa;q=0.9"
}

CATEGORIES = {
    "📱 موبایل": ["گوشی سامسونگ", "گوشی شیائومی", "گوشی آیفون", "گوشی هواوی"],
    "💻 لپ‌تاپ و کامپیوتر": ["لپ‌تاپ ایسوس", "لپ‌تاپ لنوو", "لپ‌تاپ اپل", "مانیتور"],
    "🎧 صوتی": ["هدفون بلوتوثی", "اسپیکر", "ایرپاد", "هدفون گیمینگ"],
    "🏠 لوازم خانگی": ["جاروبرقی", "اتو", "پنکه", "چای‌ساز"],
    "👟 پوشاک و کفش": ["کفش نایک", "کفش آدیداس", "کوله پشتی", "ساعت هوشمند"],
    "🎮 گیمینگ": ["دسته بازی", "کیبورد گیمینگ", "ماوس گیمینگ", "هدست گیمینگ"]
}

@st.cache_data(ttl=300)
def search_digikala(query):
    try:
        url = "https://api.digikala.com/v1/search/"
        params = {"q": query, "page": 1, "sort": "price_asc"}
        r = requests.get(url, headers=HEADERS, params=params, timeout=12)
        if r.status_code != 200:
            return []
        products = []
        for p in r.json().get("data", {}).get("products", [])[:5]:
            price = p.get("default_variant", {}).get("price", {}).get("selling_price", 0)
            if price > 0:
                products.append({
                    "title": p.get("title_fa", "بدون عنوان")[:70],
                    "price": price // 10,
                    "url": f"https://www.digikala.com/product/dkp-{p.get('id')}/"
                })
        return products
    except:
        return []

@st.cache_data(ttl=300)
def search_torob(query):
    try:
        url = "https://api.torob.com/v4/base-product/search/"
        r = requests.get(url, headers=HEADERS, params={"q": query, "page": 0}, timeout=12)
        if r.status_code != 200:
            return []
        products = []
        for item in r.json().get("results", [])[:6]:
            price = item.get("price", 0)
            if isinstance(price, str):
                price = int(price.replace(",", "").replace("٫", "")) if price else 0
            if price > 0:
                products.append({
                    "title": (item.get("name1") or item.get("name", "بدون عنوان"))[:70],
                    "price": int(price),
                    "url": item.get("web_client_absolute_url", "#")
                })
        return products
    except:
        return []

def calc_profit(buy, sell):
    if buy <= 0 or sell <= 0:
        return None
    net = sell * 0.85 - 40000
    profit = net - buy
    margin = (profit / buy) * 100 if buy else 0
    if margin >= 18:
        rec = "✅ ارزش خرید و فروش دارد"
    elif margin >= 7:
        rec = "⚠️ سود متوسط"
    else:
        rec = "❌ پیشنهاد نمی‌شود"
    return {"profit": int(profit), "margin": round(margin, 1), "rec": rec}

# سایدبار
with st.sidebar:
    st.header("دسته‌بندی‌ها")
    selected_cat = st.selectbox("انتخاب دسته", list(CATEGORIES.keys()))
    st.caption(f"آخرین بروزرسانی: {datetime.now().strftime('%H:%M')}")
    if st.button("🔄 رفرش همه", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# جستجوی دستی
st.subheader("جستجوی دستی")
manual_query = st.text_input("نام کالا را بنویس", placeholder="مثلاً هدفون سونی")
if manual_query:
    with st.spinner("در حال جستجو..."):
        t_res = search_torob(manual_query)
        d_res = search_digikala(manual_query)
    if t_res and d_res:
        cheapest_t = min(t_res, key=lambda x: x["price"])
        cheapest_d = min(d_res, key=lambda x: x["price"])
        res = calc_profit(cheapest_t["price"], cheapest_d["price"])
        c1, c2, c3 = st.columns(3)
        c1.metric("ارزان‌ترین ترب", f"{cheapest_t['price']:,} تومان")
        c2.metric("ارزان‌ترین دیجی‌کالا", f"{cheapest_d['price']:,} تومان")
        if res:
            c3.metric("سود تقریبی", f"{res['profit']:,}", f"{res['margin']}%")
            st.info(res["rec"])

st.divider()

# نمایش خودکار دسته‌ها
st.subheader(f"ارزان‌ترین‌های دسته {selected_cat}")

queries = CATEGORIES[selected_cat]
cols = st.columns(2)

for i, q in enumerate(queries):
    with cols[i % 2]:
        with st.container(border=True):
            st.markdown(f"**{q}**")
            t_items = search_torob(q)
            d_items = search_digikala(q)
            if t_items and d_items:
                ct = min(t_items, key=lambda x: x["price"])
                cd = min(d_items, key=lambda x: x["price"])
                res = calc_profit(ct["price"], cd["price"])
                st.write(f"ترب: {ct['price']:,} تومان")
                st.write(f"دیجی‌کالا: {cd['price']:,} تومان")
                if res:
                    st.success(f"{res['rec']} ({res['margin']}%)")
                st.link_button("ترب", ct["url"])
                st.link_button("دیجی‌کالا", cd["url"])
            else:
                st.warning("داده کافی نیست")

st.caption("⚠️ قیمت‌ها تقریبی هستند. قبل از خرید حتماً دستی چک کنید. کارمزد ۱۵٪ + هزینه بسته‌بندی در محاسبه سود لحاظ شده است.")
