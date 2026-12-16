#!/usr/bin/env python3
"""Rebuild id-index.xlsx from the IDs in this repository's HTML files.

Uses only Python's standard library so the index can be refreshed without
installing packages. Run with: python3 refresh_id_index.py
"""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "id-index.xlsx"
HEADING_LEVEL = {"h1": 1, "h2": 2, "h3": 3, "h4": 4}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class IdCollector(HTMLParser):
    def __init__(self, relative_path):
        super().__init__(convert_charrefs=True)
        self.relative_path = relative_path
        self.rows = []
        self.events = []
        self.context = {}
        self.stack = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attrs = dict(attrs)
        level = HEADING_LEVEL.get(tag)
        if level:
            parent = next(
                (self.context[n] for n in sorted(self.context, reverse=True)
                 if n < level and self.context[n].get("id")),
                {},
            )
            section = " > ".join(
                self.context[n].get("text", "")
                for n in (1, 2)
                if n in self.context and self.context[n].get("text")
            )
        else:
            parent = next(
                (self.context[n] for n in sorted(self.context, reverse=True)
                 if self.context[n].get("id")),
                {},
            )
            section = " > ".join(
                self.context[n].get("text", "")
                for n in (1, 2)
                if n in self.context and self.context[n].get("text")
            )

        item = None
        if "id" in attrs or level:
            day_context = self.context.get(3, {})
            item = {
                "id": attrs.get("id", ""),
                "tag": tag,
                "text": "",
                "level": level or 5,
                "parent_id": parent.get("id", ""),
                "day_id": day_context.get("id", ""),
                "section": section,
                "file": self.relative_path,
            }
            self.events.append(item)
            if item["id"]:
                self.rows.append(item)

        # Keep heading text even when a heading has no ID, so later entries
        # still inherit the correct section context.
        heading = {"tag": tag, "level": level, "item": item, "text_parts": []} if level else None
        self.stack.append({"tag": tag, "item": item, "heading": heading})

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag.lower() not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_data(self, data):
        for frame in self.stack:
            if frame["item"] is not None:
                frame["item"]["text"] += data
            if frame["heading"] is not None:
                frame["heading"]["text_parts"].append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        index = next((i for i in range(len(self.stack) - 1, -1, -1) if self.stack[i]["tag"] == tag), None)
        if index is None:
            return
        closed = self.stack[index:]
        self.stack = self.stack[:index]
        for frame in closed:
            heading = frame["heading"]
            if heading is None:
                continue
            level = heading["level"]
            text = clean_text("".join(heading["text_parts"]))
            item = heading["item"] or {}
            self.context = {n: value for n, value in self.context.items() if n < level}
            self.context[level] = {"id": item.get("id", ""), "text": text}
            if heading["item"] is not None:
                heading["item"]["text"] = text
                heading["item"]["day_id"] = item.get("id", "") if level == 3 else self.context.get(3, {}).get("id", "")


def clean_text(value):
    return re.sub(r"\s+", " ", value).strip()


def collect_repository():
    all_rows = []
    html_files = sorted(
        path for path in ROOT.rglob("*")
        if path.is_file() and path.suffix.lower() in {".html", ".htm"}
        and ".git" not in path.relative_to(ROOT).parts
    )
    for path in html_files:
        parser = IdCollector(path.relative_to(ROOT).as_posix())
        parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        parser.close()
        all_rows.extend(parser.rows)

    counts = Counter((row["file"], row["id"]) for row in all_rows)
    for row in all_rows:
        row["duplicate"] = "DUPLICATE" if counts[(row["file"], row["id"])] > 1 else ""

    entries = []
    current_day = None
    current_cycle = ""
    day_has_set = False

    def add_unassigned_day(day):
        if day and not day["has_set"]:
            entries.append([day["section"], day["title"], "", day["day_id"], "", "", day["file"]])

    all_events = []
    for path in html_files:
        parser = IdCollector(path.relative_to(ROOT).as_posix())
        parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        parser.close()
        all_events.extend(parser.events)

    for row in all_events:
        if current_day and row["file"] != current_day["file"]:
            add_unassigned_day(current_day)
            current_day = None
            current_cycle = ""
        if row["tag"] == "h3":
            add_unassigned_day(current_day)
            current_day = {
                "section": row["section"],
                "title": row["text"],
                "day_id": row["id"],
                "file": row["file"],
                "has_set": False,
            }
            current_cycle = ""
        elif row["tag"] in {"h4", "h5"}:
            cycle = re.fullmatch(r"(?:Year\s+[ABC]|Years\s+B\s+and\s+C|(?:Weekday\s+)?Cycle\s+(?:I{1,2}|II))", row["text"], re.I)
            if cycle:
                current_cycle = row["text"]
        elif current_day and row["tag"] == "p" and row["id"].startswith("lectionary-"):
            match = re.search(r"Lectionary\s*:\s*(\d+)", row["text"], re.I)
            entries.append([
                current_day["section"], current_day["title"], current_cycle,
                current_day["day_id"], row["id"], match.group(1) if match else "", row["file"],
            ])
            current_day["has_set"] = True
    add_unassigned_day(current_day)

    return entries, all_rows, len(html_files)


