import asyncio
from pathlib import Path
from fastapi.testclient import TestClient

from app.documents import DocumentRegistry
from app.main import app
from app.pdf_engine import PDFEngine


def make_usd_sample():
    parent_fields = {
        "Name": "ZOO Korea_Cherry Ford_2026-12-11",
        "Sum": 18175.00,
        "Sum (KRW)": 0,
        "Invoice Sent Date": "2026-12-11",
        "VAT 추가여부": False,
        "Client Code": ["CF-001"],
        "Client Add": ["Unit 2101A, 1033 West Yan An Rd, Changning Dist, Shanghai,\nPRC 200052, China"],
        "Payment Term (For the record)": "Net 30 Days",
        "note": "Please include the invoice number as payment reference when wiring funds.",
    }
    client_fields = {
        "Name": "Cherry Ford",
        "Address To": "Unit 2101A, 1033 West Yan An Rd, Changning Dist, Shanghai,\nPRC 200052, China",
        "Email To": "billing@cherryford.com",
    }
    child_records = [
        {
            "id": "rec01",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Auditions",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Auditions",
                "Job_Type": "Voice Audition",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8812",
                "Due Date": "2026-11-20",
                "Original/Licence": "Original",
                "PM": "박은영 Park",
                "Client_Rate": 75.00,
                "Runtime": 9,
                "Revenue": 675.00,
                "KRW Revenue": 0,
            },
        },
        {
            "id": "rec02",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Ayana",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Ayana",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8813",
                "Due Date": "2026-11-24",
                "Original/Licence": "Original",
                "PM": "박은영 Park",
                "Client_Rate": 1300.00,
                "Runtime": 1,
                "Revenue": 1300.00,
            },
        },
        {
            "id": "rec03",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Daisy",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Daisy",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8814",
                "Due Date": "2026-11-25",
                "PM": "박은영 Park",
                "Client_Rate": 1300.00,
                "Runtime": 1,
                "Revenue": 1300.00,
                "특이사항": "Includes final QC pick-up session",
            },
        },
        {
            "id": "rec04",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Ella",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Ella",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8815",
                "Due Date": "2026-11-26",
                "Client_Rate": 1000.00,
                "Runtime": 1,
                "Revenue": 1000.00,
            },
        },
        {
            "id": "rec05",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Kohl",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Kohl",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8818",
                "Due Date": "2026-11-28",
                "Client_Rate": 1600.00,
                "Runtime": 3,
                "Revenue": 4800.00,
            },
        },
        {
            "id": "rec06",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Nora",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Nora",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8819",
                "Due Date": "2026-11-29",
                "Client_Rate": 1300.00,
                "Runtime": 2,
                "Revenue": 2600.00,
            },
        },
        {
            "id": "rec07",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Rosa",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Rosa",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8820",
                "Due Date": "2026-12-01",
                "Client_Rate": 1300.00,
                "Runtime": 3,
                "Revenue": 3900.00,
            },
        },
        {
            "id": "rec08",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Julia",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Julia",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8816",
                "Due Date": "2026-11-27",
                "Client_Rate": 1300.00,
                "Runtime": 1,
                "Revenue": 1300.00,
            },
        },
        {
            "id": "rec09",
            "fields": {
                "Series_Episodic": "CH - Project C2 - Kate",
                "Series_Title (영화는 회사명+Feature)": "Project C2",
                "Episode (영화는 제목)": "Kate",
                "Job_Type": "Dubbing",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "Sarah Chen",
                "PO Number (For Invoice)": "PO-2026-8817",
                "Due Date": "2026-11-27",
                "Client_Rate": 1300.00,
                "Runtime": 1,
                "Revenue": 1300.00,
            },
        },
    ]
    return parent_fields, child_records, client_fields


