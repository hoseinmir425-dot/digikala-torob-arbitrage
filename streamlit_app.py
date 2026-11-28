
import streamlit as st
import requests
import json
from datetime import datetime

st.set_page_config(page_title="آربیتراژ هوشمند", page_icon="🛒", layout="wide")

st.title("🛒 آربیتراژ هوشمند قیمت")
st.markdown("**مخصوص ساکنین تهران** | مقایسه قیمت دیجی‌کالا و ترب")

# پروکسی‌های Cloudflare که از خارج هم کار می‌کنند
DIGIKALA_MCP = "https://digikala-mcp.mmdju.workers.dev/mcp"
TOROB_MCP = "https://torob-mcp.mmdju3.workers.dev/mcp"

def call_mcp(url, tool_name, arguments):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments}
    }
    try:
        r = requests.post(
            url,
            headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
            json=payload,
            timeout=20
        )
        if r.status_code == 200:
            # پاسخ SSE است، متن JSON را استخراج کن
            text = r.text
            if "data: " in text:
                json_str = text.split("data: ", 1)[1].split("\n", 1)[0]
                data = json.loads(json_str)
                content = data.get("result", {}).get("content", [{}])[0].get("text", "{}")
                if content.startswith("{") or content.startswith("["):
                    return json.loads(content)
                return {"error": content}
        return {"error": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"error": str(e)}

@st.cache_data(ttl=300)
def search_digikala(query, limit=5):
    result = call_mcp(DIGIKALA_MCP, "search_digikala", {"query": query, "limit": limit})
    if "error" in result or "items" not in result:
        return []
    products = []
    for item in result.get("items", [])[:limit]:
        products.append({
            "title": item.get("title", "بدون عنوان")[:70],
            "price": item.get("price_toman", 0),
            "url": item.get("url", "#"),
            "image": item.get("image"),
            "source": "دیجی‌کالا"
        })
    return products

@st.cache_data(ttl=300)
def search_torob(query, limit=5):
    result = call_mcp(TOROB_MCP, "search_products", {"query": query, "limit": limit})
    if "error" in result or "products" not in result:
        return []
    products = []
    for item in result.get("products", [])[:limit]:
        products.append({
            "title": item.get("name_fa", item.get("name", "بدون عنوان"))[:70],
            "price": item.get("price_toman", 0),
            "url": item.get("url", "#"),
            "source": "ترب"
        })
    return products

def calc_profit(buy, sell):
    if buy <= 0 or sell <= 0:
        return None
    net = int(sell * 0.85 - 40000)
    profit = net - buy
    margin = round((profit / buy) * 100, 1) if buy else 0
    if margin >= 18:
        rec = "✅ ارزش خرید و فروش دارد"
    elif margin >= 7:
        rec = "⚠️ سود متوسط"
    else:
        rec = "❌ پیشنهاد نمی‌شود"
    return {"profit": profit, "margin": margin, "rec": rec}

# سایدبار
with st.sidebar:
    st.header("دسته‌بندی سریع")
    categories = ["هدفون بلوتوثی", "گوشی سامسونگ", "لپ‌تاپ ایسوس", "ساعت هوشمند", "جاروبرقی"]
    selected = st.selectbox("انتخاب کن", categories)
    if st.button("🔄 رفرش", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption(datetime.now().strftime("%H:%M:%S"))

# جستجو
st.subheader("جستجو")
query = st.text_input("نام کالا", value=selected, placeholder="مثلاً هدفون بلوتوثی")

if query:
    with st.spinner("در حال دریافت قیمت از پروکسی..."):
        dk_products = search_digikala(query)
        torob_products = search_torob(query)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🛍️ دیجی‌کالا")
        if dk_products:
            cheapest_dk = min(dk_products, key=lambda x: x["price"])
            st.metric("ارزان‌ترین", f"{cheapest_dk['price']:,} تومان")
            for p in dk_products:
                with st.container(border=True):
                    st.write(f"**{p['title']}**")
                    st.write(f"{p['price']:,} تومان")
                    if p.get("image"):
                        st.image(p["image"], width=120)
                    st.link_button("مشاهده", p["url"])
        else:
            st.warning("داده دیجی‌کالا نیامد")

    with col2:
        st.subheader("🍎 ترب")
        if torob_products:
            cheapest_t = min(torob_products, key=lambda x: x["price"])
            st.metric("ارزان‌ترین", f"{cheapest_t['price']:,} تومان")
            for p in torob_products:
                with st.container(border=True):
                    st.write(f"**{p['title']}**")
                    st.write(f"{p['price']:,} تومان")
                    st.link_button("مشاهده", p["url"])
        else:
            st.warning("داده ترب نیامد (ممکن است چالش ربات باشد)")

    # پیشنهاد
    if dk_products and torob_products:
        st.divider()
        st.subheader("💡 پیشنهاد آربیتراژ")
        ct = min(torob_products, key=lambda x: x["price"])
        cd = min(dk_products, key=lambda x: x["price"])
        res = calc_profit(ct["price"], cd["price"])
        if res:
            c1, c2, c3 = st.columns(3)
            c1.metric("خرید از ترب", f"{ct['price']:,}")
            c2.metric("فروش در دیجی‌کالا", f"{cd['price']:,}")
            c3.metric("سود تقریبی", f"{res['profit']:,}", f"{res['margin']}%")
            st.info(res["rec"])

st.caption("⚠️ قیمت‌ها از پروکسی عمومی گرفته می‌شود و ممکن است کمی تأخیر داشته باشد. همیشه دستی چک کنید.")
