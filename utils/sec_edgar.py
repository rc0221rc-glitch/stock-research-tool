"""SEC EDGAR utilities for fetching company filings"""
import requests
from urllib.parse import quote


HEADERS = {"User-Agent": "StockResearchTool admin@example.com"}


def search_companies(query: str, max_results: int = 10) -> list:
    """Search SEC EDGAR for companies by name or ticker"""
    results = []
    try:
        url = "https://www.sec.gov/files/company_tickers.json"
        r = requests.get(url, headers=HEADERS, timeout=10)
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
                    if len(results) >= max_results:
                        break
    except Exception:
        pass
    return results


def get_filings(cik: str, form_types: list, max_filings: int = 20) -> list:
    """Fetch filing list for a company from SEC EDGAR"""
    filings = []
    try:
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return filings

        data = r.json()
        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        dates = recent.get("filingDate", [])
        accessions = recent.get("accessionNumber", [])
        docs = recent.get("primaryDocument", [])

        for i, form in enumerate(forms):
            if form in form_types:
                acc = accessions[i].replace("-", "") if i < len(accessions) else ""
                acc_fmt = accessions[i] if i < len(accessions) else ""
                doc = docs[i] if i < len(docs) else ""
                date = dates[i] if i < len(dates) else ""
                cik_int = int(cik)

                filing_url = f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc}/{doc}"
                index_url = (
                    f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany"
                    f"&CIK={cik}&type={form}&dateb=&owner=include&count=40"
                )

                filings.append({
                    "form": form,
                    "date": date,
                    "url": filing_url,
                    "index_url": index_url,
                    "accession": acc_fmt,
                    "description": f"{form} - {date}"
                })
                if len(filings) >= max_filings:
                    break
    except Exception:
        pass
    return filings
