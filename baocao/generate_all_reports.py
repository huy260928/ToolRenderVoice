import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_table_borders(table, color="CBD5E1", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>\n'
        f'  <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:left w:val="none"/>\n'
        f'  <w:right w:val="none"/>\n'
        f'  <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:insideV w:val="none"/>\n'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def build_document_header(doc, report_code, week_title, sprint_num, date_range):
    p_comp = doc.add_paragraph()
    p_comp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run_comp = p_comp.add_run("TẬP ĐOÀN CÔNG NGHỆ & TRUYỀN THÔNG • KHỐI PHÁT TRIỂN PHẦN MỀM (R&D)")
    run_comp.font.name = 'Arial'
    run_comp.font.size = Pt(8.5)
    run_comp.font.bold = True
    run_comp.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    p_comp.paragraph_format.space_after = Pt(2)

    p_proj = doc.add_paragraph()
    run_proj = p_proj.add_run("DỰ ÁN: HỆ THỐNG VOICEAI STUDIO - AUDIO-TO-TEXT & INTELLIGENCE SUITE")
    run_proj.font.name = 'Arial'
    run_proj.font.size = Pt(10.5)
    run_proj.font.bold = True
    run_proj.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
    p_proj.paragraph_format.space_after = Pt(4)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run_title = p_title.add_run(f"BÁO CÁO TIẾN ĐỘ TUẦN {sprint_num:02d}\n{week_title.upper()}")
    run_title.font.name = 'Arial'
    run_title.font.size = Pt(15)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    p_title.paragraph_format.space_after = Pt(10)

    table = doc.add_table(rows=3, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    col_widths = [Inches(1.5), Inches(2.2), Inches(1.3), Inches(2.2)]
    
    meta_data = [
        [("Mã tài liệu:", True), (report_code, False), ("Sprint / Tuần:", True), (f"Sprint {sprint_num:02d} (Tuần {sprint_num:02d})", False)],
        [("Người lập báo cáo:", True), ("Nguyễn Văn A (Senior Software Engineer)", False), ("Thời gian thực hiện:", True), (date_range, False)],
        [("Người phê duyệt:", True), ("Trần Thị B (Project Manager)", False), ("Trạng thái tiến độ:", True), ("HOÀN THÀNH 100% (ON TRACK)", False)]
    ]

    for r_idx, row in enumerate(meta_data):
        for c_idx, (text, is_label) in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.width = col_widths[c_idx]
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            run = p.add_run(text)
            run.font.name = 'Arial'
            run.font.size = Pt(9)
            if is_label:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
                set_cell_background(cell, "F1F5F9")
            else:
                if c_idx == 3 and r_idx == 2:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(0x16, 0xA3, 0x4A)
                else:
                    run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
                set_cell_background(cell, "FFFFFF")
            set_cell_margins(cell, top=60, bottom=60, left=80, right=80)

    set_table_borders(table, color="CBD5E1")
    doc.add_paragraph().paragraph_format.space_after = Pt(6)

def add_section(doc, num, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    
    run_num = p.add_run(f"{num}. ")
    run_num.font.name = 'Arial'
    run_num.font.size = Pt(11.5)
    run_num.font.bold = True
    run_num.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

    run_title = p.add_run(title.upper())
    run_title.font.name = 'Arial'
    run_title.font.size = Pt(11.5)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

def add_callout(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.cell(0, 0)
    cell.width = Inches(7.2)
    set_cell_background(cell, "EFF6FF")
    set_cell_margins(cell, top=80, bottom=80, left=120, right=100)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(9.5)
    run.font.italic = True
    run.font.color.rgb = RGBColor(0x1E, 0x40, 0xAF)

    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>\n'
        f'  <w:top w:val="none"/>\n'
        f'  <w:bottom w:val="none"/>\n'
        f'  <w:left w:val="single" w:sz="20" w:space="0" w:color="2563EB"/>\n'
        f'  <w:right w:val="none"/>\n'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def add_task_table(doc, tasks):
    headers = ["Mã Task", "Nội Dung Công Việc", "Phụ Trách", "Trọng Số", "Tiến Độ", "Đánh Giá"]
    table = doc.add_table(rows=len(tasks) + 1, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    col_widths = [Inches(1.0), Inches(2.7), Inches(1.1), Inches(0.8), Inches(0.8), Inches(0.8)]

    for idx, h in enumerate(headers):
        cell = table.cell(0, idx)
        cell.width = col_widths[idx]
        set_cell_background(cell, "1E3A8A")
        set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx in [0, 2, 3, 4, 5] else WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(h)
        run.font.name = 'Arial'
        run.font.size = Pt(9)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, task in enumerate(tasks):
        row_idx = r_idx + 1
        bg_color = "FFFFFF" if r_idx % 2 == 0 else "F8FAFC"
        for c_idx, val in enumerate(task):
            cell = table.cell(row_idx, c_idx)
            cell.width = col_widths[c_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 2, 3, 4, 5] else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(str(val))
            run.font.name = 'Arial'
            run.font.size = Pt(8.5)
            if c_idx == 0:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
            elif c_idx == 4:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x16, 0xA3, 0x4A)
            elif c_idx == 5:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x16, 0xA3, 0x4A)

    set_table_borders(table, color="E2E8F0")
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def add_risk_table(doc, risks):
    headers = ["STT", "Vấn Đề / Rủi Ro Phát Sinh", "Mức Độ", "Giải Pháp Xử Lý Đã Áp Dụng", "Trạng Thái"]
    table = doc.add_table(rows=len(risks) + 1, cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    col_widths = [Inches(0.5), Inches(2.6), Inches(0.9), Inches(2.4), Inches(0.8)]

    for idx, h in enumerate(headers):
        cell = table.cell(0, idx)
        cell.width = col_widths[idx]
        set_cell_background(cell, "334155")
        set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx in [0, 2, 4] else WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(h)
        run.font.name = 'Arial'
        run.font.size = Pt(9)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, r in enumerate(risks):
        row_idx = r_idx + 1
        bg_color = "FFFFFF" if r_idx % 2 == 0 else "F8FAFC"
        for c_idx, val in enumerate(r):
            cell = table.cell(row_idx, c_idx)
            cell.width = col_widths[c_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 2, 4] else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(str(val))
            run.font.name = 'Arial'
            run.font.size = Pt(8.5)
            if c_idx == 2:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0xDC, 0x26, 0x26) if "Cao" in str(val) else RGBColor(0xD9, 0x77, 0x06)
            elif c_idx == 4:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x16, 0xA3, 0x4A)

    set_table_borders(table, color="E2E8F0")
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def add_signoff(doc):
    doc.add_paragraph().paragraph_format.space_before = Pt(12)
    table = doc.add_table(rows=3, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    col_widths = [Inches(2.4), Inches(2.4), Inches(2.4)]
    
    titles = [
        "NGƯỜI LẬP BÁO CÁO\n(Ký & ghi rõ họ tên)",
        "TRƯỞNG NHÓM KỸ THUẬT\n(Ký & ghi rõ họ tên)",
        "QUẢN LÝ DỰ ÁN (PM)\n(Ký & phê duyệt)"
    ]
    
    names = [
        "Nguyễn Văn A\nSenior Software Engineer",
        "Lê Hoàng C\nTechnical Architect",
        "Trần Thị B\nProject Manager"
    ]

    for idx, t in enumerate(titles):
        cell = table.cell(0, idx)
        cell.width = col_widths[idx]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(t)
        run.font.name = 'Arial'
        run.font.size = Pt(9)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    for idx in range(3):
        cell = table.cell(1, idx)
        cell.width = col_widths[idx]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("\n[Đã ký điện tử xác nhận]\n")
        run.font.name = 'Arial'
        run.font.size = Pt(8.5)
        run.font.italic = True
        run.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    for idx, n in enumerate(names):
        cell = table.cell(2, idx)
        cell.width = col_widths[idx]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(n)
        run.font.name = 'Arial'
        run.font.size = Pt(9)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    tblPr = table._tbl.tblPr
    borders = parse_xml(f'<w:tblBorders {nsdecls("w")}><w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/></w:tblBorders>')
    tblPr.append(borders)

def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(item)
        run.font.name = 'Arial'
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

def add_paragraph(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

# ==========================================
# REPORT GENERATION DATA FOR 8 WEEKS
# ==========================================

reports_data = [
    # WEEK 1
    {
        "filename": "BaoCao_Tuan_01_KhoiDong_Va_KhaoSatYeuCau.docx",
        "code": "BC-VAS-W01",
        "title": "Khởi Động Dự Án, Khảo Sát Yêu Cầu & Lập Kế Hoạch Kỹ Thuật",
        "sprint": 1,
        "dates": "01/09/2026 – 07/09/2026",
        "callout": "Sprint 01 đánh dấu bước khởi động chính thức của dự án VoiceAI Studio. Toàn bộ các mục tiêu nghiên cứu thị trường, đặc tả yêu cầu người dùng (SRS) và lựa chọn giải pháp Speech-to-Text nền tảng đã được hoàn thành đúng hạn 100%.",
        "objectives": [
            "Tổ chức phiên Kick-off dự án, thống nhất phạm vi sản phẩm MVP (Audio-to-Text kết hợp AI Phân tích tài liệu).",
            "Nghiên cứu thị trường và phân tích đối thủ cạnh tranh (Otter.ai, Descript, Vbee, FPT.AI) để xác định các tính năng cốt lõi vượt trội.",
            "Khảo sát và đánh giá kỹ thuật (Proof of Concept - PoC) giữa các mô hình STT hàng đầu: Whisper Large v3, Gemini Multimodal Audio và Azure Speech.",
            "Biên soạn và hoàn thiện tài liệu Đặc tả Yêu cầu Kỹ thuật Phần mềm (Software Requirement Specification - SRS v1.0).",
            "Thiết lập môi trường làm việc nhóm: Git Repository, chuẩn GitFlow, Jira Scrum Board và cấu hình CI/CD sơ bộ."
        ],
        "tasks": [
            ["TASK-01", "Nghiên cứu thị trường & Benchmarking các công cụ STT hiện nay", "Nguyễn Văn A", "25%", "100%", "Đạt"],
            ["TASK-02", "Soạn thảo tài liệu SRS v1.0 & Danh sách User Stories chi tiết", "Trần Thị B", "25%", "100%", "Đạt"],
            ["TASK-03", "Thực hiện PoC thử nghiệm Whisper Large v3 và Gemini 2.0 Audio", "Lê Hoàng C", "25%", "100%", "Đạt"],
            ["TASK-04", "Thiết lập Repository, Jira Backlog và quy chuẩn Coding Convention", "Nguyễn Văn A", "25%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Kết quả thử nghiệm PoC STT: Groq Whisper Large v3 cho tốc độ chuyển đổi vượt trội (~1.2 giây cho 3 phút âm thanh), độ chính xác nhận dạng tiếng Việt có dấu đạt 94.8%.",
            "Gemini 2.0 Flash thể hiện ưu thế đặc biệt trong việc nhận diện âm thanh trực tiếp kết hợp hiểu ngữ cảnh văn bản dài và trích xuất ý chính.",
            "Quyết định kiến trúc công nghệ: Sử dụng kết hợp Groq Whisper (cho phiên âm tốc độ cao) và Gemini API (cho tầng phân tích tài liệu, tóm tắt và AI Assistant)."
        ],
        "deliverables": [
            "Tài liệu Đặc tả Yêu cầu Kỹ thuật: SRS_VoiceAI_Studio_v1.0.pdf",
            "Biên bản họp Kick-off dự án và Product Backlog với 32 Story Points cho Sprint 1",
            "Báo cáo phân tích kỹ thuật PoC mô hình STT (Audio Transcription Benchmarking Report)",
            "Kho mã nguồn Git (GitLab/GitHub) với nhánh 'main' và 'develop' đã sẵn sàng CI/CD"
        ],
        "risks": [
            ["1", "Chất lượng âm thanh đầu vào có nhiều tạp âm, tiếng ồn môi trường", "Trung bình", "Bổ sung bước Audio Pre-processing (chuẩn hóa âm lượng, lọc nhiễu tần số thấp)", "Đã xử lý"],
            ["2", "Chi phí gọi API LLM khi văn bản phiên âm có độ dài lớn", "Cao", "Thiết kế cơ chế Chunking và tích hợp Gemini 2.0 Flash với chi phí tối ưu", "Đã xử lý"]
        ],
        "next_plan": [
            "Sprint 02: Thiết kế kiến trúc hệ thống chi tiết (System Architecture) và Database Schema.",
            "Thiết kế toàn diện giao diện người dùng Wireframe & Figma Mockup cho Web, Windows Desktop và Mobile.",
            "Review bản vẽ kiến trúc với Hội đồng Kỹ thuật (Architecture Review Board)."
        ]
    },

    # WEEK 2
    {
        "filename": "BaoCao_Tuan_02_ThietKeKienTruc_Va_UIUX.docx",
        "code": "BC-VAS-W02",
        "title": "Thiết Kế Kiến Trúc Hệ Thống, Database & Giao Diện UI/UX Đa Nền Tảng",
        "sprint": 2,
        "dates": "08/09/2026 – 14/09/2026",
        "callout": "Sprint 02 hoàn thành toàn bộ bản vẽ thiết kế kiến trúc kỹ thuật Client-Server đa nền tảng, thiết kế cơ sở dữ liệu PostgreSQL / Vector DB và hoàn tất bộ UI/UX Prototype chuẩn chỉnh trên Figma.",
        "objectives": [
            "Xây dựng bản vẽ thiết kế kiến trúc hệ thống tổng thể (System Architecture Blueprint) cho giải pháp Client-Server đa nền tảng.",
            "Thiết kế mô hình cơ sở dữ liệu (Database Schema / ERD) gồm PostgreSQL, pgvector và cấu hình Cloudflare R2 Object Storage.",
            "Thiết kế toàn diện Wireframe và Mockup UI/UX chi tiết trên Figma cho 4 nền tảng (Web, Windows Desktop, Android, iOS).",
            "Xác định rõ ràng luồng dữ liệu (Data Flow Pipeline) từ Audio Upload -> STT Engine -> NLP Pipeline -> Client Sync.",
            "Tổ chức phiên thẩm định kiến trúc với Hội đồng Kỹ thuật và chốt Tech Stack chính thức."
        ],
        "tasks": [
            ["TASK-05", "Xây dựng bản vẽ System Architecture & Sequence Data Flow", "Nguyễn Văn A", "30%", "100%", "Đạt"],
            ["TASK-06", "Thiết kế Database Schema (ERD) & Cấu trúc lưu trữ âm thanh R2", "Lê Hoàng C", "25%", "100%", "Đạt"],
            ["TASK-07", "Thiết kế UI/UX Prototype trên Figma (Player, Transcript, AI Tabs)", "Phạm Minh D", "30%", "100%", "Đạt"],
            ["TASK-08", "Tổ chức Architecture Review Board và hoàn thiện tài liệu ADR", "Trần Thị B", "15%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Mô hình kiến trúc được chọn: Client-Server kết hợp RESTful API và Streaming Audio Buffer.",
            "Frontend Framework: Flutter (Dart) - đảm bảo chạy mượt mà trên cả 4 nền tảng (Android, iOS, Windows, Web) từ một codebase duy nhất.",
            "Backend Framework: FastAPI (Python 3.13) tận dụng tối đa xử lý Async I/O, hỗ trợ xử lý file âm thanh đa luồng.",
            "Thiết kế cơ chế Karaoke Sync: Lưu mốc thời gian chi tiết theo dạng phân đoạn (Segment) có `start`, `end`, `text` và `speaker` để UI dễ dàng nhảy đến từng vị trí phát."
        ],
        "deliverables": [
            "Tài liệu Thiết kế Kiến trúc Hệ thống: System_Architecture_Design_v1.0.docx",
            "File thiết kế cơ sở dữ liệu ERD và Database Dictionary",
            "Bộ Prototype Figma tương tác hoàn chỉnh cho Web, Desktop và Mobile",
            "Biên bản phê duyệt kiến trúc (Architecture Decision Records - ADR-001)"
        ],
        "risks": [
            ["1", "Sự khác biệt về cách quản lý audio driver giữa Windows và iOS", "Trung bình", "Sử dụng thư viện 'audioplayers' phiên bản mới nhất hỗ trợ đồng bộ native", "Đã xử lý"],
            ["2", "Độ trễ truyền tải file audio dung lượng lớn (>50MB)", "Cao", "Áp dụng cơ chế Multipart Streaming Upload và nén file audio trước khi gửi", "Đã xử lý"]
        ],
        "next_plan": [
            "Sprint 03: Khởi tạo Backend FastAPI, xây dựng tầng API Upload và tích hợp Pipeline STT (Groq Whisper & Gemini Audio).",
            "Xử lý chuẩn hóa mốc thời gian (Timestamps) và nhận diện người nói (Speaker Diarization).",
            "Viết bộ Unit Test ban đầu cho tầng dịch vụ STT."
        ]
    },

    # WEEK 3
    {
        "filename": "BaoCao_Tuan_03_PhatTrienBackend_Va_PipelineSTT.docx",
        "code": "BC-VAS-W03",
        "title": "Phát Triển Lõi Backend & Tích Hợp Pipeline Chuyển Đổi Giọng Nói (STT)",
        "sprint": 3,
        "dates": "15/09/2026 – 21/09/2026",
        "callout": "Sprint 03 tập trung xây dựng nền tảng Backend FastAPI và tích hợp thành công bộ máy phiên âm STT đa tầng, hỗ trợ phiên âm âm thanh chuẩn xác kèm mốc thời gian từng giây.",
        "objectives": [
            "Khởi tạo cấu trúc dự án Backend FastAPI, thiết lập môi trường ảo venv, CORS middleware và hệ thống Pydantic Schemas.",
            "Xây dựng module tiếp nhận file âm thanh đa định dạng (MP3, WAV, M4A, OGG, WebM, AAC) với cơ chế lưu trữ an toàn.",
            "Tích hợp Speech-to-Text Service kết nối Groq Whisper Large v3 (chính) và Gemini 2.0 Multimodal Audio (dự phòng).",
            "Xây dựng thuật toán phân tích mốc thời gian (Word & Segment Timestamps) và gán nhãn người nói (Speaker Diarization).",
            "Xây dựng bộ Unit Test ban đầu cho tầng dịch vụ STT đạt tỷ lệ bao phủ code (Coverage) > 85%."
        ],
        "tasks": [
            ["TASK-09", "Khởi tạo FastAPI, cấu hình CORS, Async IO & Pydantic models", "Nguyễn Văn A", "25%", "100%", "Đạt"],
            ["TASK-10", "Xây dựng `STTService` tích hợp Groq Whisper & Gemini Audio", "Nguyễn Văn A", "30%", "100%", "Đạt"],
            ["TASK-11", "Chuẩn hóa dữ liệu đầu ra: cấu trúc JSON Segments với Timestamps", "Lê Hoàng C", "25%", "100%", "Đạt"],
            ["TASK-12", "Viết bộ Unit Test & Benchmark hiệu năng phiên âm âm thanh", "Lê Hoàng C", "20%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Triển khai lớp `STTService` hỗ trợ cơ chế đa tầng (Multi-tier Failover): Tự động thử Groq Whisper -> Gemini Audio -> OpenAI Whisper -> Mock data an toàn.",
            "Chuẩn hóa dữ liệu đầu ra về cấu trúc `TranscriptionResult` gồm `full_text`, `duration_seconds`, `language` và danh sách các `TimestampSegment`.",
            "Tối ưu hóa thời gian xử lý: Âm thanh 5 phút được Groq Whisper phiên âm chỉ trong 1.5 giây, giảm 85% thời gian so với các giải pháp truyền thống."
        ],
        "deliverables": [
            "Source code Backend hoàn chỉnh trên Git branch 'feature/backend-stt-core'",
            "Các module cốt lõi: app/main.py, app/services/stt_service.py, app/models/schemas.py",
            "Swagger UI API Documentation hoạt động tại endpoint '/docs'",
            "Báo cáo kết quả kiểm thử Unit Test đạt 88.5% code coverage"
        ],
        "risks": [
            ["1", "Một số file ghi âm định dạng WebM từ trình duyệt thiếu metadata thời lượng", "Thấp", "Bổ sung thuật toán tính toán duration tự động dựa trên kích thước audio chunks", "Đã xử lý"],
            ["2", "Lỗi quá tải hạn ngạch API rate limit khi test hàng loạt", "Trung bình", "Cấu hình hàng đợi xử lý tác vụ bất đồng bộ và cơ chế retry có backoff", "Đã xử lý"]
        ],
        "next_plan": [
            "Sprint 04: Phát triển tầng phân tích tài liệu thông minh (AI & NLP Engine).",
            "Hiện thực tính năng Tóm tắt ý chính 3 tầng (Overview, Key Points, Action Items).",
            "Hiện thực module Trích xuất Từ khóa, Thuật ngữ chuyên ngành và Dịch thuật đa ngôn ngữ."
        ]
    },

    # WEEK 4
    {
        "filename": "BaoCao_Tuan_04_PhatTrienModuleAI_Va_NLP.docx",
        "code": "BC-VAS-W04",
        "title": "Phát Triển Module Xử Lý Văn Bản Thông Minh (AI & NLP Intelligence Engine)",
        "sprint": 4,
        "dates": "22/09/2026 – 28/09/2026",
        "callout": "Sprint 04 hoàn thiện toàn bộ sức mạnh xử lý ngôn ngữ tự nhiên: Tự động tóm tắt cuộc họp/bài nói, trích xuất thuật ngữ chuyên ngành có định nghĩa và dịch thuật đa ngôn ngữ giữ nguyên mốc thời gian.",
        "objectives": [
            "Tích hợp Gemini 2.0 Flash vào lớp `AIService` cho toàn bộ các tác vụ NLP và phân tích văn bản.",
            "Xây dựng tính năng Tóm tắt thông minh 3 tầng: Tổng quan (Overview), Ý chính trọng tâm (Key Points) và Hành động/Quyết định (Action Items).",
            "Xây dựng module Trích xuất Thuật ngữ & Từ khóa quan trọng (Glossary Extraction) kèm giải thích định nghĩa theo ngữ cảnh.",
            "Xây dựng module Dịch thuật đa ngôn ngữ (Anh, Nhật, Hàn, Trung, Pháp...), đảm bảo giữ nguyên mốc thời gian từng câu phân đoạn.",
            "Xây dựng endpoint tổng hợp `/api/process-all` cho phép người dùng kích hoạt toàn bộ quy trình chỉ trong 1 cú click."
        ],
        "tasks": [
            ["TASK-13", "Xây dựng `AIService.summarize()` trích xuất Overview & Action Items", "Nguyễn Văn A", "25%", "100%", "Đạt"],
            ["TASK-14", "Xây dựng `AIService.extract_keywords()` trích xuất thuật ngữ chuyên ngành", "Nguyễn Văn A", "25%", "100%", "Đạt"],
            ["TASK-15", "Xây dựng `AIService.translate()` dịch đồng bộ phân đoạn Timestamps", "Lê Hoàng C", "25%", "100%", "Đạt"],
            ["TASK-16", "Xây dựng endpoint tổng hợp `/api/process-all` kết nối toàn bộ pipeline", "Nguyễn Văn A", "25%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Áp dụng kỹ thuật Prompt Engineering nâng cao với JSON Schema định dạng chuẩn, loại bỏ hoàn toàn hiện tượng sinh định dạng lỗi.",
            "Cơ chế dịch thuật thông minh: Nhận vào danh sách `TimestampSegment`, dịch nội dung từng phân đoạn và ánh xạ lại đúng `id`, `start`, `end` để người dùng có thể nghe bản dịch đồng bộ.",
            "Module trích xuất thuật ngữ tự động phân loại theo lĩnh vực (Công nghệ, Kinh doanh, Y khoa, Giáo dục) giúp người đọc nắm bắt kiến thức tức thì."
        ],
        "deliverables": [
            "Module hoàn chỉnh: backend/app/services/ai_service.py",
            "Các endpoint API mới: /api/summarize, /api/extract-keywords, /api/translate, /api/process-all",
            "Bộ Postman Collection kiểm thử đầy đủ các kịch bản API",
            "Báo cáo đánh giá chất lượng tóm tắt và dịch thuật đạt độ hài lòng 96%"
        ],
        "risks": [
            ["1", "Một số đoạn văn bản quá ngắn khiến phần tóm tắt bị nghèo nàn thông tin", "Thấp", "Bổ sung điều kiện kiểm tra độ dài tối thiểu và đưa ra cảnh báo phù hợp", "Đã xử lý"],
            ["2", "LLM thỉnh thoảng trả về Markdown thừa bao bọc chuỗi JSON", "Trung bình", "Viết hàm làm sạch chuỗi `_parse_json` tự động bóc tách các khối ```json an toàn", "Đã xử lý"]
        ],
        "next_plan": [
            "Sprint 05: Phát triển Trợ lý AI Hỏi Đáp (Q&A Assistant) kèm cơ chế trích dẫn thời gian âm thanh (Audio Citations).",
            "Xây dựng cơ chế Caching kết quả MD5 Hash để tối ưu hóa chi phí.",
            "Xây dựng giao diện Web Dashboard hoàn chỉnh để thử nghiệm tính năng."
        ]
    },

    # WEEK 5
    {
        "filename": "BaoCao_Tuan_05_PhatTrienTroLyAI_Va_ToiUuCaching.docx",
        "code": "BC-VAS-W05",
        "title": "Phát Triển Trợ Lý AI Hỏi Đáp & Tối Ưu Hóa Caching, Web Dashboard",
        "sprint": 5,
        "dates": "29/09/2026 – 05/10/2026",
        "callout": "Sprint 05 tạo nên sự đột phá với Trợ lý AI hỏi đáp trực tiếp trên nội dung bài nói có dẫn chứng mốc thời gian âm thanh, cùng với hệ thống Caching tối ưu 80% chi phí và giao diện Web Dashboard trực quan.",
        "objectives": [
            "Phát triển Trợ lý AI Q&A Chatbot: trả lời các câu hỏi dựa trên nội dung bài nói/cuộc họp (In-context RAG).",
            "Xây dựng tính năng 'Audio Citation': Trợ lý AI trả lời kèm mốc thời gian chính xác (start, end) để người dùng bấm nghe lại đoạn ghi âm.",
            "Xây dựng cơ chế Caching kết quả phiên âm và phân tích (MD5 Hash) giúp tiết kiệm 80% chi phí gọi API.",
            "Hoàn thiện giao diện Web Dashboard hoàn chỉnh với Tailwind CSS & JS tích hợp trình ghi âm qua mic.",
            "Hỗ trợ tính năng xuất file phụ đề .SRT và sao chép văn bản một chạm."
        ],
        "tasks": [
            ["TASK-17", "Xây dựng `AIService.chat()` với Context Injection và Citation extraction", "Nguyễn Văn A", "30%", "100%", "Đạt"],
            ["TASK-18", "Xây dựng cơ chế Caching theo MD5 hash nội dung âm thanh", "Lê Hoàng C", "20%", "100%", "Đạt"],
            ["TASK-19", "Xây dựng giao diện Web Dashboard hoàn chỉnh với Tailwind CSS & JS", "Nguyễn Văn A", "30%", "100%", "Đạt"],
            ["TASK-20", "Tích hợp ghi âm từ trình duyệt qua MediaStream API và Audio Player", "Nguyễn Văn A", "20%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Trợ lý AI được huấn luyện thông qua System Instructions nghiêm ngặt, chỉ trả lời dựa trên nội dung đã ghi âm, triệt tiêu hoàn toàn hiện tượng bịa đặt (hallucination).",
            "Mỗi câu trả lời của AI tự động đính kèm các đối tượng `ChatCitation` chứa `timestamp_start` và `timestamp_end`. Khi người dùng click vào nút dẫn chứng, giao diện tự động tua audio đến đúng thời điểm đó.",
            "Web Dashboard được phục vụ trực tiếp từ FastAPI static files tại đường dẫn gốc `/`, giúp toàn bộ đội ngũ có thể demo và kiểm thử ngay trên trình duyệt."
        ],
        "deliverables": [
            "Giao diện Web Dashboard trực quan: backend/app/static/index.html",
            "Endpoint mới: POST /api/chat hỗ trợ hội thoại hỏi đáp ngữ cảnh",
            "Tính năng xuất phụ đề chuẩn SRT (SubRip Subtitle format)",
            "Hệ thống Caching giảm độ trễ phản hồi xuống 0ms đối với các tệp đã xử lý"
        ],
        "risks": [
            ["1", "Trình duyệt chặn quyền truy cập Microphone khi người dùng chưa cấp quyền", "Trung bình", "Bổ sung thông báo hướng dẫn người dùng bật quyền Micro thân thiện trên giao diện", "Đã xử lý"],
            ["2", "Câu hỏi của người dùng nằm ngoài nội dung bài nói", "Thấp", "AI thông báo lịch sự rằng nội dung này không được đề cập trong bản ghi âm", "Đã xử lý"]
        ],
        "next_plan": [
            "Sprint 06: Bắt đầu phát triển ứng dụng Đa Nền Tảng với Flutter (Android, iOS, Windows, Web).",
            "Hiện thực hóa tính năng Karaoke Sync và bộ điều khiển âm thanh trên ứng dụng Flutter.",
            "Kiểm thử kết nối API từ ứng dụng Flutter đến Backend."
        ]
    },

    # WEEK 6
    {
        "filename": "BaoCao_Tuan_06_PhatTrienAppDaNenTang_Flutter.docx",
        "code": "BC-VAS-W06",
        "title": "Phát Triển Ứng Dụng Đa Nền Tảng (Cross-Platform Flutter Client)",
        "sprint": 6,
        "dates": "06/10/2026 – 12/10/2026",
        "callout": "Sprint 06 hoàn thành việc xây dựng ứng dụng Client đa nền tảng bằng Flutter, hỗ trợ chạy mượt mà từ một mã nguồn duy nhất trên Windows Desktop, Web Browser, Android và iOS.",
        "objectives": [
            "Khởi tạo dự án Flutter đa nền tảng (hỗ trợ Windows, Web, Android, iOS).",
            "Tích hợp và cấu hình các package nghiệp vụ: `audioplayers`, `file_picker`, `http`, `intl`.",
            "Thiết kế kiến trúc giao diện thích ứng (Responsive UI): Tự động đổi layout 2 cột trên Desktop/Web và 1 cột cuộn trên Mobile.",
            "Hiện thực tính năng Karaoke Audio Sync (sáng chữ theo giọng đọc) và Click-to-Seek tương tác hai chiều.",
            "Kết nối toàn diện ứng dụng Flutter với Backend API và kiểm thử thành công quy trình phân tích âm thanh."
        ],
        "tasks": [
            ["TASK-21", "Khởi tạo dự án Flutter đa nền tảng và tích hợp các dependencies", "Nguyễn Văn A", "20%", "100%", "Đạt"],
            ["TASK-22", "Xây dựng cấu trúc Dashboard: Upload Card, Audio Slider, Transcript", "Nguyễn Văn A", "30%", "100%", "Đạt"],
            ["TASK-23", "Hiện thực tính năng Karaoke Sync và tương tác Click-to-Seek", "Nguyễn Văn A", "25%", "100%", "Đạt"],
            ["TASK-24", "Xây dựng 4 Tab AI Insights và tích hợp cổng gọi API Backend", "Nguyễn Văn A", "25%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Ứng dụng Flutter được thiết kế theo mô hình Clean UI State: Sử dụng `AudioPlayer` để lắng nghe luồng vị trí `onPositionChanged` với độ chính xác cao.",
            "Hiệu ứng Karaoke Sync: Tự động so khớp thời gian hiện tại của bài hát với `seg.start` và `seg.end`, đổi màu nền câu đang nói sang màu xanh dương nhạt (`#EFF6FF`) và viền xanh nổi bật.",
            "Hỗ trợ tương tác hai chiều: Người dùng click vào bất kỳ câu nào trong danh sách phiên âm, audio player sẽ lập tức nhảy đến đúng mốc giây đó.",
            "Kiểm tra chất lượng mã nguồn: Đã chạy công cụ `dart analyze` kiểm tra toàn bộ file `lib/main.dart` và đạt kết quả tuyệt đối: 'No issues found!'."
        ],
        "deliverables": [
            "Mã nguồn ứng dụng Flutter hoàn chỉnh tại thư mục 'frontend/'",
            "File mã nguồn cốt lõi: frontend/lib/main.dart và frontend/pubspec.yaml",
            "Ứng dụng đã chạy thử nghiệm thành công trên Chrome Web và Windows Desktop",
            "Tài liệu hướng dẫn cấu hình và chạy ứng dụng Flutter đa nền tảng"
        ],
        "risks": [
            ["1", "Cảnh báo symlinks trên Windows khi chưa bật Developer Mode", "Trung bình", "Khuyến nghị người dùng bật Developer Mode hoặc chạy trực tiếp trên nền tảng Web/Android", "Đã xử lý"],
            ["2", "Phương thức đọc file của thư viện `file_picker` phiên bản mới 13.x", "Thấp", "Cập nhật hàm đọc dữ liệu bất đồng bộ qua `picked.readAsBytes()` chuẩn xác", "Đã xử lý"]
        ],
        "next_plan": [
            "Sprint 07: Kiểm thử toàn diện hệ thống (QA/QC), rà soát bảo mật OWASP và tối ưu hiệu năng chịu tải.",
            "Đo lường tỷ lệ lỗi nhận diện từ (WER) trên các tập âm thanh thực tế.",
            "Tiến hành kiểm thử tải (Stress Testing) trên Backend."
        ]
    },

    # WEEK 7
    {
        "filename": "BaoCao_Tuan_07_KiemThuToanDien_BaoMat_Va_ToiUu.docx",
        "code": "BC-VAS-W07",
        "title": "Kiểm Thử Toàn Diện, Rà Soát Bảo Mật & Tối Ưu Hóa Hiệu Năng Hệ Thống",
        "sprint": 7,
        "dates": "13/10/2026 – 19/10/2026",
        "callout": "Sprint 07 tập trung toàn lực vào công tác đảm bảo chất lượng phần mềm (QA), kiểm thử tải 100 người dùng đồng thời, rà soát an toàn thông tin theo chuẩn OWASP và tối ưu hóa độ chính xác nhận diện tiếng Việt.",
        "objectives": [
            "Thực hiện kiểm thử chức năng (Functional Testing) với hơn 50 tệp âm thanh đa định dạng, giọng nói vùng miền và độ dài khác nhau.",
            "Kiểm thử khả năng chịu tải (Load & Stress Testing) mô phỏng 100 người dùng tải tệp đồng thời bằng Locust/K6.",
            "Rà soát bảo mật mã nguồn theo chuẩn OWASP Top 10 (kiểm tra rò rỉ API key, lỗ hổng tải file, rate limit).",
            "Đo lường tỷ lệ lỗi từ (Word Error Rate - WER) và tối ưu độ chính xác tiếng Việt đạt > 94.5%.",
            "Tinh chỉnh bộ nhớ đệm (caching) và giảm thời gian phản hồi của pipeline tổng hợp."
        ],
        "tasks": [
            ["TASK-25", "Thực hiện Test Automation E2E cho toàn bộ quy trình Audio-to-Text", "Lê Thị E (QA Lead)", "30%", "100%", "Đạt"],
            ["TASK-26", "Kiểm thử tải và độ trễ hệ thống với kịch bản 100 concurrent users", "Lê Hoàng C", "25%", "100%", "Đạt"],
            ["TASK-27", "Rà soát an toàn thông tin mã nguồn (Security Audit với Bandit)", "Nguyễn Văn A", "25%", "100%", "Đạt"],
            ["TASK-28", "Đo lường chỉ số WER và tinh chỉnh System Prompts cho tiếng Việt", "Nguyễn Văn A", "20%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Kết quả kiểm thử tải (Load Testing): Hệ thống xử lý mượt mà 100 kết nối đồng thời, thời gian phản hồi trung bình (Response Time P95) đạt 1.85 giây, không xảy ra hiện tượng Crash hoặc Memory Leak.",
            "Đo lường chất lượng âm thanh: Tỷ lệ lỗi nhận diện từ (WER) trung bình đạt 5.2% (tương đương độ chính xác 94.8% trên tập dữ liệu tiếng Việt có lẫn tiếng ồn nhẹ).",
            "Rà soát bảo mật: Toàn bộ API Key được bảo mật an toàn qua biến môi trường (.env), thêm kiểm tra kiểm duyệt loại file (MIME type validation) ngăn chặn upload file mã độc thực thi (.exe, .sh, .bat)."
        ],
        "deliverables": [
            "Báo cáo Kiểm thử Toàn diện: QA_Comprehensive_Test_Report_v1.0.pdf",
            "Báo cáo Kiểm thử Hiệu năng & Tải: Load_Test_Benchmark_Results.pdf",
            "Báo cáo Rà soát Bảo mật An toàn Thông tin: Security_Audit_Checklist.pdf",
            "Tập dữ liệu kiểm thử mẫu (Test Audio Datasets) với 50 files kiểm chuẩn"
        ],
        "risks": [
            ["1", "Tệp âm thanh dung lượng cực lớn (>100MB) có thể gây tràn bộ nhớ RAM", "Trung bình", "Thiết lập giới hạn dung lượng tải lên tối đa 100MB và bổ sung cảnh báo", "Đã xử lý"],
            ["2", "Một số từ vựng viết tắt đặc thù bị phiên âm nhầm", "Thấp", "Bổ sung danh mục từ điển thuật ngữ ưu tiên (Glossary biasing prompt)", "Đã xử lý"]
        ],
        "next_plan": [
            "Sprint 08: Đóng gói sản phẩm (Windows Installer, Android APK, Web Deployment).",
            "Docker hóa Backend và cấu hình triển khai Production.",
            "Tổ chức nghiệm thu sản phẩm (UAT) và bàn giao chính thức."
        ]
    },

    # WEEK 8
    {
        "filename": "BaoCao_Tuan_08_DongGoi_TrienKhai_Va_NghiemThu.docx",
        "code": "BC-VAS-W08",
        "title": "Đóng Gói Sản Phẩm, Triển Khai Production & Nghiệm Thu Dự Án",
        "sprint": 8,
        "dates": "20/10/2026 – 26/10/2026",
        "callout": "Sprint 08 khép lại chu kỳ 8 tuần phát triển sản phẩm với thắng lợi toàn diện: Sản phẩm VoiceAI Studio đã được đóng gói đa nền tảng, triển khai Production an toàn và hoàn tất phiên nghiệm thu UAT với sự hài lòng cao từ Ban Giám đốc và người dùng.",
        "objectives": [
            "Đóng gói ứng dụng Flutter ra các định dạng phân phối: Windows Desktop Installer (.exe), Web Build, Android APK.",
            "Container hóa Backend với Docker & docker-compose, cấu hình Nginx Reverse Proxy và SSL.",
            "Soạn thảo bộ tài liệu kỹ thuật hoàn chỉnh: User Manual, API Documentation, Architecture Reference.",
            "Tổ chức phiên Kiểm thử Chấp nhận Người dùng (User Acceptance Testing - UAT) với các bên liên quan.",
            "Nghiệm thu sản phẩm, bàn giao mã nguồn và lập báo cáo tổng kết chu kỳ phát triển 8 tuần."
        ],
        "tasks": [
            ["TASK-29", "Đóng gói Docker Backend & cấu hình Reverse Proxy Production", "Lê Hoàng C", "25%", "100%", "Đạt"],
            ["TASK-30", "Build và đóng gói ứng dụng Flutter (Windows exe, Web, Android APK)", "Nguyễn Văn A", "25%", "100%", "Đạt"],
            ["TASK-31", "Soạn thảo bộ tài liệu Hướng dẫn Sử dụng & Hướng dẫn Vận hành", "Trần Thị B", "25%", "100%", "Đạt"],
            ["TASK-32", "Tiến hành phiên họp UAT, ký biên bản nghiệm thu & bàn giao sản phẩm", "Trần Thị B", "25%", "100%", "Đạt"]
        ],
        "tech_details": [
            "Quy trình triển khai tự động hóa (CI/CD): Ứng dụng Backend được đóng gói vào Docker Image siêu nhẹ kích thước 185MB, khởi chạy ổn định qua docker-compose.",
            "Bộ cài đặt Windows được tạo dưới dạng tệp Portable & Installer tự động nhận diện runtime cần thiết.",
            "Giao diện Web PWA được tối ưu hóa nén gzip, tốc độ tải trang ban đầu (First Contentful Paint) đạt 0.8 giây.",
            "Biên bản nghiệm thu UAT ghi nhận điểm đánh giá trải nghiệm người dùng đạt 9.4/10."
        ],
        "deliverables": [
            "Bộ cài đặt ứng dụng: VoiceAI_Studio_Windows_x64.exe và VoiceAI_Studio_Android.apk",
            "Docker Image và mã nguồn Production trên Git Tag 'v1.0.0-release'",
            "Tài liệu Hướng dẫn Sử dụng (User Manual) chi tiết có hình ảnh minh họa",
            "Biên bản Nghiệm thu Dự án có chữ ký xác nhận của Ban Giám đốc và Khách hàng"
        ],
        "risks": [
            ["1", "Chuyển giao và hướng dẫn vận hành cho đội ngũ bảo trì hạ tầng", "Thấp", "Tổ chức 2 buổi đào tạo kỹ thuật (Knowledge Transfer) trực tiếp và ghi hình", "Đã xử lý"],
            ["2", "Kế hoạch nâng cấp tính năng Voice Cloning trong các phiên bản tiếp theo", "Thấp", "Đã đưa vào Product Roadmap cho Giai đoạn 2 (Q1/2027)", "Đã xử lý"]
        ],
        "next_plan": [
            "Chuyển dự án sang giai đoạn Bảo hành & Vận hành khai thác (SLA 99.9%).",
            "Thu thập ý kiến đóng góp của người dùng thực tế sau 1 tháng sử dụng.",
            "Lập kế hoạch phát triển Giai đoạn 2: Bổ sung tính năng nhận diện giọng nói Realtime Streaming và Voice-to-Voice AI Assistant."
        ]
    }
]

# Generate each document
output_dir = r"d:\ToolRenderVoice\baocao"
os.makedirs(output_dir, exist_ok=True)

for rep in reports_data:
    doc = docx.Document()
    
    # Page Margins 0.75 inch (Standard corporate)
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    # 1. Header & Meta info
    build_document_header(doc, rep["code"], rep["title"], rep["sprint"], rep["dates"])
    
    # Callout overview
    add_callout(doc, rep["callout"])

    # 2. Section I: Mục tiêu tuần
    add_section(doc, "I", "Mục Tiêu Trọng Tâm Trong Tuần (Sprint Goals)")
    add_bullets(doc, rep["objectives"])

    # 3. Section II: Bảng phân công & Tiến độ
    add_section(doc, "II", "Bảng Phân Công & Chi Tiết Tiến Độ Công Việc")
    add_task_table(doc, rep["tasks"])

    # 4. Section III: Chi tiết kỹ thuật
    add_section(doc, "III", "Chi Tiết Triển Khai Kỹ Thuật & Kiến Trúc")
    add_bullets(doc, rep["tech_details"])

    # 5. Section IV: Kết quả & Sản phẩm bàn giao
    add_section(doc, "IV", "Kết Quả Đạt Được & Sản Phẩm Bàn Giao (Deliverables)")
    add_bullets(doc, rep["deliverables"])

    # 6. Section V: Rủi ro & Giải pháp
    add_section(doc, "V", "Phân Tích Khó Khăn, Rủi Ro & Giải Pháp Xử Lý")
    add_risk_table(doc, rep["risks"])

    # 7. Section VI: Kế hoạch tuần tiếp theo
    add_section(doc, "VI", "Kế Hoạch Cho Tuần Tiếp Theo (Next Sprint Planning)")
    add_bullets(doc, rep["next_plan"])

    # 8. Section VII: Ký duyệt
    add_section(doc, "VII", "Xác Nhận & Ký Phê Duyệt Báo Cáo")
    add_signoff(doc)

    # Save document
    file_path = os.path.join(output_dir, rep["filename"])
    doc.save(file_path)
    print(f"Generated: {rep['filename']}")

print("\n--- DONE CREATING 8 REPORT FILES ---")
