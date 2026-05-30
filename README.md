# 全球上市公司文件下载工具

一个基于 Streamlit 的网页工具，支持搜索全球上市公司并查找下载其公开文件。

## 功能

- 🔍 **全球公司搜索**：美股、港股、台股、韩股、日股、欧洲上市公司
- 📄 **多种文件类型**：年报、季报、招股书、Earnings Call Transcript、Earnings Presentation
- 📊 **PDF表格提取**：上传PDF，自动提取表格并导出为Excel文件
- 🤖 **AI智能命名**：可选接入Claude API对表格进行智能命名

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 部署到 Streamlit Community Cloud

1. 将此项目上传到 GitHub 仓库
2. 访问 [share.streamlit.io](https://share.streamlit.io)
3. 用 GitHub 账号登录
4. 选择仓库和 `app.py`，点击 Deploy

## 数据来源

- 美股：[SEC EDGAR](https://www.sec.gov/edgar/)
- 港股：[港交所披露易](https://www.hkexnews.hk/)
- 台股：[台湾证交所 MOPS](https://mops.twse.com.tw/)
- 欧洲/亚洲：公司IR官网 + SEC 20-F

## 局限性

- 非美股公司主要提供官方披露平台链接（无法直接下载）
- 扫描版PDF（图片PDF）暂不支持表格提取
- 港股/A股数据库为常见大公司，小公司需手动搜索
