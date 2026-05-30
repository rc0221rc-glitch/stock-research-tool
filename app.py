import streamlit as st
import requests
import json
import re
import io
import zipfile
from urllib.parse import quote
import time

# Page config
st.set_page_config(
    page_title="全球上市公司文件下载工具",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        color: #1f2937;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    .company-card {
        background: #f9fafb;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 4px 0;
        cursor: pointer;
    }
    .filing-item {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 6px;
        padding: 10px 14px;
        margin: 4px 0;
    }
    .market-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .stButton button {
        border-radius: 6px;
    }
    .info-box {
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
        font-size: 0.9rem;
        color: #1e40af;
    }
    .warning-box {
        background: #fffbeb;
        border: 1px solid #fde68a;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
        font-size: 0.9rem;
        color: #92400e;
    }
</style>
""", unsafe_allow_html=True)

# ─── Helper Functions ────────────────────────────────────────────────────────

def search_sec_companies(query: str) -> list:
    """Search US companies via SEC EDGAR"""
    results = []
    try:
        url = f"https://efts.sec.gov/LATEST/search-index?q=%22{quote(query)}%22&dateRange=custom&startdt=2020-01-01&forms=10-K"
        headers = {"User-Agent": "StockResearchTool admin@example.com"}
        # Use company search endpoint instead
        url2 = f"https://efts.sec.gov/LATEST/search-index?q={quote(query)}&forms=10-K"

        # Try the company tickers endpoint
        ticker_url = "https://www.sec.gov/files/company_tickers.json"
        r = requests.get(ticker_url, headers=headers, timeout=10)
        if r.status_code == 200:
            data = r.json()
            query_lower = query.lower()
            for key, company in data.items():
                name = company.get("title", "").lower()
                ticker = company.get("ticker", "").lower()
                if query_lower in name or query_lower in ticker:
                    results.append({
                        "name": company.get("title", ""),
                        "ticker": company.get("ticker", ""),
                        "cik": str(company.get("cik_str", "")).zfill(10),
                        "market": "US",
                        "exchange": "NYSE/NASDAQ"
                    })
                    if len(results) >= 10:
                        break
    except Exception as e:
        pass
    return results


def search_hk_companies(query: str) -> list:
    """Search HK companies"""
    results = []
    # Common HK companies database (top companies)
    hk_companies = [
        {"name": "腾讯控股", "name_en": "Tencent Holdings", "ticker": "0700", "market": "HK"},
        {"name": "阿里巴巴", "name_en": "Alibaba Group", "ticker": "9988", "market": "HK"},
        {"name": "美团", "name_en": "Meituan", "ticker": "3690", "market": "HK"},
        {"name": "小米集团", "name_en": "Xiaomi", "ticker": "1810", "market": "HK"},
        {"name": "京东集团", "name_en": "JD.com", "ticker": "9618", "market": "HK"},
        {"name": "百度集团", "name_en": "Baidu", "ticker": "9888", "market": "HK"},
        {"name": "网易", "name_en": "NetEase", "ticker": "9999", "market": "HK"},
        {"name": "汇丰控股", "name_en": "HSBC Holdings", "ticker": "0005", "market": "HK"},
        {"name": "友邦保险", "name_en": "AIA Group", "ticker": "1299", "market": "HK"},
        {"name": "香港交易所", "name_en": "HKEX", "ticker": "0388", "market": "HK"},
        {"name": "中国建设银行", "name_en": "CCB", "ticker": "0939", "market": "HK"},
        {"name": "中国工商银行", "name_en": "ICBC", "ticker": "1398", "market": "HK"},
        {"name": "中国平安", "name_en": "Ping An Insurance", "ticker": "2318", "market": "HK"},
        {"name": "快手", "name_en": "Kuaishou", "ticker": "1024", "market": "HK"},
        {"name": "比亚迪股份", "name_en": "BYD Company", "ticker": "1211", "market": "HK"},
        {"name": "联想集团", "name_en": "Lenovo Group", "ticker": "0992", "market": "HK"},
        {"name": "中芯国际", "name_en": "SMIC", "ticker": "0981", "market": "HK"},
        {"name": "李宁", "name_en": "Li Ning", "ticker": "2331", "market": "HK"},
        {"name": "新东方教育", "name_en": "New Oriental", "ticker": "9901", "market": "HK"},
        {"name": "瑞幸咖啡", "name_en": "Luckin Coffee", "ticker": "0000", "market": "HK"},
    ]
    query_lower = query.lower()
    for c in hk_companies:
        if (query_lower in c["name"].lower() or
            query_lower in c["name_en"].lower() or
            query_lower in c["ticker"]):
            results.append({
                "name": f"{c['name']} ({c['name_en']})",
                "ticker": c["ticker"],
                "cik": None,
                "market": "HK",
                "exchange": "HKEX"
            })
    return results


def search_asia_companies(query: str) -> list:
    """Search other Asian companies (TW, KR, JP)"""
    asia_companies = [
        {"name": "台積電 TSMC", "name_en": "Taiwan Semiconductor Manufacturing", "ticker": "2330", "market": "TW"},
        {"name": "聯發科 MediaTek", "name_en": "MediaTek", "ticker": "2454", "market": "TW"},
        {"name": "鴻海精密 Foxconn", "name_en": "Hon Hai Precision", "ticker": "2317", "market": "TW"},
        {"name": "聯華電子 UMC", "name_en": "United Microelectronics", "ticker": "2303", "market": "TW"},
        {"name": "三星電子 Samsung", "name_en": "Samsung Electronics", "ticker": "005930", "market": "KR"},
        {"name": "SK海力士 SK Hynix", "name_en": "SK Hynix", "ticker": "000660", "market": "KR"},
        {"name": "現代汽車 Hyundai", "name_en": "Hyundai Motor", "ticker": "005380", "market": "KR"},
        {"name": "豐田汽車 Toyota", "name_en": "Toyota Motor", "ticker": "7203", "market": "JP"},
        {"name": "索尼 Sony", "name_en": "Sony Group", "ticker": "6758", "market": "JP"},
        {"name": "軟銀集團 SoftBank", "name_en": "SoftBank Group", "ticker": "9984", "market": "JP"},
        {"name": "任天堂 Nintendo", "name_en": "Nintendo", "ticker": "7974", "market": "JP"},
        {"name": "本田汽車 Honda", "name_en": "Honda Motor", "ticker": "7267", "market": "JP"},
    ]
    query_lower = query.lower()
    results = []
    for c in asia_companies:
        if (query_lower in c["name"].lower() or
            query_lower in c["name_en"].lower() or
            query_lower in c["ticker"].lower()):
            market_names = {"TW": "台灣證交所", "KR": "韓交所", "JP": "東京証交所"}
            results.append({
                "name": c["name"],
                "ticker": c["ticker"],
                "cik": None,
                "market": c["market"],
                "exchange": market_names.get(c["market"], c["market"])
            })
    return results


def search_eu_companies(query: str) -> list:
    """Search European companies"""
    eu_companies = [
        {"name": "英飞凌 Infineon", "name_en": "Infineon Technologies", "ticker": "IFX", "market": "DE"},
        {"name": "SAP", "name_en": "SAP SE", "ticker": "SAP", "market": "DE"},
        {"name": "西门子 Siemens", "name_en": "Siemens AG", "ticker": "SIE", "market": "DE"},
        {"name": "宝马 BMW", "name_en": "BMW AG", "ticker": "BMW", "market": "DE"},
        {"name": "大众汽车 Volkswagen", "name_en": "Volkswagen AG", "ticker": "VOW3", "market": "DE"},
        {"name": "阿斯麦 ASML", "name_en": "ASML Holding", "ticker": "ASML", "market": "NL"},
        {"name": "菲利普斯 Philips", "name_en": "Philips N.V.", "ticker": "PHIA", "market": "NL"},
        {"name": "诺华 Novartis", "name_en": "Novartis AG", "ticker": "NOVN", "market": "CH"},
        {"name": "罗氏 Roche", "name_en": "Roche Holding", "ticker": "ROG", "market": "CH"},
        {"name": "奈飞 Nestlé", "name_en": "Nestlé S.A.", "ticker": "NESN", "market": "CH"},
        {"name": "路威酩轩 LVMH", "name_en": "LVMH Moët Hennessy", "ticker": "MC", "market": "FR"},
        {"name": "空客 Airbus", "name_en": "Airbus SE", "ticker": "AIR", "market": "FR"},
        {"name": "英国石油 BP", "name_en": "BP plc", "ticker": "BP", "market": "UK"},
        {"name": "汇丰 HSBC", "name_en": "HSBC Holdings", "ticker": "HSBA", "market": "UK"},
        {"name": "ARM Holdings", "name_en": "ARM Holdings", "ticker": "ARM", "market": "UK"},
        {"name": "意法半导体 STMicro", "name_en": "STMicroelectronics", "ticker": "STM", "market": "EU"},
    ]
    query_lower = query.lower()
    results = []
    for c in eu_companies:
        if (query_lower in c["name"].lower() or
            query_lower in c["name_en"].lower() or
            query_lower in c["ticker"].lower()):
            exchange_names = {
                "DE": "法兰克福交易所", "NL": "阿姆斯特丹交易所",
                "CH": "瑞士交易所", "FR": "巴黎交易所",
                "UK": "伦敦交易所", "EU": "欧洲交易所"
            }
            results.append({
                "name": c["name"],
                "ticker": c["ticker"],
                "cik": None,
                "market": c["market"],
                "exchange": exchange_names.get(c["market"], c["market"])
            })
    return results


def get_sec_filings(cik: str, form_types: list) -> list:
    """Get SEC filings for a company"""
    filings = []
    try:
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        headers = {"User-Agent": "StockResearchTool admin@example.com"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            return filings
        data = r.json()

        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        dates = recent.get("filingDate", [])
        accessions = recent.get("accessionNumber", [])
        descriptions = recent.get("primaryDocument", [])

        for i, form in enumerate(forms):
            if form in form_types:
                acc = accessions[i].replace("-", "") if i < len(accessions) else ""
                acc_formatted = accessions[i] if i < len(accessions) else ""
                doc = descriptions[i] if i < len(descriptions) else ""
                date = dates[i] if i < len(dates) else ""

                filing_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/{doc}"
                index_url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type={form}&dateb=&owner=include&count=40"

                filings.append({
                    "form": form,
                    "date": date,
                    "url": filing_url,
                    "index_url": index_url,
                    "accession": acc_formatted,
                    "description": f"{form} - {date}"
                })
                if len(filings) >= 20:
                    break
    except Exception as e:
        st.error(f"获取 SEC 文件失败: {e}")
    return filings


def get_hkex_url(ticker: str) -> dict:
    """Get HKEX disclosure links"""
    stock_code = ticker.lstrip("0").zfill(5) if ticker.isdigit() else ticker
    return {
        "annual_report": f"https://www.hkexnews.hk/listedco/listconews/mainboard/{stock_code}/",
        "search": f"https://www.hkexnews.hk/APP/HKEXNEWS/edifsSearch.aspx?StockCode={ticker}",
        "ir": f"https://www.hkexnews.hk/listedco/listconews/mainboard/{stock_code}/"
    }


def get_ir_links(company: dict) -> list:
    """Generate IR links based on market"""
    links = []
    market = company.get("market", "")
    ticker = company.get("ticker", "")
    name = company.get("name", "")

    if market == "HK":
        urls = get_hkex_url(ticker)
        links.append({"label": "港交所披露易 (年报/季报/公告)", "url": urls["search"], "type": "portal"})
        links.append({"label": "港交所官方搜索", "url": f"https://www.hkexnews.hk/APP/HKEXNEWS/edifsSearch.aspx?StockCode={ticker}", "type": "portal"})
    elif market == "TW":
        links.append({"label": "台灣证交所公开信息", "url": f"https://mops.twse.com.tw/mops/web/t05st09_1?co_id={ticker}", "type": "portal"})
        links.append({"label": "EDGAR国际文件", "url": f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={quote(name)}&CIK=&type=20-F&dateb=&owner=include&count=40&search_text=", "type": "portal"})
    elif market in ["KR", "JP"]:
        links.append({"label": "公司IR页面 (Google搜索)", "url": f"https://www.google.com/search?q={quote(name)}+investor+relations+annual+report", "type": "search"})
        links.append({"label": "SEC 20-F文件 (外国私人发行人)", "url": f"https://efts.sec.gov/LATEST/search-index?q={quote(name)}&forms=20-F", "type": "sec"})
    elif market in ["DE", "NL", "CH", "FR", "UK", "EU"]:
        links.append({"label": "公司IR页面 (Google搜索)", "url": f"https://www.google.com/search?q={quote(name)}+investor+relations+annual+report+PDF", "type": "search"})
        links.append({"label": "SEC 20-F文件", "url": f"https://efts.sec.gov/LATEST/search-index?q={quote(name)}&forms=20-F", "type": "sec"})
    elif market in ["CN", "A股"]:
        links.append({"label": "巨潮资讯 (A股官方披露)", "url": f"http://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search&keywords={quote(name)}", "type": "portal"})
        links.append({"label": "上交所/深交所披露", "url": f"http://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search&keywords={quote(ticker)}", "type": "portal"})
    return links


# ─── Main App ─────────────────────────────────────────────────────────────────

st.markdown('<div class="main-header">📊 全球上市公司文件下载工具</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">支持美股、港股、A股、台股、韩股、日股及欧洲上市公司 | 查找并下载年报、季报、招股书、Earnings Call等文件</div>', unsafe_allow_html=True)

# ─── Search Section ───────────────────────────────────────────────────────────

col1, col2 = st.columns([3, 1])
with col1:
    search_query = st.text_input(
        "🔍 搜索公司",
        placeholder="输入公司名称或证券代码，例如：TSMC、台积电、2330、Apple、AAPL、Infineon...",
        label_visibility="collapsed"
    )
with col2:
    search_btn = st.button("搜索", use_container_width=True, type="primary")

# Market filter
markets = st.multiselect(
    "市场筛选（可多选，不选则搜索全部）",
    ["美股 (US)", "港股 (HK)", "台股 (TW)", "韩股 (KR)", "日股 (JP)", "欧洲 (EU/DE/UK/FR)"],
    default=[],
    label_visibility="visible"
)

if search_query and (search_btn or len(search_query) >= 2):
    selected_markets = []
    if not markets:
        selected_markets = ["US", "HK", "TW", "KR", "JP", "EU"]
    else:
        for m in markets:
            if "US" in m: selected_markets.append("US")
            if "HK" in m: selected_markets.append("HK")
            if "TW" in m: selected_markets.append("TW")
            if "KR" in m: selected_markets.append("KR")
            if "JP" in m: selected_markets.append("JP")
            if any(x in m for x in ["EU", "DE", "UK", "FR"]): selected_markets.extend(["DE", "NL", "CH", "FR", "UK", "EU"])

    with st.spinner("正在搜索..."):
        all_results = []

        if "US" in selected_markets:
            us_results = search_sec_companies(search_query)
            all_results.extend(us_results)

        if "HK" in selected_markets:
            hk_results = search_hk_companies(search_query)
            all_results.extend(hk_results)

        if any(m in selected_markets for m in ["TW", "KR", "JP"]):
            asia_results = search_asia_companies(search_query)
            all_results.extend([r for r in asia_results if r["market"] in selected_markets])

        if any(m in selected_markets for m in ["DE", "NL", "CH", "FR", "UK", "EU"]):
            eu_results = search_eu_companies(search_query)
            all_results.extend(eu_results)

    if all_results:
        st.success(f"找到 {len(all_results)} 家相关公司")

        # Display results
        st.markdown("### 选择公司")

        market_colors = {
            "US": "🇺🇸", "HK": "🇭🇰", "TW": "🇹🇼", "KR": "🇰🇷",
            "JP": "🇯🇵", "DE": "🇩🇪", "FR": "🇫🇷", "UK": "🇬🇧",
            "NL": "🇳🇱", "CH": "🇨🇭", "EU": "🇪🇺"
        }

        # Store results in session state
        if "search_results" not in st.session_state:
            st.session_state.search_results = []
        st.session_state.search_results = all_results

        selected_company = None
        for i, company in enumerate(all_results[:15]):
            flag = market_colors.get(company["market"], "🌍")
            col_a, col_b = st.columns([5, 1])
            with col_a:
                st.markdown(f"""
                <div class="company-card">
                    {flag} <strong>{company['name']}</strong>
                    &nbsp;&nbsp;<code>{company['ticker']}</code>
                    &nbsp;&nbsp;<span style="color:#6b7280; font-size:0.85rem">{company['exchange']}</span>
                </div>
                """, unsafe_allow_html=True)
            with col_b:
                if st.button("选择", key=f"select_{i}", use_container_width=True):
                    st.session_state.selected_company = company
    else:
        st.warning("未找到相关公司。请尝试：\n- 用英文名搜索（如 Apple、Samsung）\n- 用证券代码搜索（如 AAPL、0700）\n- 检查拼写是否正确")

# ─── Filing Selection ─────────────────────────────────────────────────────────

if "selected_company" in st.session_state and st.session_state.selected_company:
    company = st.session_state.selected_company
    market = company.get("market", "")

    st.markdown("---")
    flag = {"US": "🇺🇸", "HK": "🇭🇰", "TW": "🇹🇼", "KR": "🇰🇷", "JP": "🇯🇵"}.get(market, "🌍")
    st.markdown(f"## {flag} {company['name']} `{company['ticker']}`")
    st.markdown(f"**市场：** {company['exchange']} | **代码：** {company['ticker']}")

    st.markdown("### 📋 选择要查找的文件类型")

    col1, col2, col3 = st.columns(3)
    with col1:
        want_annual = st.checkbox("📄 年度报告 (Annual Report)", value=True)
        want_quarterly = st.checkbox("📊 季度报告 (Quarterly Report)")
    with col2:
        want_ipo = st.checkbox("📑 招股说明书 (IPO Prospectus)")
        want_transcript = st.checkbox("🎙️ Earnings Call Transcript")
    with col3:
        want_presentation = st.checkbox("📈 Earnings Call Presentation")
        want_proxy = st.checkbox("📋 代理声明 (Proxy Statement)")

    fetch_btn = st.button("🔍 获取文件列表", type="primary", use_container_width=False)

    if fetch_btn:
        with st.spinner("正在获取文件列表..."):

            # For US companies with CIK
            if market == "US" and company.get("cik"):
                cik = company["cik"]
                form_map = []
                if want_annual: form_map.extend(["10-K", "20-F"])
                if want_quarterly: form_map.extend(["10-Q"])
                if want_ipo: form_map.extend(["S-1", "F-1", "424B4"])
                if want_transcript: form_map.extend(["8-K"])  # Earnings calls often in 8-K
                if want_presentation: form_map.extend(["8-K"])
                if want_proxy: form_map.extend(["DEF 14A", "DEFA14A"])

                filings = get_sec_filings(cik, list(set(form_map)))

                if filings:
                    st.markdown("### 📁 找到的 SEC 文件")
                    st.markdown('<div class="info-box">💡 点击链接直接下载或在线查看文件（来源：SEC EDGAR官方数据库）</div>', unsafe_allow_html=True)

                    form_labels = {
                        "10-K": "📄 年度报告", "20-F": "📄 年度报告(外国发行人)",
                        "10-Q": "📊 季度报告", "S-1": "📑 招股说明书",
                        "F-1": "📑 招股说明书(外国)", "424B4": "📑 最终招股书",
                        "8-K": "📋 8-K(含Earnings Call)", "DEF 14A": "📋 代理声明",
                        "DEFA14A": "📋 代理声明(附件)"
                    }

                    for filing in filings[:15]:
                        form = filing["form"]
                        label = form_labels.get(form, f"📄 {form}")
                        col_a, col_b, col_c = st.columns([3, 1, 1])
                        with col_a:
                            st.markdown(f"**{label}** — {filing['date']}")
                        with col_b:
                            st.markdown(f"[📥 查看文件]({filing['url']})")
                        with col_c:
                            st.markdown(f"[📋 查看索引]({filing['index_url']})")
                        st.markdown("---")
                else:
                    st.warning("未找到相关文件，请尝试直接访问 SEC EDGAR")
                    sec_url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=&dateb=&owner=include&count=40"
                    st.markdown(f"[🔗 访问 SEC EDGAR 公司页面]({sec_url})")

            # For non-US companies: provide portal links
            else:
                ir_links = get_ir_links(company)

                st.markdown("### 🔗 文件查找链接")
                st.markdown('<div class="warning-box">⚠️ 由于跨境访问限制，非美股公司的文件需通过官方平台下载。以下链接将带您前往相应的官方披露平台。</div>', unsafe_allow_html=True)

                for link in ir_links:
                    st.markdown(f"🔗 [{link['label']}]({link['url']})")

                # Additional resources
                st.markdown("### 其他资源")
                col1, col2 = st.columns(2)
                with col1:
                    if want_transcript:
                        st.markdown(f"🎙️ **Earnings Call Transcript:**")
                        st.markdown(f"- [Seeking Alpha - {company['name']}](https://seekingalpha.com/symbol/{company['ticker']}/earnings/transcripts)")
                        st.markdown(f"- [The Motley Fool Transcripts](https://www.fool.com/search/#q={quote(company['name'])}+transcript&p=1)")
                        st.markdown(f"- [Earningscall.biz](https://earningscall.biz/)")
                with col2:
                    if want_presentation:
                        st.markdown(f"📈 **Earnings Presentation:**")
                        st.markdown(f"- [公司 IR 页面](https://www.google.com/search?q={quote(company['name'])}+investor+relations+presentation+PDF)")

# ─── Table Extraction Section ─────────────────────────────────────────────────

st.markdown("---")
st.markdown("## 📊 PDF 表格提取 → Excel")
st.markdown("上传从以上链接下载的PDF文件，自动提取其中的表格并导出为Excel")

st.markdown('<div class="info-box">💡 <strong>支持功能：</strong>提取文字版PDF中的表格 → 导出为.xlsx文件<br>⚠️ <strong>不支持：</strong>扫描版PDF（图片PDF）暂不支持，请确保PDF是文字可选中的版本</div>', unsafe_allow_html=True)

uploaded_files = st.file_uploader(
    "上传PDF文件（可多个）",
    type=["pdf"],
    accept_multiple_files=True,
    label_visibility="visible"
)

if uploaded_files:
    # Optional: Claude API key for intelligent naming
    with st.expander("⚙️ 高级设置：使用 Claude AI 智能命名表格（可选）"):
        api_key = st.text_input(
            "Anthropic API Key（可选，用于AI智能命名）",
            type="password",
            placeholder="sk-ant-...",
            help="如果提供 Claude API Key，系统将自动根据表格内容智能命名。否则使用默认命名规则。"
        )

    if st.button("🔄 提取表格并生成Excel", type="primary"):
        import pdfplumber

        all_excel_files = []

        for uploaded_file in uploaded_files:
            st.markdown(f"**处理文件：** {uploaded_file.name}")

            try:
                pdf_bytes = uploaded_file.read()
                tables_found = []

                with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                    progress = st.progress(0)
                    total_pages = len(pdf.pages)

                    for page_num, page in enumerate(pdf.pages):
                        progress.progress((page_num + 1) / total_pages)
                        tables = page.extract_tables()
                        for t_idx, table in enumerate(tables):
                            if table and len(table) > 1:
                                tables_found.append({
                                    "page": page_num + 1,
                                    "index": t_idx + 1,
                                    "data": table
                                })

                if tables_found:
                    st.success(f"✅ 找到 {len(tables_found)} 个表格")

                    # Create Excel with multiple sheets
                    output = io.BytesIO()

                    try:
                        import openpyxl
                        from openpyxl.styles import Font, PatternFill, Alignment

                        wb = openpyxl.Workbook()
                        wb.remove(wb.active)  # Remove default sheet

                        for t_info in tables_found:
                            table_data = t_info["data"]
                            page_n = t_info["page"]
                            t_idx = t_info["index"]

                            # Generate sheet name
                            if api_key and len(api_key) > 10:
                                try:
                                    # Use Claude API to name the table
                                    headers_preview = str(table_data[0][:5]) if table_data else ""
                                    resp = requests.post(
                                        "https://api.anthropic.com/v1/messages",
                                        headers={
                                            "x-api-key": api_key,
                                            "anthropic-version": "2023-06-01",
                                            "content-type": "application/json"
                                        },
                                        json={
                                            "model": "claude-haiku-4-5-20251001",
                                            "max_tokens": 50,
                                            "messages": [{
                                                "role": "user",
                                                "content": f"根据这个表格的标题行，给出一个简短的中文或英文名称（最多15个字符，不含特殊符号）：{headers_preview}\n只输出名称，不要解释。"
                                            }]
                                        },
                                        timeout=10
                                    )
                                    if resp.status_code == 200:
                                        ai_name = resp.json()["content"][0]["text"].strip()[:15]
                                        # Clean sheet name
                                        ai_name = re.sub(r'[\\/*?:\[\]]', '', ai_name)
                                        sheet_name = f"P{page_n}_{ai_name}" if ai_name else f"表格_P{page_n}_{t_idx}"
                                    else:
                                        sheet_name = f"表格_第{page_n}页_{t_idx}"
                                except:
                                    sheet_name = f"表格_第{page_n}页_{t_idx}"
                            else:
                                # Default naming based on content
                                if table_data and table_data[0]:
                                    first_cell = str(table_data[0][0] or "").strip()[:10]
                                    first_cell = re.sub(r'[\\/*?:\[\]\n]', '', first_cell)
                                    sheet_name = f"P{page_n}_{first_cell}" if first_cell else f"表格_P{page_n}_{t_idx}"
                                else:
                                    sheet_name = f"表格_P{page_n}_{t_idx}"

                            # Ensure unique sheet names
                            if len(sheet_name) > 31:
                                sheet_name = sheet_name[:31]

                            ws = wb.create_sheet(title=sheet_name)

                            # Add header row styling
                            for r_idx, row in enumerate(table_data):
                                for c_idx, cell_val in enumerate(row):
                                    cell = ws.cell(row=r_idx + 1, column=c_idx + 1)
                                    cell.value = cell_val
                                    if r_idx == 0:
                                        cell.font = Font(bold=True)
                                        cell.fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
                                    cell.alignment = Alignment(wrap_text=True)

                            # Auto-fit columns
                            for col in ws.columns:
                                max_len = max((len(str(c.value or "")) for c in col), default=0)
                                ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 50)

                        wb.save(output)

                        # Generate filename
                        base_name = uploaded_file.name.replace(".pdf", "")
                        excel_filename = f"{base_name}_tables.xlsx"

                        st.download_button(
                            label=f"⬇️ 下载 Excel: {excel_filename}",
                            data=output.getvalue(),
                            file_name=excel_filename,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )

                    except ImportError:
                        st.error("缺少 openpyxl 库，请联系管理员")

                else:
                    st.warning(f"⚠️ 在 {uploaded_file.name} 中未检测到表格，可能是扫描版PDF")

            except Exception as e:
                st.error(f"处理文件时出错: {str(e)}")

# ─── Footer ───────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#9ca3af; font-size:0.85rem; padding:16px">
    📊 全球上市公司文件下载工具 | 数据来源：SEC EDGAR、港交所、各官方披露平台 <br>
    本工具仅供学习研究使用，请遵守各数据来源的使用条款
</div>
""", unsafe_allow_html=True)
