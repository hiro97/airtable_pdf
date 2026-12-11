import logging
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from pyairtable import Api

from app.config import settings
from app.documents.base import BaseDocumentGenerator
from app.documents.registry import register_document

logger = logging.getLogger(__name__)

INVOICE_BASE_ID = "appdFs3GVIMiLxkNP"
INVOICE_TABLE_ID = "tblK83R9uaQX5ug6K"
INVOICE_ITEMS_TABLE_ID = "tblOQJZiwjSCBdPG0"
CLIENT_INFO_TABLE_ID = "tbl36xzdxGL9GOsdE"
ATTACHMENT_FIELD = "Invoice File"

KST = timezone(timedelta(hours=9))

ISSUER_INFO = {
    "name": "ZOO Digital Korea",
    "address": "Rm# 309, 424 Yangcheon-ro, Gangseo-gu,\nSeoul, Republic of Korea",
    "biz_no": "395-86-00988",
    "email": "Jonghyun.oh@zoodigital.com",
}

BANK_INFO = {
    "bank_name": "Kookmin Bank",
    "holder": "ZOO Korea",
    "account_no": "069137-04-018196",
    "swift_code": "CZNBKRSE",
    "phone": "+82-1588-9999",
}


class BaseInvoiceGenerator(BaseDocumentGenerator):
    """Shared generator for ZOO Digital Korea Client Invoices (KRW / USD)."""

    currency_code: str = "USD"
    currency_display: str = "USD ($)"

    def __init__(self):
        self.template_subpath = "invoice"
        self.template_name = "template.html"
        self.css_name = "style.css"

        if settings.AIRTABLE_API_KEY:
            self.api = Api(settings.AIRTABLE_API_KEY)
            self.invoice_table = self.api.table(INVOICE_BASE_ID, INVOICE_TABLE_ID)
            self.items_table = self.api.table(INVOICE_BASE_ID, INVOICE_ITEMS_TABLE_ID)
            self.client_table = self.api.table(INVOICE_BASE_ID, CLIENT_INFO_TABLE_ID)
        else:
            self.api = None
            self.invoice_table = None
            self.items_table = None
            self.client_table = None

    def _extract_text(self, val: Any) -> str:
        if val is None:
            return ""
        if isinstance(val, list):
            parts = [str(v).strip() for v in val if v is not None and str(v).strip()]
            return ", ".join(parts)
        return str(val).strip()

    def _extract_first_text(self, val: Any) -> str:
        if val is None:
            return ""
        if isinstance(val, list):
            for v in val:
                if v is not None and str(v).strip():
                    return str(v).strip()
            return ""
        return str(val).strip()

    def _extract_float(self, val: Any) -> Optional[float]:
        if val is None or val == "":
            return None
        if isinstance(val, list):
            val = val[0] if val else None
            if val is None or val == "":
                return None
        if isinstance(val, bool):
            return None
        if isinstance(val, (int, float)):
            return float(val)
        cleaned = re.sub(r"[^0-9.-]", "", str(val))
        if not cleaned or cleaned in {"-", ".", "-."}:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None

    def _format_date(self, val: Any) -> str:
        text = self._extract_first_text(val)
        if not text:
            return ""
        match = re.search(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})", text)
        if match:
            return f"{int(match.group(1)):04d}-{int(match.group(2)):02d}-{int(match.group(3)):02d}"
        return text

    def _format_currency(self, amount: Optional[float]) -> str:
        if amount is None:
            return ""
        if self.currency_code == "KRW":
            val = int(round(amount))
            return f"₩{val:,}"
        return f"${amount:,.2f}"

    def _format_runtime(self, runtime: Optional[float]) -> str:
        if runtime is None:
            return "-"
        if float(runtime).is_integer():
            return str(int(runtime))
        return f"{runtime:g}"

    def fetch_data(self, record_id: str) -> Dict[str, Any]:
        if not self.invoice_table:
            raise ValueError("Airtable client is not configured. Check AIRTABLE_API_KEY.")

        parent_record = self.invoice_table.get(record_id)
        fields = parent_record.get("fields", {})

        # Fetch linked Client Info record
        client_fields: Dict[str, Any] = {}
        client_links = fields.get("Client NAME") or []
        if isinstance(client_links, list) and client_links and self.client_table:
            first_client_id = str(client_links[0])
            if first_client_id.startswith("rec"):
                try:
                    client_fields = self.client_table.get(first_client_id).get("fields", {})
                except Exception as e:
                    logger.warning(f"Failed to fetch linked Client Info {first_client_id}: {e}")

        # Fetch linked Invoice Original Data records in parallel
        child_table_id = (
            self._extract_first_text(fields.get("Invoice Original Data Table_Id"))
            or INVOICE_ITEMS_TABLE_ID
        )
        child_table = self.api.table(INVOICE_BASE_ID, child_table_id) if self.api else self.items_table

        item_ids = fields.get("Invoice Original Data") or []
        if not isinstance(item_ids, list):
            item_ids = [item_ids] if item_ids else []

        child_records: List[Dict[str, Any]] = []
        if child_table and item_ids:
            def _fetch_item(i_id: str) -> Optional[Dict[str, Any]]:
                try:
                    return child_table.get(i_id)
                except Exception as e:
                    logger.error(f"Error fetching Invoice Original Data record {i_id}: {e}")
                    return None

            with ThreadPoolExecutor(max_workers=10) as executor:
                fetched = list(executor.map(_fetch_item, item_ids))
            child_records = [rec for rec in fetched if rec]

        return self.transform_fields(
            fields=fields,
            child_records=child_records,
            client_fields=client_fields,
            record_id=record_id,
        )

    def transform_fields(
        self,
        fields: Dict[str, Any],
        child_records: Optional[List[Dict[str, Any]]] = None,
        client_fields: Optional[Dict[str, Any]] = None,
        record_id: str = "",
    ) -> Dict[str, Any]:
        child_records = child_records or []
        client_fields = client_fields or {}

        invoice_no = self._extract_first_text(fields.get("Name")) or f"INV_{record_id}"
        invoice_date = (
            self._format_date(fields.get("Invoice Sent Date"))
            or self._format_date(fields.get("Created Dated"))
            or datetime.now(KST).strftime("%Y-%m-%d")
        )
        payment_terms = self._extract_text(fields.get("Payment Term (For the record)"))
        note = self._extract_text(fields.get("note"))

        # Client details (prefer linked Client Info, fallback to lookup/rollups)
        client_name = self._extract_first_text(client_fields.get("Name"))
        if not client_name:
            raw_client = self._extract_first_text(fields.get("Client NAME"))
            if raw_client and not raw_client.startswith("rec"):
                client_name = raw_client
        if not client_name and "_" in invoice_no:
            parts = invoice_no.split("_")
            if len(parts) >= 2:
                client_name = parts[1].strip()

        client_address = (
            self._extract_text(client_fields.get("Address To"))
            or self._extract_text(fields.get("Client Add"))
        )
        client_email = self._extract_text(client_fields.get("Email To"))
        client_code = self._extract_text(fields.get("Client Code"))

        # Process all linked Invoice Original Data records
        items: List[Dict[str, Any]] = []
        items_subtotal = 0.0

        for idx, rec in enumerate(child_records, start=1):
            cf = rec.get("fields", {})

            series_title = self._extract_text(cf.get("Series_Title (영화는 회사명+Feature)"))
            episode = self._extract_text(cf.get("Episode (영화는 제목)"))
            series_episodic = self._extract_text(cf.get("Series_Episodic"))

            if series_title and episode:
                title = series_title
                subtitle = episode
            elif series_title:
                title = series_title
                subtitle = ""
            else:
                title = series_episodic or "(Untitled Project)"
                subtitle = ""

            job_type = self._extract_text(cf.get("Job_Type"))
            source_lang = self._extract_text(cf.get("Source Lang"))
            target_lang = self._extract_text(cf.get("Target Lang"))
            client_contact = self._extract_text(cf.get("Client Contact"))
            po_number = self._extract_text(cf.get("PO Number (For Invoice)"))
            due_date = self._format_date(cf.get("Due Date"))
            original_licence = self._extract_text(cf.get("Original/Licence"))
            pm = self._extract_text(cf.get("PM"))

            # Combine any item-level notes/remarks without duplicates
            note_parts: List[str] = []
            for key in ("특이사항", "Comment", "Remark", "메모"):
                txt = self._extract_text(cf.get(key))
                if txt and txt not in note_parts:
                    note_parts.append(txt)
            item_note = " · ".join(note_parts)

            runtime = self._extract_float(cf.get("Runtime"))

            if self.currency_code == "KRW":
                amount = self._extract_float(cf.get("KRW Revenue"))
                krw_rate = self._extract_float(cf.get("더빙 원화 단가 (디즈니)"))
                if (amount is None or amount == 0) and krw_rate is not None and krw_rate > 0:
                    amount = krw_rate * (runtime if runtime and runtime > 0 else 1.0)
                amount = amount or 0.0

                if krw_rate is not None and krw_rate > 0:
                    rate: Optional[float] = krw_rate
                elif amount > 0 and runtime and runtime > 0:
                    rate = amount / runtime
                else:
                    rate = None
            else:
                rate = self._extract_float(cf.get("Client_Rate"))
                amount = self._extract_float(cf.get("Revenue"))
                if amount is None and rate is not None:
                    amount = rate * (runtime if runtime and runtime > 0 else 1.0)
                amount = amount or 0.0

            items_subtotal += amount

            items.append({
                "no": idx,
                "title": title,
                "subtitle": subtitle,
                "series_episodic": series_episodic,
                "job_type": job_type,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "client_contact": client_contact,
                "po_number": po_number,
                "due_date": due_date,
                "original_licence": original_licence,
                "pm": pm,
                "note": item_note,
                "runtime": runtime,
                "runtime_display": self._format_runtime(runtime),
                "rate": rate,
                "rate_formatted": self._format_currency(rate) if rate is not None else "-",
                "amount": amount,
                "amount_formatted": self._format_currency(amount),
            })

        # Financial Summary
        vat_checked = bool(fields.get("VAT 추가여부"))

        if self.currency_code == "KRW":
            parent_sum = self._extract_float(fields.get("Sum (KRW)"))
            subtotal = items_subtotal if items_subtotal > 0 else (parent_sum or 0.0)

            parent_vat = self._extract_float(fields.get("VAT"))
            if parent_vat is not None and parent_vat > 0:
                vat = parent_vat
            elif vat_checked:
                vat = float(round(subtotal * 0.10))
            else:
                vat = 0.0

            manual_total = self._extract_float(fields.get("Manual Sum (KRW)"))
            if manual_total is not None and manual_total > 0:
                total = manual_total
            else:
                total = subtotal + vat
        else:
            parent_sum = self._extract_float(fields.get("Sum"))
            subtotal = items_subtotal if items_subtotal > 0 else (parent_sum or 0.0)

            parent_vat = self._extract_float(fields.get("VAT$"))
            if parent_vat is not None and parent_vat > 0:
                vat = parent_vat
            elif vat_checked:
                vat = round(subtotal * 0.10, 2)
            else:
                vat = 0.0

            manual_total = self._extract_float(fields.get("Manual Sum (USD)"))
            vat_total = self._extract_float(fields.get("VAT_Total"))
            if manual_total is not None and manual_total > 0:
                total = manual_total
            elif vat > 0 and vat_total is not None and vat_total > 0:
                total = vat_total
            else:
                total = subtotal + vat

        show_vat = vat_checked or vat > 0

        return {
            "record_id": record_id,
            "invoice_no": invoice_no,
            "invoice_date": invoice_date,
            "payment_terms": payment_terms,
            "note": note,
            "currency_code": self.currency_code,
            "currency_display": self.currency_display,
            "client": {
                "name": client_name,
                "code": client_code,
                "address": client_address,
                "email": client_email,
            },
            "issuer": ISSUER_INFO,
            "bank": BANK_INFO,
            "items": items,
            "summary": {
                "subtotal": subtotal,
                "subtotal_formatted": self._format_currency(subtotal),
                "vat": vat,
                "vat_formatted": self._format_currency(vat),
                "vat_label": "VAT (10%)",
                "show_vat": show_vat,
                "total": total,
                "total_formatted": self._format_currency(total),
            },
        }

    def get_output_filename(self, data: Dict[str, Any], record_id: str) -> str:
        invoice_no = data.get("invoice_no") or f"Invoice_{record_id}"
        clean = re.sub(r'[/\\?%*:|"<>]', "_", invoice_no).strip().replace(" ", "_")
        return f"{clean}_{self.currency_code}.pdf"

    def update_airtable_attachment(self, record_id: str, file_url: str, filename: str) -> Dict[str, Any]:
        """Upload generated invoice PDF to the 'Invoice File' attachment field."""
        if not self.invoice_table:
            raise ValueError("Airtable client is not configured.")

        payload = {
            ATTACHMENT_FIELD: [
                {
                    "url": file_url,
                    "filename": filename,
                }
            ]
        }
        result = self.invoice_table.update(record_id, payload)
        logger.info(f"Updated '{ATTACHMENT_FIELD}' on Client Invoices record {record_id} with {filename}")
        return result


@register_document("invoice-krw")
class KRWInvoiceGenerator(BaseInvoiceGenerator):
    """KRW Client Invoice Generator"""

    doc_type = "invoice-krw"
    currency_code = "KRW"
    currency_display = "KRW (₩)"


@register_document("invoice-usd")
class USDInvoiceGenerator(BaseInvoiceGenerator):
    """USD Client Invoice Generator"""

    doc_type = "invoice-usd"
    currency_code = "USD"
    currency_display = "USD ($)"