def make_krw_sample():
    parent_fields = {
        "Name": "ZOO Korea_Plain Archive_2026-01-19",
        "Sum (KRW)": 4060000,
        "VAT 추가여부": True,
        "VAT": 406000,
        "Manual Sum (KRW)": 4466000,
        "Invoice Sent Date": "2026-01-19",
        "Client Code": ["PA-KR"],
        "Payment Term (For the record)": "말일 마감 익월 15일",
        "note": "부가가치세(VAT 10%) 별도 청구 건입니다. 세금계산서는 별도 발행됩니다.",
    }
    client_fields = {
        "Name": "Plain Archive (플레인아카이브)",
        "Address To": "서울특별시 마포구 월드컵북로 54길 17",
        "Email To": "finance@plainarchive.com",
    }
    child_records = [
        {
            "id": f"recK{i:02d}",
            "fields": {
                "Series_Episodic": f"PA - Classic Film Collection - Ep {i:02d}",
                "Series_Title (영화는 회사명+Feature)": "Classic Film Collection",
                "Episode (영화는 제목)": f"Feature #{i:02d} (Blu-ray Master)",
                "Job_Type": "Subtitling" if i % 2 else "QC & Conform",
                "Source Lang": "EN",
                "Target Lang": "KO",
                "Client Contact": "김담당",
                "PO Number (For Invoice)": f"PA-2026-{100 + i}",
                "Due Date": f"2026-01-{10 + i:02d}",
                "Original/Licence": "Licence",
                "Runtime": 116,
                "KRW Revenue": 580000,
            },
        }
        for i in range(1, 8)
    ]
    return parent_fields, child_records, client_fields


def test_transform_and_endpoints():
    # 1. Registry check
    types = DocumentRegistry.list_types()
    assert "invoice-krw" in types, f"invoice-krw missing from {types}"
    assert "invoice-usd" in types, f"invoice-usd missing from {types}"

    # 2. USD transform
    usd_gen = DocumentRegistry.get("invoice-usd")
    p_usd, items_usd, c_usd = make_usd_sample()
    usd_data = usd_gen.transform_fields(p_usd, items_usd, c_usd, "recfuVddkcrHjQmC6")
    assert usd_data["currency_code"] == "USD"
    assert len(usd_data["items"]) == 9
    assert usd_data["summary"]["subtotal_formatted"] == "$18,175.00"
    assert usd_data["summary"]["total_formatted"] == "$18,175.00"
    assert usd_data["summary"]["show_vat"] is False
    assert usd_gen.get_output_filename(usd_data, "recfuVddkcrHjQmC6") == "ZOO_Korea_Cherry_Ford_2026-12-11_USD.pdf"

    # 3. KRW transform (with VAT)
    krw_gen = DocumentRegistry.get("invoice-krw")
    p_krw, items_krw, c_krw = make_krw_sample()
    krw_data = krw_gen.transform_fields(p_krw, items_krw, c_krw, "recP61u36Ux96LGey")
    assert krw_data["currency_code"] == "KRW"
    assert len(krw_data["items"]) == 7
    assert krw_data["summary"]["subtotal_formatted"] == "₩4,060,000"
    assert krw_data["summary"]["vat_formatted"] == "₩406,000"
    assert krw_data["summary"]["total_formatted"] == "₩4,466,000"
    assert krw_data["summary"]["show_vat"] is True
    assert krw_gen.get_output_filename(krw_data, "recP61u36Ux96LGey") == "ZOO_Korea_Plain_Archive_2026-01-19_KRW.pdf"

    # 4. API health check
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    supported = res.json()["supported_documents"]
    assert "invoice-krw" in supported
    assert "invoice-usd" in supported
    print("✅ Transform & API tests passed!")
    return usd_data, krw_data


async def render_previews(usd_data, krw_data):
    engine = PDFEngine(storage_dir="storage")
    usd_pdf = await engine.generate_pdf(
        template_subpath="invoice",
        template_filename="template.html",
        css_filename="style.css",
        data=usd_data,
        output_filename="preview_invoice_usd.pdf",
        screenshot_filename="preview_invoice_usd.png",
    )
    krw_pdf = await engine.generate_pdf(
        template_subpath="invoice",
        template_filename="template.html",
        css_filename="style.css",
        data=krw_data,
        output_filename="preview_invoice_krw.pdf",
        screenshot_filename="preview_invoice_krw.png",
    )
    assert Path(usd_pdf).exists()
    assert Path(krw_pdf).exists()
    print(f"✅ Rendered previews:\n  - {usd_pdf}\n  - {krw_pdf}")


if __name__ == "__main__":
    usd_data, krw_data = test_transform_and_endpoints()
    asyncio.run(render_previews(usd_data, krw_data))