def column_name(number):
    result = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


def xml_text(value):
    return escape(str(value), {"\"": "&quot;", "'": "&apos;"})


def cell_xml(ref, value, style=0):
    if value is None or value == "":
        return f'<c r="{ref}" s="{style}"/>'
    value = xml_text(value)
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{value}</t></is></c>'


def make_sheet(title, note, headers, rows, widths, indent_column=None):
    col_count = len(headers)
    last_col = column_name(col_count)
    last_row = max(4, 4 + len(rows))
    out = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        '<sheetPr><outlinePr summaryBelow="1"/></sheetPr>',
        f'<dimension ref="A1:{last_col}{last_row}"/>',
        '<sheetViews><sheetView showGridLines="0" workbookViewId="0"><pane ySplit="4" topLeftCell="A5" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A5" sqref="A5"/></sheetView></sheetViews>',
        '<sheetFormatPr defaultRowHeight="16"/>',
        '<cols>' + ''.join(f'<col min="{i}" max="{i}" width="{width}" customWidth="1"/>' for i, width in enumerate(widths, 1)) + '</cols>',
        '<sheetData>',
    ]
    # Title band and refresh note.
    title_cells = ''.join(cell_xml(f'{column_name(i)}1', title if i == 1 else '', 1) for i in range(1, col_count + 1))
    note_cells = ''.join(cell_xml(f'{column_name(i)}2', note if i == 1 else '', 2) for i in range(1, col_count + 1))
    out.append(f'<row r="1" ht="24" customHeight="1">{title_cells}</row>')
    out.append(f'<row r="2" ht="30" customHeight="1">{note_cells}</row>')
    header_cells = ''.join(cell_xml(f'{column_name(i)}4', value, 3) for i, value in enumerate(headers, 1))
    out.append(f'<row r="4">{header_cells}</row>')

    for row_index, values in enumerate(rows, 5):
        cells = []
        level = values[0] if indent_column else 0
        duplicate = "DUPLICATE" in values
        alternate = row_index % 2 == 0
        for col_index, value in enumerate(values, 1):
            if duplicate:
                style = 12
            elif indent_column and col_index == indent_column:
                indent = min(max(int(level or 0) - 1, 0), 3)
                style = (8 if alternate else 4) + indent
            else:
                style = 8 if alternate else 4
            cells.append(cell_xml(f'{column_name(col_index)}{row_index}', value, style))
        out.append(f'<row r="{row_index}">' + ''.join(cells) + '</row>')

    out.append('</sheetData>')
    if rows:
        out.append(f'<autoFilter ref="A4:{last_col}{last_row}"/>')
    out.append('<pageMargins left="0.25" right="0.25" top="0.5" bottom="0.5" header="0.2" footer="0.2"/>')
    out.append('</worksheet>')
    return ''.join(out)


