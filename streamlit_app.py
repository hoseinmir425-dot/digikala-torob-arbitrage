import streamlit as st
import requests
from datetime import datetime

st.set_page_config(page_title="آربیتراژ قیمت", layout="wide", page_icon="🛒")

st.title("🛒 مقایسه قیمت دیجی‌کالا و ترب")
st.markdown("**مخصوص ساکنین تهران** — پیدا کردن ارزان‌ترین قیمت و پیشنهاد آربیتراژ")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
    "Accept-Language": "fa-IR,fa;q=0.9"
}

@st.cache_data(ttl=180)
def search_digikala(query):
    try:
        url = "https://api.digikala.com/v1/search/"
        params = {"q": query, "page": 1, "sort": "price_asc"}
        r = requests.get(url, headers=HEADERS, params=params, timeout=15)
        if r.status_code != 200:
            return [{"error": f"خطا از دیجی‌کالا ({r.status_code})"}]
        data = r.json()
        products = []
        for p in data.get("data", {}).get("products", [])[:8]:
            price = p.get("default_variant", {}).get("price", {}).get("selling_price", 0)
            if price > 0:
                products.append({
                    "title": p.get("title_fa", "بدون عنوان"),
                    "price": price // 10,
                    "url": f"https://www.digikala.com/product/dkp-{p.get('id')}/"
                })
        return products or [{"error": "نتیجه‌ای پیدا نشد"}]
    except Exception as e:
        return [{"error": str(e)}]

@st.cache_data(ttl=180)
def search_torob(query):
    try:
        url = "https://api.torob.com/v4/base-product/search/"
        r = requests.get(url, headers=HEADERS, params={"q": query, "page": 0}, timeout=15)
        if r.status_code != 200:
            return [{"error": f"خطا از ترب ({r.status_code})"}]
        products = []
        for item in r.json().get("results", [])[:10]:
            price = item.get("price", 0)
            if isinstance(price, str):
                price = int(price.replace(",", "").replace("٫", "")) if price else 0
            if price > 0:
                products.append({
                    "title": item.get("name1") or item.get("name", "بدون عنوان"),
                    "price": int(price),
                    "url": item.get("web_client_absolute_url", "#")
                })
        return products or [{"error": "نتیجه‌ای پیدا نشد"}]
    except Exception as e:
        return [{"error": str(e)}]

def calc_profit(buy, sell):
    if buy <= 0 or sell <= 0:
        return None
    fee = 0.15
    extra = 45000
    net = sell * (1 - fee) - extra
    profit = net - buy
    margin = (profit / buy) * 100
    rec = "✅ ارزش دارد" if margin >= 15 else ("⚠️ سود کم" if margin >= 5 else "❌ پیشنهاد نمی‌شود")
    return {"profit": int(profit), "margin": round(margin, 1), "rec": rec}

query = st.text_input("نام کالا", placeholder="مثلاً هدفون بلوتوثی")
if st.button("جستجو / رفرش", type="primary") or query:
    if query.strip():
        with st.spinner("در حال جستجو..."):
            torob = search_torob(query)
            dk = search_digikala(query)
        
        st.success(f"نتایج برای: {query}")
        
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("ترب")
            valid_t = [p for p in torob if "error" not in p]
            if valid_t:
                cheapest_t = min(valid_t, key=lambda x: x["price"])
                st.metric("ارزان‌ترین", f"{cheapest_t['price']:,} تومان")
                for p in sorted(valid_t, key=lambda x: x["price"]):
                    st.write(f"**{p['title'][:60]}** — {p['price']:,} تومان")
                    st.link_button("مشاهده", p["url"])
            else:
                st.error(torob[0].get("error", "خطا"))
        
        with col2:
            st.subheader("دیجی‌کالا")
            valid_d = [p for p in dk if "error" not in p]
            if valid_d:
                cheapest_d = min(valid_d, key=lambda x: x["price"])
                st.metric("ارزان‌ترین", f"{cheapest_d['price']:,} تومان")
                for p in sorted(valid_d, key=lambda x: x["price"]):
                    st.write(f"**{p['title'][:60]}** — {p['price']:,} تومان")
                    st.link_button("مشاهده", p["url"])
            else:
                st.error(dk[0].get("error", "خطا"))
        
        if valid_t and valid_d:
            st.divider()
            st.subheader("پیشنهاد آربیتراژ")
            res = calc_profit(cheapest_t["price"], cheapest_d["price"])
            if res:
                st.metric("سود تقریبی", f"{res['profit']:,} تومان", f"{res['margin']}%")
                st.info(res["rec"])
                st.caption("کارمزد تقریبی ۱۵٪ + هزینه بسته‌بندی در نظر گرفته شده است.")
