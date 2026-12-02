"""Telefon narxlarini Excel orqali eksport/import qilish.

Admin faylni yuklab oladi, narxlarni o'zgartiradi (yoki yangi qatorlar qo'shadi)
va botga qaytarib yuboradi. Yangi brend va modellar avtomatik yaratiladi.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from app.database import normalize_storage
from app.utils.text import parse_price

HEADERS = ["Brend", "Model", "Yil", "Xotira", "Narx (so'm)", "Yangilangan"]
WIDTHS = [14, 28, 8, 12, 16, 20]


@dataclass
class ImportRow:
    brand: str
    model: str
    year: int | None
    storage: str
    price: int


@dataclass
class ImportResult:
    rows: list[ImportRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def export_prices(rows: list[dict]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Narxlar"
    ws.append(HEADERS)

    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 22

    for r in rows:
        ws.append([r["brand"], r["model"], r["year"], r["storage"], r["base_price"], r["updated_at"]])

    for i, width in enumerate(WIDTHS, 1):
        ws.column_dimensions[chr(64 + i)].width = width
    for row in ws.iter_rows(min_row=2, min_col=5, max_col=5):
        for cell in row:
            cell.number_format = "#,##0"

    dv = DataValidation(type="whole", operator="greaterThan", formula1="0",
                        error="Narx musbat butun son bo'lishi kerak", showErrorMessage=True)
    ws.add_data_validation(dv)
    dv.add(f"E2:E{max(ws.max_row, 2) + 500}")

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:F{max(ws.max_row, 1)}"

    info = wb.create_sheet("Yo'riqnoma")
    for line in [
        ["Qanday ishlatiladi"],
        ["1. 'Narxlar' varag'ida narxlarni o'zgartiring yoki yangi qator qo'shing."],
        ["2. Narx — ishlatilgan, IDEAL holatdagi telefonning so'mdagi o'rtacha bozor narxi."],
        ["3. Xotira: 128GB, 256GB, 1TB yoki RAM bilan: 8/256GB."],
        ["4. Yangi brend yoki model yozsangiz, bot uni avtomatik qo'shadi."],
        ["5. 'Yangilangan' ustunini to'ldirish shart emas."],
        ["6. Faylni saqlab, botga (Admin → Telefonlar → Excel import) yuboring."],
    ]:
        info.append(line)
    info["A1"].font = Font(bold=True, size=13)
    info.column_dimensions["A"].width = 90

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def import_prices(data: bytes, max_errors: int = 30) -> ImportResult:
    result = ImportResult()
    try:
        wb = load_workbook(BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        result.errors.append(f"Faylni o'qib bo'lmadi: {exc}")
        return result

    ws = wb["Narxlar"] if "Narxlar" in wb.sheetnames else wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = next(rows, None)
    if not header or str(header[0] or "").strip().lower() not in {"brend", "brand"}:
        result.errors.append("Birinchi qator sarlavha bo'lishi kerak: Brend | Model | Yil | Xotira | Narx")
        return result

    seen: set[tuple[str, str, str]] = set()
    for idx, row in enumerate(rows, start=2):
        if not row or all(v in (None, "") for v in row[:5]):
            continue
        cells = list(row[:5]) + [None] * (5 - len(row[:5]))
        brand, model, year, storage, price = cells

        brand = str(brand or "").strip()
        model = str(model or "").strip()
        storage = normalize_storage(str(storage or ""))
        problems = []
        if not brand:
            problems.append("brend bo'sh")
        if not model:
            problems.append("model bo'sh")
        if not storage:
            problems.append("xotira bo'sh")

        try:
            year_val = int(float(year)) if year not in (None, "") else None
            if year_val is not None and not 2000 <= year_val <= 2100:
                problems.append("yil noto'g'ri")
        except (TypeError, ValueError):
            year_val = None
            problems.append("yil noto'g'ri")

        if isinstance(price, (int, float)):
            price_val = int(price)
        else:
            price_val = parse_price(str(price or "")) or 0
        if price_val < 50_000:
            problems.append("narx noto'g'ri (so'mda bo'lishi kerak)")

        key = (brand.lower(), model.lower(), storage)
        if not problems and key in seen:
            problems.append("takroriy qator")

        if problems:
            if len(result.errors) < max_errors:
                result.errors.append(f"{idx}-qator: " + ", ".join(problems))
            continue

        seen.add(key)
        result.rows.append(ImportRow(brand, model, year_val, storage, price_val))

    wb.close()
    return result