def styles_xml():
    # Styles: default, title, note, header, body, then alternating/indented
    # body styles and duplicate warning.
    xfs = [
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>',
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>',
        '<xf numFmtId="0" fontId="4" fillId="0" borderId="0" xfId="0" applyFont="1"><alignment vertical="center" wrapText="1"/></xf>',
        '<xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"><alignment vertical="center" wrapText="1"/></xf>',
    ]
    for fill in (0, 3):
        for indent in range(4):
            alignment = f'<alignment vertical="center" indent="{indent}"/>' if indent else '<alignment vertical="center"/>'
            xfs.append(f'<xf numFmtId="0" fontId="0" fillId="{fill}" borderId="1" xfId="0" applyFill="1" applyBorder="1">{alignment}</xf>')
    xfs.append('<xf numFmtId="0" fontId="3" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"><alignment vertical="center"/></xf>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="5">'
        '<font><sz val="10"/><name val="Helvetica Neue"/></font>'
        '<font><b/><sz val="14"/><name val="Helvetica Neue"/></font>'
        '<font><b/><color rgb="FFFFFFFF"/><sz val="10"/><name val="Helvetica Neue"/></font>'
        '<font><b/><color rgb="FF9C0006"/><sz val="10"/><name val="Helvetica Neue"/></font>'
        '<font><i/><color rgb="FF555555"/><sz val="10"/><name val="Helvetica Neue"/></font>'
        '</fonts>'
        '<fills count="5">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF31445B"/><bgColor indexed="64"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFF3F6F9"/><bgColor indexed="64"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFCE4E4"/><bgColor indexed="64"/></patternFill></fill>'
        '</fills>'
        '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border><left/><right/><top/><bottom style="hair"><color rgb="FFD9E0E7"/></bottom><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        f'<cellXfs count="{len(xfs)}">{"".join(xfs)}</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        '</styleSheet>'
    )


def write_workbook(entry_rows, id_rows):
    entries = entry_rows
    all_ids = []
    for row in id_rows:
        number_match = re.search(r"Lectionary\s*:\s*(\d+)", row["text"], re.I)
        current_entry = next((entry for entry in reversed(entry_rows) if entry[6] == row["file"] and entry[3] == row["day_id"]), None)
        all_ids.append([
            row["level"], row["tag"], row["text"], row["id"], row["parent_id"],
            current_entry[1] if current_entry else "", row["id"] if row["id"].startswith("lectionary-") else "",
            number_match.group(1) if number_match else "", row["file"], row["duplicate"],
        ])

    sheets = [
        make_sheet("Entries", "One row per lectionary set; cycle variants of one liturgical day appear separately.",
                   ["Section", "Liturgical Day", "Cycle", "Day ID", "Lectionary ID", "Lectionary No.", "Source File"],
                   entries, [34, 44, 16, 32, 30, 18, 34]),
        make_sheet("All IDs", "Generated from HTML IDs. DUPLICATE marks repeated IDs within one source file.",
                   ["Level", "Element", "Label / Text", "ID", "Parent ID", "Liturgical Day", "Lectionary ID", "Lectionary No.", "Source File", "Duplicate?"],
                   all_ids, [10, 13, 62, 34, 34, 42, 30, 18, 34, 15], indent_column=3),
    ]

    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<bookViews><workbookView activeTab="0"/></bookViews>'
        '<sheets><sheet name="Entries" sheetId="1" r:id="rId1"/><sheet name="All IDs" sheetId="2" r:id="rId2"/></sheets>'
        '<calcPr calcId="191029" fullCalcOnLoad="1" forceFullCalc="1"/></workbook>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )
    with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/styles.xml", styles_xml())
        archive.writestr("xl/worksheets/sheet1.xml", sheets[0])
        archive.writestr("xl/worksheets/sheet2.xml", sheets[1])


def main():
    entries, ids, file_count = collect_repository()
    write_workbook(entries, ids)
    duplicate_count = sum(row["duplicate"] == "DUPLICATE" for row in ids)
    print(f"Scanned {file_count} HTML files; indexed {len(ids)} IDs and {len(entries)} liturgical entries.")
    if duplicate_count:
        print(f"Review {duplicate_count} rows marked DUPLICATE in the All IDs sheet.")
    print(f"Updated: {OUTPUT.name}")


if __name__ == "__main__":
    main()
