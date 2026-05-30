import streamlit as st
import requests
import json
import re
import io
from urllib.parse import quote
from datetime import datetime

st.set_page_config(
    page_title="全球上市公司文件下载工具",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .main-header { font-size: 2rem; font-weight: bold; color: #1f2937; margin-bottom: 0.5rem; }
    .sub-header { font-size: 1rem; color: #6b7280; margin-bottom: 2rem; }
    .company-card { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px 16px; margin: 4px 0; }
    .info-box { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px; padding: 12px 16px; margin: 8px 0; font-size: 0.9rem; color: #1e40af; }
    .warning-box { background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; padding: 12px 16px; margin: 8px 0; font-size: 0.9rem; color: #92400e; }
    .success-box { background: #f0fdf4; border: 1px solid #86efac; border-radius: 8px; padding: 12px 16px; margin: 8px 0; font-size: 0.9rem; color: #166534; }
    .filing-row { border-bottom: 1px solid #e5e7eb; padding: 8px 0; }
</style>
""", unsafe_allow_html=True)

SEC_HEADERS = {"User-Agent": "StockResearchTool research@example.com", "Accept": "application/json"}

# ─── 公司数据库 ──────────────────────────────────────────────────────────────

HK_COMPANIES = [
    {"name": "腾讯控股 Tencent", "ticker": "0700", "market": "HK", "exchange": "港交所"},
    {"name": "阿里巴巴 Alibaba", "ticker": "9988", "market": "HK", "exchange": "港交所"},
    {"name": "美团 Meituan", "ticker": "3690", "market": "HK", "exchange": "港交所"},
    {"name": "小米集团 Xiaomi", "ticker": "1810", "market": "HK", "exchange": "港交所"},
    {"name": "京东集团 JD.com", "ticker": "9618", "market": "HK", "exchange": "港交所"},
    {"name": "百度集团 Baidu", "ticker": "9888", "market": "HK", "exchange": "港交所"},
    {"name": "网易 NetEase", "ticker": "9999", "market": "HK", "exchange": "港交所"},
    {"name": "汇丰控股 HSBC", "ticker": "0005", "market": "HK", "exchange": "港交所"},
    {"name": "友邦保险 AIA Group", "ticker": "1299", "market": "HK", "exchange": "港交所"},
    {"name": "香港交易所 HKEX", "ticker": "0388", "market": "HK", "exchange": "港交所"},
    {"name": "中国建设银行 CCB", "ticker": "0939", "market": "HK", "exchange": "港交所"},
    {"name": "中国工商银行 ICBC", "ticker": "1398", "market": "HK", "exchange": "港交所"},
    {"name": "中国平安 Ping An", "ticker": "2318", "market": "HK", "exchange": "港交所"},
    {"name": "快手 Kuaishou", "ticker": "1024", "market": "HK", "exchange": "港交所"},
    {"name": "比亚迪股份 BYD", "ticker": "1211", "market": "HK", "exchange": "港交所"},
    {"name": "联想集团 Lenovo", "ticker": "0992", "market": "HK", "exchange": "港交所"},
    {"name": "中芯国际 SMIC", "ticker": "0981", "market": "HK", "exchange": "港交所"},
    {"name": "李宁 Li Ning", "ticker": "2331", "market": "HK", "exchange": "港交所"},
    {"name": "蔚来汽车 NIO", "ticker": "9866", "market": "HK", "exchange": "港交所"},
    {"name": "理想汽车 Li Auto", "ticker": "2015", "market": "HK", "exchange": "港交所"},
    {"name": "小鹏汽车 Xpeng", "ticker": "9868", "market": "HK", "exchange": "港交所"},
]

ASIA_COMPANIES = [
    {"name": "台積電 TSMC", "name_en": "Taiwan Semiconductor Manufacturing", "ticker": "2330", "us_ticker": "TSM", "market": "TW", "exchange": "台灣證交所", "sec_cik": "0001046179", "ir_url": "https://investor.tsmc.com/english/annual-reports"},
    {"name": "聯發科 MediaTek", "name_en": "MediaTek", "ticker": "2454", "us_ticker": None, "market": "TW", "exchange": "台灣證交所", "sec_cik": None, "ir_url": "https://ir.mediatek.com/en-US/financials/annual-reports"},
    {"name": "鴻海精密 Foxconn", "name_en": "Hon Hai Precision", "ticker": "2317", "us_ticker": None, "market": "TW", "exchange": "台灣證交所", "sec_cik": None, "ir_url": "https://ir.foxconn.com/en-US/financials/annual-reports"},
    {"name": "聯華電子 UMC", "name_en": "United Microelectronics", "ticker": "2303", "us_ticker": "UMC", "market": "TW", "exchange": "台灣證交所", "sec_cik": "0001016958", "ir_url": "https://www.umc.com/en/IR/IR_main.aspx"},
    {"name": "三星電子 Samsung Electronics", "name_en": "Samsung Electronics", "ticker": "005930", "us_ticker": None, "market": "KR", "exchange": "韓交所 KRX", "sec_cik": "0001046257", "ir_url": "https://www.samsung.com/global/ir/reports/annual-report/"},
    {"name": "SK海力士 SK Hynix", "name_en": "SK Hynix", "ticker": "000660", "us_ticker": None, "market": "KR", "exchange": "韓交所 KRX", "sec_cik": None, "ir_url": "https://www.skhynix.com/en/investors/"},
    {"name": "現代汽車 Hyundai", "name_en": "Hyundai Motor", "ticker": "005380", "us_ticker": None, "market": "KR", "exchange": "韓交所 KRX", "sec_cik": None, "ir_url": "https://www.hyundai.com/worldwide/en/investors/"},
    {"name": "豐田汽車 Toyota", "name_en": "Toyota Motor", "ticker": "7203", "us_ticker": "TM", "market": "JP", "exchange": "東京証交所", "sec_cik": "0000898293", "ir_url": "https://global.toyota/en/ir/library/annual/"},
    {"name": "索尼 Sony", "name_en": "Sony Group", "ticker": "6758", "us_ticker": "SONY", "market": "JP", "exchange": "東京証交所", "sec_cik": "0000313838", "ir_url": "https://www.sony.com/en/SonyInfo/IR/library/annual.html"},
    {"name": "軟銀集團 SoftBank", "name_en": "SoftBank Group", "ticker": "9984", "us_ticker": None, "market": "JP", "exchange": "東京証交所", "sec_cik": None, "ir_url": "https://group.softbank/en/ir/presentations"},
    {"name": "任天堂 Nintendo", "name_en": "Nintendo", "ticker": "7974", "us_ticker": None, "market": "JP", "exchange": "東京証交所", "sec_cik": None, "ir_url": "https://www.nintendo.co.jp/ir/en/report/index.html"},
]

EU_COMPANIES = [
    {"name": "英飞凌 Infineon", "name_en": "Infineon Technologies", "ticker": "IFX", "market": "DE", "exchange": "法兰克福交易所", "ir_url": "https://www.infineon.com/cms/en/about-infineon/investor/publications/annual-report/", "pdf_pattern": "https://www.infineon.com/dgdl/Infineon-Annual_Report_{year}-AnnualReport-v01_00-EN.pdf"},
    {"name": "SAP", "name_en": "SAP SE", "ticker": "SAP", "market": "DE", "exchange": "法兰克福交易所", "ir_url": "https://www.sap.com/investors/en/reports.html", "pdf_pattern": None},
    {"name": "西门子 Siemens", "name_en": "Siemens AG", "ticker": "SIE", "market": "DE", "exchange": "法兰克福交易所", "ir_url": "https://www.siemens.com/global/en/company/investor-relations/reports-and-presentations.html", "pdf_pattern": None},
    {"name": "宝马 BMW", "name_en": "BMW AG", "ticker": "BMW", "market": "DE", "exchange": "法兰克福交易所", "ir_url": "https://www.bmwgroup.com/en/investor-relations/reports.html", "pdf_pattern": None},
    {"name": "大众汽车 Volkswagen", "name_en": "Volkswagen AG", "ticker": "VOW3", "market": "DE", "exchange": "法兰克福交易所", "ir_url": "https://annualreport.volkswagen-group.com/", "pdf_pattern": None},
    {"name": "阿斯麦 ASML", "name_en": "ASML Holding", "ticker": "ASML", "market": "NL", "exchange": "阿姆斯特丹交易所", "ir_url": "https://www.asml.com/en/investors/annual-report", "pdf_pattern": None},
    {"name": "诺华 Novartis", "name_en": "Novartis AG", "ticker": "NOVN", "market": "CH", "exchange": "瑞士交易所", "ir_url": "https://www.novartis.com/investors/reports-and-presentations", "pdf_pattern": None},
    {"name": "罗氏 Roche", "name_en": "Roche Holding", "ticker": "ROG", "market": "CH", "exchange": "瑞士交易所", "ir_url": "https://www.roche.com/investors/reports", "pdf_pattern": None},
    {"name": "雀巢 Nestlé", "name_en": "Nestlé S.A.", "ticker": "NESN", "market": "CH", "exchange": "瑞士交易所", "ir_url": "https://www.nestle.com/investors/publications", "pdf_pattern": None},
    {"name": "路威酩轩 LVMH", "name_en": "LVMH Moët Hennessy", "ticker": "MC", "market": "FR", "exchange": "巴黎交易所", "ir_url": "https://www.lvmh.com/investors/publications-and-regulated-information/annual-reports/", "pdf_pattern": None},
    {"name": "空客 Airbus", "name_en": "Airbus SE", "ticker": "AIR", "market": "FR", "exchange": "巴黎交易所", "ir_url": "https://www.airbus.com/en/investors/financial-results-and-annual-reports", "pdf_pattern": None},
    {"name": "英国石油 BP", "name_en": "BP plc", "ticker": "BP", "market": "UK", "exchange": "伦敦交易所", "ir_url": "https://www.bp.com/en/global/corporate/investors/results-and-presentations.html", "pdf_pattern": None},
    {"name": "意法半导体 STMicro", "name_en": "STMicroelectronics", "ticker": "STM", "market": "EU", "exchange": "欧洲交易所", "ir_url": "https://www.st.com/content/st_com/en/investor-relations/financial-results-reporting.html", "pdf_pattern": None},
]

# ─── 搜索函数 ─────────────────────────────────────────────────────────────────

def search_sec_companies(query: str) -> list:
    results = []
    try:
        ticker_url = "https://www.sec.gov/files/company_tickers.json"
        r = requests.get(ticker_url, headers=SEC_HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json()
            query_lower = query.lower()
            for _, company in data.items():
                name = company.get("title", "").lower()
                ticker = company.get("ticker", "").lower()
                if query_lower in name or query_lower in ticker:
                    results.append({
                        "name": company.get("title", ""),
                        "ticker": company.get("ticker", ""),
                        "cik": str(company.get("cik_str", "")).zfill(10),
                        "market": "US",
                        "exchange": "NYSE/NASDAQ",
                        "us_ticker": company.get("ticker", ""),
                        "ir_url": None,
                        "pdf_pattern": None,
                    })
                    if len(results) >= 12:
                        break
    except Exception:
        pass
    return results


def search_local_db(query: str) -> list:
    results = []
    q = query.lower()
    for c in HK_COMPANIES:
        if q in c["name"].lower() or q in c["ticker"]:
            results.append({**c, "cik": None, "us_ticker": None, "ir_url": None, "pdf_pattern": None})
    for c in ASIA_COMPANIES:
        if q in c["name"].lower() or q in c["name_en"].lower() or q in c["ticker"].lower() or (c.get("us_ticker") and q in c["us_ticker"].lower()):
            results.append({**c, "cik": c.get("sec_cik")})
    for c in EU_COMPANIES:
        if q in c["name"].lower() or q in c["name_en"].lower() or q in c["ticker"].lower():
            results.append({**c, "cik": None, "us_ticker": None})
    return results


def search_all(query: str) -> list:
    local = search_local_db(query)
    us = search_sec_companies(query)
    # Deduplicate by ticker
    seen = {c["ticker"] for c in local}
    for c in us:
        if c["ticker"] not in seen:
            local.append(c)
            seen.add(c["ticker"])
    return local[:20]

# ─── 文件获取函数 ──────────────────────────────────────────────────────────────

def get_sec_filings(cik: str, form_types: list, year_filter: int = None, quarter_filter: int = None) -> list:
    filings = []
    try:
        cik_padded = str(int(cik)).zfill(10)
        url = f"https://data.sec.gov/submissions/CIK{cik_padded}.json"
        r = requests.get(url, headers=SEC_HEADERS, timeout=15)
        if r.status_code != 200:
            return filings
        data = r.json()
        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        dates = recent.get("filingDate", [])
        accessions = recent.get("accessionNumber", [])
        primary_docs = recent.get("primaryDocument", [])

        for i, form in enumerate(forms):
            if form not in form_types:
                continue
            date_str = dates[i] if i < len(dates) else ""
            # Year/quarter filter
            if date_str and year_filter:
                try:
                    filing_year = int(date_str[:4])
                    filing_month = int(date_str[5:7])
                    if filing_year != year_filter:
                        # For annual: allow ±1 year (companies file after FY end)
                        if form in ["10-K", "20-F"] and abs(filing_year - year_filter) > 1:
                            continue
                        elif form not in ["10-K", "20-F"]:
                            continue
                    if quarter_filter and form in ["10-Q"]:
                        # Q1 filed ~May, Q2~Aug, Q3~Nov
                        q_map = {1: [4, 5, 6], 2: [7, 8, 9], 3: [10, 11, 12], 4: [1, 2, 3]}
                        if filing_month not in q_map.get(quarter_filter, []):
                            continue
                except Exception:
                    pass

            acc_raw = accessions[i] if i < len(accessions) else ""
            acc_no_dash = acc_raw.replace("-", "")
            doc = primary_docs[i] if i < len(primary_docs) else ""
            cik_int = int(cik)
            file_url = f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_no_dash}/{doc}"
            index_url = f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_no_dash}/"

            filings.append({
                "form": form,
                "date": date_str,
                "url": file_url,
                "index_url": index_url,
                "source": "SEC EDGAR",
                "direct": True,
            })
            if len(filings) >= 30:
                break
    except Exception as e:
        st.error(f"SEC EDGAR 获取失败: {e}")
    return filings


def get_hkex_filings(ticker: str, doc_types: list, year_filter: int = None) -> list:
    """Query HKEX filing API for annual/quarterly reports"""
    filings = []
    # HKEX type code mapping
    type_map = {
        "annual": ("ANNUAL_RPT", "年度报告"),
        "quarterly": ("INTERIM_RPT", "中期报告"),
        "ipo": ("PROSPECTUS", "招股书"),
    }

    stock_code = ticker.lstrip("0") if ticker.isdigit() else ticker

    for doc_key, (hkex_type, label) in type_map.items():
        if doc_key not in doc_types:
            continue
        try:
            # Try the HKEX filing handler API
            url = f"https://www1.hkexnews.hk/app/handler/filingHandler.ashx?lang=E&stock={stock_code}&type={hkex_type}&size=10"
            r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                items = data.get("data", []) if isinstance(data, dict) else []
                for item in items:
                    file_link = item.get("file_link", "")
                    date_str = item.get("date_time", "")[:10]
                    if year_filter and date_str and str(year_filter) not in date_str:
                        continue
                    if file_link:
                        full_url = f"https://www1.hkexnews.hk{file_link}" if file_link.startswith("/") else file_link
                        filings.append({
                            "form": label,
                            "date": date_str,
                            "url": full_url,
                            "index_url": full_url,
                            "source": "港交所 HKEX",
                            "direct": True,
                        })
        except Exception:
            pass

        # Fallback: HKEX news search API
        if not filings:
            try:
                year_from = f"{year_filter}0101" if year_filter else "20200101"
                year_to = f"{year_filter}1231" if year_filter else datetime.now().strftime("%Y%m%d")
                search_url = (
                    f"https://www1.hkexnews.hk/search/titleSearchServlet.do?"
                    f"sortDir=0&sortByField=FM_PUBLISH_DATE&category=0&market=SEHK&"
                    f"searchType=1&documentType=-1&t1code=40000&t2Gcode=-2&t2code=-2&"
                    f"stockId={stock_code}&from={year_from}&to={year_to}&MB-Daterange=0&title="
                )
                r2 = requests.get(search_url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                if r2.status_code == 200 and "filePath" in r2.text:
                    # Parse JSON response
                    resp_data = r2.json() if r2.headers.get("content-type", "").startswith("application/json") else {}
                    for item in resp_data.get("results", []):
                        fp = item.get("filePath", "")
                        if fp:
                            filings.append({
                                "form": label,
                                "date": item.get("publishDate", "")[:10],
                                "url": f"https://www1.hkexnews.hk{fp}",
                                "index_url": f"https://www1.hkexnews.hk{fp}",
                                "source": "港交所 HKEX",
                                "direct": True,
                            })
            except Exception:
                pass

        # If still nothing, provide deep link
        if not filings:
            hkex_search = f"https://www.hkexnews.hk/APP/HKEXNEWS/edifsSearch.aspx?StockCode={ticker.zfill(5)}"
            filings.append({
                "form": f"{label} (搜索页面)",
                "date": str(year_filter) if year_filter else "最新",
                "url": hkex_search,
                "index_url": hkex_search,
                "source": "港交所披露易",
                "direct": False,
            })

    return filings


def get_tsmc_filings(doc_types: list, year_filter: int = None) -> list:
    """TSMC specific: try IR page PDF direct links + SEC 20-F"""
    filings = []
    year = year_filter or datetime.now().year - 1

    if "annual" in doc_types:
        # Try TSMC IR direct PDF
        pdf_url = f"https://investor.tsmc.com/sites/ir/annual-report/{year}/{year}-annual-report.pdf"
        filings.append({
            "form": f"年度报告 {year}",
            "date": str(year),
            "url": pdf_url,
            "index_url": "https://investor.tsmc.com/english/annual-reports",
            "source": "TSMC IR官网",
            "direct": True,
        })

    # SEC EDGAR 20-F (TSMC CIK: 0001046179)
    sec = get_sec_filings("0001046179", ["20-F"], year_filter=year_filter)
    filings.extend(sec)

    if "transcript" in doc_types:
        # EarningsCall.biz API for TSM
        quarters = [1, 2, 3, 4] if not (year_filter) else [1, 2, 3, 4]
        for q in quarters:
            try:
                ec_url = f"https://earningscall.biz/api/transcript?ticker=TSM&year={year}&quarter={q}"
                r = requests.get(ec_url, timeout=8)
                if r.status_code == 200 and r.text.strip():
                    filings.append({
                        "form": f"Earnings Call Transcript {year} Q{q}",
                        "date": f"{year}-Q{q}",
                        "url": ec_url,
                        "index_url": f"https://earningscall.biz/tsm",
                        "source": "EarningsCall.biz",
                        "direct": True,
                        "is_text": True,
                        "content": r.text[:200],
                    })
            except Exception:
                pass

    return filings


def get_earningscall_filings(us_ticker: str, year_filter: int = None, quarter_filter: int = None) -> list:
    """Fetch earnings call transcripts from earningscall.biz"""
    filings = []
    year = year_filter or datetime.now().year - 1
    quarters = [quarter_filter] if quarter_filter else [1, 2, 3, 4]

    for q in quarters:
        try:
            url = f"https://earningscall.biz/api/transcript?ticker={us_ticker}&year={year}&quarter={q}"
            r = requests.get(url, timeout=8)
            if r.status_code == 200 and len(r.text.strip()) > 100:
                filings.append({
                    "form": f"Earnings Call Transcript Q{q} {year}",
                    "date": f"{year}-Q{q}",
                    "url": url,
                    "index_url": f"https://earningscall.biz/{us_ticker.lower()}",
                    "source": "EarningsCall.biz",
                    "direct": True,
                    "is_text": True,
                    "content": r.text[:500],
                })
        except Exception:
            pass

    return filings


def get_infineon_filings(doc_types: list, year_filter: int = None) -> list:
    """Infineon: direct PDF links from known URL pattern"""
    filings = []
    year = year_filter or datetime.now().year - 1

    if "annual" in doc_types:
        # Infineon FY ends Sep 30; try multiple year patterns
        for y in ([year] if year_filter else [year, year - 1]):
            pdf_url = f"https://www.infineon.com/dgdl/Infineon-Annual_Report_{y}-AnnualReport-v01_00-EN.pdf"
            try:
                head = requests.head(pdf_url, timeout=6, allow_redirects=True)
                if head.status_code == 200:
                    filings.append({
                        "form": f"年度报告 FY{y}",
                        "date": str(y),
                        "url": pdf_url,
                        "index_url": "https://www.infineon.com/cms/en/about-infineon/investor/publications/annual-report/",
                        "source": "Infineon官网",
                        "direct": True,
                    })
            except Exception:
                # Add anyway since the pattern is known
                filings.append({
                    "form": f"年度报告 FY{y}（尝试直链）",
                    "date": str(y),
                    "url": pdf_url,
                    "index_url": "https://www.infineon.com/cms/en/about-infineon/investor/publications/annual-report/",
                    "source": "Infineon官网",
                    "direct": True,
                })
    return filings


def get_all_filings(company: dict, doc_types: list, year_filter: int = None, quarter_filter: int = None) -> list:
    """Master function: intelligently pick sources based on company market"""
    market = company.get("market", "")
    ticker = company.get("ticker", "")
    cik = company.get("cik") or company.get("sec_cik")
    us_ticker = company.get("us_ticker")
    name = company.get("name", "")
    filings = []

    # SEC EDGAR form type mapping
    sec_forms = []
    if "annual" in doc_types:
        sec_forms.extend(["10-K", "20-F"])
    if "quarterly" in doc_types:
        sec_forms.extend(["10-Q"])
    if "ipo" in doc_types:
        sec_forms.extend(["S-1", "F-1", "424B4"])
    if "presentation" in doc_types:
        sec_forms.extend(["8-K"])
    if "proxy" in doc_types:
        sec_forms.extend(["DEF 14A"])

    # ── US companies ──
    if market == "US" and cik:
        filings.extend(get_sec_filings(cik, list(set(sec_forms)), year_filter, quarter_filter))
        if "transcript" in doc_types and us_ticker:
            filings.extend(get_earningscall_filings(us_ticker or ticker, year_filter, quarter_filter))

    # ── HK companies ──
    elif market == "HK":
        hk_types = []
        if "annual" in doc_types: hk_types.append("annual")
        if "quarterly" in doc_types: hk_types.append("quarterly")
        if "ipo" in doc_types: hk_types.append("ipo")
        filings.extend(get_hkex_filings(ticker, hk_types, year_filter))
        if "transcript" in doc_types and us_ticker:
            filings.extend(get_earningscall_filings(us_ticker, year_filter, quarter_filter))

    # ── TSMC specific ──
    elif market == "TW" and "2330" in ticker:
        filings.extend(get_tsmc_filings(doc_types, year_filter))

    # ── Other TW/KR/JP with SEC CIK ──
    elif market in ["TW", "KR", "JP"] and cik:
        filings.extend(get_sec_filings(cik, ["20-F", "6-K"], year_filter, quarter_filter))
        if "transcript" in doc_types and us_ticker:
            filings.extend(get_earningscall_filings(us_ticker, year_filter, quarter_filter))
        # Add direct IR link
        ir = company.get("ir_url")
        if ir:
            filings.append({
                "form": "IR官网（年报/季报）",
                "date": str(year_filter) if year_filter else "最新",
                "url": ir,
                "index_url": ir,
                "source": f"{name} IR官网",
                "direct": False,
            })

    # ── Infineon specific ──
    elif market == "DE" and ticker == "IFX":
        filings.extend(get_infineon_filings(doc_types, year_filter))

    # ── Other EU companies ──
    elif market in ["DE", "NL", "CH", "FR", "UK", "EU"]:
        ir = company.get("ir_url")
        if ir and "annual" in doc_types:
            filings.append({
                "form": "年度报告（IR官网）",
                "date": str(year_filter) if year_filter else "最新",
                "url": ir,
                "index_url": ir,
                "source": f"{name} IR官网",
                "direct": False,
            })
        # Try SEC EDGAR if CIK exists
        if cik and sec_forms:
            filings.extend(get_sec_filings(cik, sec_forms, year_filter, quarter_filter))

    return filings

# ─── UI: Main ─────────────────────────────────────────────────────────────────

st.markdown('<div class="main-header">📊 全球上市公司文件下载工具</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">支持美股、港股、A股、台股、韩股、日股及欧洲上市公司 | 智能多源获取年报、季报、招股书、Earnings Call等文件</div>', unsafe_allow_html=True)

# ─── 搜索 ─────────────────────────────────────────────────────────────────────

col1, col2 = st.columns([4, 1])
with col1:
    search_query = st.text_input(
        "搜索", placeholder="输入公司名称或代码：TSMC、台积电、2330、Apple、AAPL、Infineon、腾讯、0700...",
        label_visibility="collapsed"
    )
with col2:
    search_btn = st.button("🔍 搜索", use_container_width=True, type="primary")

FLAG_MAP = {"US": "🇺🇸", "HK": "🇭🇰", "TW": "🇹🇼", "KR": "🇰🇷", "JP": "🇯🇵",
            "DE": "🇩🇪", "FR": "🇫🇷", "UK": "🇬🇧", "NL": "🇳🇱", "CH": "🇨🇭", "EU": "🇪🇺"}

if search_query and (search_btn or True):
    with st.spinner("搜索中..."):
        results = search_all(search_query)

    if results:
        st.success(f"找到 {len(results)} 家公司")
        for i, company in enumerate(results[:15]):
            flag = FLAG_MAP.get(company["market"], "🌍")
            col_a, col_b = st.columns([6, 1])
            with col_a:
                st.markdown(f"""<div class="company-card">
                    {flag} <strong>{company['name']}</strong> &nbsp;&nbsp;
                    <code>{company['ticker']}</code> &nbsp;&nbsp;
                    <span style="color:#6b7280;font-size:0.85rem">{company.get('exchange','')}</span>
                </div>""", unsafe_allow_html=True)
            with col_b:
                if st.button("选择", key=f"sel_{i}", use_container_width=True):
                    st.session_state.selected_company = company
                    st.session_state.pop("filings_result", None)
    elif search_query:
        st.warning("未找到相关公司，请尝试英文名、证券代码或调整关键词")

# ─── 文件选择与获取 ───────────────────────────────────────────────────────────

if "selected_company" in st.session_state and st.session_state.selected_company:
    company = st.session_state.selected_company
    market = company.get("market", "")
    flag = FLAG_MAP.get(market, "🌍")

    st.markdown("---")
    st.markdown(f"## {flag} {company['name']} `{company['ticker']}`")
    st.markdown(f"**市场：** {company.get('exchange', market)}")

    st.markdown("### 📋 选择文件类型与报告期")

    col1, col2, col3 = st.columns(3)
    with col1:
        want_annual = st.checkbox("📄 年度报告", value=True, key="ck_annual")
        want_quarterly = st.checkbox("📊 季度/中期报告", key="ck_qtr")
        want_ipo = st.checkbox("📑 招股说明书", key="ck_ipo")
    with col2:
        want_transcript = st.checkbox("🎙️ Earnings Call Transcript", key="ck_trans")
        want_presentation = st.checkbox("📈 Earnings Presentation (8-K)", key="ck_pres")
        want_proxy = st.checkbox("📋 代理声明 (Proxy)", key="ck_proxy")
    with col3:
        pass

    # 报告期选择
    st.markdown("#### 📅 报告期")
    col_y, col_q = st.columns([2, 2])
    current_year = datetime.now().year
    with col_y:
        year_options = ["最新（不限年份）"] + [str(y) for y in range(current_year, 2018, -1)]
        year_sel = st.selectbox("年份", year_options, key="year_sel")
    with col_q:
        q_options = ["全年（不限季度）", "Q1（1月-3月）", "Q2（4月-6月）", "Q3（7月-9月）", "Q4（10月-12月）"]
        q_sel = st.selectbox("季度（适用于季报/Earnings Call）", q_options, key="q_sel")

    year_filter = None if year_sel == "最新（不限年份）" else int(year_sel)
    quarter_filter = None if q_sel == "全年（不限季度）" else int(q_sel[1])

    doc_types = []
    if want_annual: doc_types.append("annual")
    if want_quarterly: doc_types.append("quarterly")
    if want_ipo: doc_types.append("ipo")
    if want_transcript: doc_types.append("transcript")
    if want_presentation: doc_types.append("presentation")
    if want_proxy: doc_types.append("proxy")

    fetch_btn = st.button("🔍 获取文件列表", type="primary")

    if fetch_btn:
        if not doc_types:
            st.warning("请至少勾选一种文件类型")
        else:
            with st.spinner("正在从多个数据源获取文件..."):
                filings = get_all_filings(company, doc_types, year_filter, quarter_filter)
            st.session_state.filings_result = filings

    # Display results
    if "filings_result" in st.session_state:
        filings = st.session_state.filings_result

        if filings:
            st.markdown(f"### 📁 找到 {len(filings)} 个文件")
            source_groups = {}
            for f in filings:
                src = f.get("source", "其他")
                source_groups.setdefault(src, []).append(f)

            for src, items in source_groups.items():
                st.markdown(f"**来源：{src}**")
                for f in items:
                    is_direct = f.get("direct", False)
                    is_text = f.get("is_text", False)
                    icon = "📥" if is_direct else "🔗"
                    label = "直接下载/查看" if is_direct else "前往官方平台"

                    col_a, col_b, col_c = st.columns([4, 1, 1])
                    with col_a:
                        st.markdown(f"**{f['form']}** — {f['date']}")
                    with col_b:
                        st.markdown(f"[{icon} {label}]({f['url']})")
                    with col_c:
                        if f.get("index_url") != f.get("url"):
                            st.markdown(f"[📋 索引]({f['index_url']})")

                    # Show transcript preview
                    if is_text and f.get("content"):
                        with st.expander("预览文本内容"):
                            st.text(f["content"])

                    st.markdown('<hr style="margin:4px 0;border-color:#f0f0f0">', unsafe_allow_html=True)
        else:
            st.markdown("""<div class="warning-box">
            ⚠️ 未能自动获取到文件。可能原因：<br>
            • 该公司未在SEC EDGAR注册，或当前数据源暂时无法访问<br>
            • 所选年份/季度的文件尚未发布<br>
            </div>""", unsafe_allow_html=True)

            # Fallback: provide best direct links
            ir = company.get("ir_url")
            if ir:
                st.markdown(f"🔗 **公司IR官网（直接查找文件）:** [{company['name']} 投资者关系]({ir})")
            if market == "HK":
                st.markdown(f"🔗 **港交所披露易:** [搜索 {company['ticker']} 文件](https://www.hkexnews.hk/APP/HKEXNEWS/edifsSearch.aspx?StockCode={company['ticker'].zfill(5)})")
            if market in ["TW"]:
                st.markdown(f"🔗 **台灣MOPS:** [公开信息观测站](https://mops.twse.com.tw/mops/web/t05st09_1?co_id={company['ticker']})")
            if market in ["KR"]:
                st.markdown(f"🔗 **韩国DART:** [电子披露系统](https://dart.fss.or.kr/)")
            st.markdown(f"🔗 **Google直接搜索:** [搜索 {company['name']} annual report PDF](https://www.google.com/search?q={quote(company['name'])}+annual+report+{year_filter or ''}+PDF+filetype:pdf)")

# ─── PDF 表格提取 ──────────────────────────────────────────────────────────────

st.markdown("---")
st.markdown("## 📊 PDF 表格提取 → Excel")

st.markdown("""<div class="info-box">
📥 上传从以上链接下载的PDF文件，自动提取所有表格并导出为带格式的Excel文件（每个表格一个Sheet）<br>
⚠️ 仅支持文字版PDF（非扫描版）
</div>""", unsafe_allow_html=True)

uploaded_files = st.file_uploader("上传PDF文件（可多个）", type=["pdf"], accept_multiple_files=True)

if uploaded_files:
    with st.expander("⚙️ 可选：Claude AI 智能命名表格"):
        api_key = st.text_input("Anthropic API Key（可选）", type="password", placeholder="sk-ant-...")

    if st.button("🔄 提取表格并生成Excel", type="primary"):
        import pdfplumber
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        for uploaded_file in uploaded_files:
            st.markdown(f"**处理：** {uploaded_file.name}")
            try:
                pdf_bytes = uploaded_file.read()
                tables_found = []

                with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                    prog = st.progress(0)
                    total = len(pdf.pages)
                    for page_num, page in enumerate(pdf.pages):
                        prog.progress((page_num + 1) / total)
                        for t_idx, table in enumerate(page.extract_tables() or []):
                            if table and len(table) > 1:
                                tables_found.append({"page": page_num + 1, "index": t_idx + 1, "data": table})

                if not tables_found:
                    st.warning(f"⚠️ {uploaded_file.name} 中未检测到表格（可能是扫描版PDF）")
                    continue

                st.success(f"✅ 找到 {len(tables_found)} 个表格")
                output = io.BytesIO()
                wb = openpyxl.Workbook()
                wb.remove(wb.active)

                for t_info in tables_found:
                    table_data = t_info["data"]
                    page_n = t_info["page"]
                    t_idx = t_info["index"]

                    # Sheet name: AI or default
                    sheet_name = f"P{page_n}_{t_idx}"
                    if api_key and len(api_key) > 20:
                        try:
                            headers_preview = str(table_data[0][:5])
                            resp = requests.post(
                                "https://api.anthropic.com/v1/messages",
                                headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                                json={"model": "claude-haiku-4-5-20251001", "max_tokens": 30,
                                      "messages": [{"role": "user", "content": f"根据表格标题行给出简短名称（最多12字，无特殊符号）：{headers_preview}\n只输出名称"}]},
                                timeout=8
                            )
                            if resp.status_code == 200:
                                ai_name = re.sub(r'[\\/*?:\[\]\n\r]', '', resp.json()["content"][0]["text"].strip())[:12]
                                if ai_name:
                                    sheet_name = f"P{page_n}_{ai_name}"
                        except Exception:
                            pass
                    elif table_data and table_data[0] and table_data[0][0]:
                        first = re.sub(r'[\\/*?:\[\]\n]', '', str(table_data[0][0] or "").strip())[:10]
                        if first:
                            sheet_name = f"P{page_n}_{first}"

                    sheet_name = sheet_name[:31]
                    ws = wb.create_sheet(title=sheet_name)

                    for r_idx, row in enumerate(table_data):
                        for c_idx, val in enumerate(row):
                            cell = ws.cell(row=r_idx + 1, column=c_idx + 1, value=val)
                            if r_idx == 0:
                                cell.font = Font(bold=True)
                                cell.fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
                            cell.alignment = Alignment(wrap_text=True)

                    for col in ws.columns:
                        max_len = max((len(str(c.value or "")) for c in col), default=8)
                        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 50)

                wb.save(output)
                excel_name = uploaded_file.name.replace(".pdf", "_tables.xlsx")
                st.download_button(
                    label=f"⬇️ 下载 {excel_name}",
                    data=output.getvalue(),
                    file_name=excel_name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            except Exception as e:
                st.error(f"处理出错: {e}")

st.markdown("---")
st.markdown("""<div style="text-align:center;color:#9ca3af;font-size:0.85rem;padding:16px">
📊 全球上市公司文件下载工具 | 数据来源：SEC EDGAR · 港交所 · TSMC IR · Infineon · EarningsCall.biz<br>
本工具仅供学习研究使用，请遵守各数据来源的使用条款
</div>""", unsafe_allow_html=True)
