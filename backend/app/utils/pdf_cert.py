"""
Pembuatan dokumen sertifikat (PDF A4 lanskap) yang memuat QR Code verifikasi.

Tata letak dibagi menjadi tiga zona yang tidak saling tumpang tindih:
  1. Kepala   : logo, nama institusi, judul SERTIFIKAT
  2. Isi      : nama peserta dan keterangan kegiatan (teks dibungkus otomatis)
  3. Kaki     : tanda tangan penerbit (tengah) dan QR Code verifikasi (kanan)

Logo institusi bersifat opsional: letakkan file PNG/JPG di backend/static/
(atau atur LOGO_PATH di .env). Jika tidak ada, sertifikat dibuat tanpa logo.
"""
import io
import os
import re
from datetime import datetime

import qrcode
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus',
         'September', 'Oktober', 'November', 'Desember']

NAVY = HexColor('#1f3b6e')
GOLD = HexColor('#b8912f')
GOLD_SOFT = HexColor('#e6d3a3')
CREAM = HexColor('#fbf8f1')
GREY = HexColor('#5b5b5b')
INK = HexColor('#1a1a1a')


def _tgl(value):
    """'2026-03-02T08:00', '2026-11-22T18:57:44.26972' -> '2 Maret 2026'"""
    if not value:
        return '-'
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', str(value))
    if not m:
        return str(value)
    y, mo, d = (int(x) for x in m.groups())
    try:
        datetime(y, mo, d)
    except ValueError:
        return str(value)
    return f'{d} {BULAN[mo - 1]} {y}'


def _esc(text):
    return (str(text or '-').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def _qr_image(url):
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=1)
    qr.add_data(url)
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image(fill_color='black', back_color='white').save(buf, format='PNG')
    buf.seek(0)
    return ImageReader(buf)


def _fit_size(c, text, font, max_size, max_width, min_size=14):
    size = max_size
    while size > min_size and c.stringWidth(text, font, size) > max_width:
        size -= 0.5
    return size


def _paragraph(c, html, style, x_center, y_top, width):
    """Gambar paragraf terpusat yang dibungkus otomatis; kembalikan y di bawahnya."""
    p = Paragraph(html, style)
    _, h = p.wrap(width, 200 * mm)
    p.drawOn(c, x_center - width / 2, y_top - h)
    return y_top - h


def _ornamen_sudut(c, x, y, sx, sy, size=16 * mm):
    """Ornamen siku emas di setiap sudut bingkai (sx, sy = arah +1/-1)."""
    c.setStrokeColor(GOLD)
    c.setLineWidth(2.2)
    c.line(x, y, x + sx * size, y)
    c.line(x, y, x, y + sy * size)
    c.setLineWidth(0.8)
    c.line(x + sx * 3 * mm, y + sy * 3 * mm, x + sx * size * 0.7, y + sy * 3 * mm)
    c.line(x + sx * 3 * mm, y + sy * 3 * mm, x + sx * 3 * mm, y + sy * size * 0.7)
    c.setFillColor(GOLD)
    c.circle(x + sx * 3 * mm, y + sy * 3 * mm, 0.9 * mm, stroke=0, fill=1)


def build_certificate_pdf(cert: dict, verify_url: str, institusi: str, penerbit_nama: str,
                          logo_path: str = None) -> bytes:
    buf = io.BytesIO()
    W, H = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle(f"Sertifikat - {cert.get('nama_peserta', '')}")
    c.setAuthor(institusi)

    # ---------------- Latar & bingkai ----------------
    c.setFillColor(CREAM)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.rect(0, 0, W, 7 * mm, stroke=0, fill=1)            # pita bawah
    c.rect(0, H - 7 * mm, W, 7 * mm, stroke=0, fill=1)    # pita atas
    c.setFillColor(GOLD)
    c.rect(0, 7 * mm, W, 1.2 * mm, stroke=0, fill=1)
    c.rect(0, H - 8.2 * mm, W, 1.2 * mm, stroke=0, fill=1)

    m = 13 * mm
    c.setStrokeColor(NAVY); c.setLineWidth(1.4)
    c.rect(m, m, W - 2 * m, H - 2 * m)
    c.setStrokeColor(GOLD_SOFT); c.setLineWidth(0.6)
    c.rect(m + 2.5 * mm, m + 2.5 * mm, W - 2 * m - 5 * mm, H - 2 * m - 5 * mm)
    k = m + 5 * mm
    _ornamen_sudut(c, k, H - k, 1, -1)
    _ornamen_sudut(c, W - k, H - k, -1, -1)
    _ornamen_sudut(c, k, k, 1, 1)
    _ornamen_sudut(c, W - k, k, -1, 1)

    cx = W / 2

    # ---------------- Ukur isi dulu, lalu letakkan di tengah ruang yang tersedia ----------------
    ada_logo = bool(logo_path and os.path.exists(logo_path))
    L = 24 * mm
    nama = str(cert.get('nama_peserta') or '-')
    gaya = ParagraphStyle('isi', fontName='Helvetica', fontSize=12.5, leading=18,
                          alignment=TA_CENTER, textColor=GREY)
    mulai, selesai = _tgl(cert.get('waktu_mulai')), _tgl(cert.get('waktu_selesai'))
    tanggal = mulai if mulai == selesai else f'{mulai} s.d. {selesai}'
    isi = (f'atas partisipasinya sebagai Asisten Praktikum pada kegiatan '
           f'<font name="Helvetica-Bold" color="#1f3b6e">{_esc(cert.get("nama_kegiatan"))}</font> '
           f'yang dilaksanakan di {_esc(cert.get("nama_lokasi"))} pada {tanggal}.')
    p_isi = Paragraph(isi, gaya)
    _, h_isi = p_isi.wrap(190 * mm, 200 * mm)
    ket = str(cert.get('keterangan') or '').strip()
    p_ket, h_ket = None, 0
    if ket:
        gaya_ket = ParagraphStyle('ket', parent=gaya, fontName='Helvetica-Oblique', fontSize=10.5, leading=14)
        p_ket = Paragraph(_esc(ket[:160]), gaya_ket)
        _, h_ket = p_ket.wrap(170 * mm, 200 * mm)
        h_ket += 3 * mm

    tinggi = ((L + 6 * mm) if ada_logo else 0) + 15 * mm + 11 * mm + 15 * mm + 13 * mm + h_isi + h_ket
    batas_atas = H - 22 * mm
    batas_bawah = m + 9 * mm + 44 * mm          # tepi atas zona kaki (+ jarak napas)
    y = batas_atas - max(0, (batas_atas - batas_bawah - tinggi) / 2)

    # ---------------- Kepala ----------------
    if ada_logo:
        c.drawImage(ImageReader(logo_path), cx - L / 2, y - L, L, L, preserveAspectRatio=True, mask='auto')
        y -= L + 6 * mm

    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 12)
    y -= 3 * mm
    c.drawCentredString(cx, y, institusi.upper())
    y -= 15 * mm

    c.setFont('Times-Bold', 42)
    judul = 'S E R T I F I K A T'
    c.drawCentredString(cx, y, judul)
    tw = c.stringWidth(judul, 'Times-Bold', 42)
    c.setStrokeColor(GOLD); c.setLineWidth(1)
    for sgn in (-1, 1):
        x0 = cx + sgn * (tw / 2 + 6 * mm)
        c.line(x0, y + 5 * mm, x0 + sgn * 22 * mm, y + 5 * mm)
        c.setFillColor(GOLD)
        c.circle(x0, y + 5 * mm, 0.9 * mm, stroke=0, fill=1)
    y -= 11 * mm

    c.setFillColor(GREY); c.setFont('Helvetica', 11.5)
    c.drawCentredString(cx, y, 'Diberikan kepada')
    y -= 15 * mm

    # ---------------- Isi ----------------
    size = _fit_size(c, nama, 'Times-BoldItalic', 36, W - 90 * mm)
    c.setFillColor(INK); c.setFont('Times-BoldItalic', size)
    c.drawCentredString(cx, y, nama)
    lw = max(c.stringWidth(nama, 'Times-BoldItalic', size) / 2 + 12 * mm, 60 * mm)
    c.setStrokeColor(GOLD); c.setLineWidth(0.9)
    c.line(cx - lw, y - 4.5 * mm, cx + lw, y - 4.5 * mm)
    y -= 13 * mm

    p_isi.drawOn(c, cx - 95 * mm, y - h_isi)
    y -= h_isi
    if p_ket:
        p_ket.drawOn(c, cx - 85 * mm, y - h_ket)
        y -= h_ket

    # ---------------- Kaki ----------------
    dasar = m + 9 * mm                       # garis dasar zona kaki

    # QR Code (kanan)
    q = 30 * mm
    qx = W - m - 9 * mm - q
    c.setFillColor(white); c.setStrokeColor(GOLD_SOFT); c.setLineWidth(0.6)
    c.rect(qx - 2 * mm, dasar - 2 * mm, q + 4 * mm, q + 4 * mm, fill=1)
    c.drawImage(_qr_image(verify_url), qx, dasar, q, q)
    c.setFillColor(GREY); c.setFont('Helvetica', 7)
    c.drawCentredString(qx + q / 2, dasar + q + 4.5 * mm, 'Pindai untuk verifikasi keaslian')

    # Tanda tangan penerbit (tengah)
    sx = cx
    c.setFillColor(GREY); c.setFont('Helvetica', 9.5)
    c.drawCentredString(sx, dasar + 27 * mm, f"Diterbitkan pada {_tgl(cert.get('created_at'))}")
    c.drawCentredString(sx, dasar + 22 * mm, 'Penerbit Sertifikat,')
    c.setStrokeColor(INK); c.setLineWidth(0.6)
    c.line(sx - 32 * mm, dasar + 6 * mm, sx + 32 * mm, dasar + 6 * mm)
    c.setFillColor(INK); c.setFont('Helvetica-Bold', 10.5)
    c.drawCentredString(sx, dasar + 1.5 * mm, str(penerbit_nama or '-'))


    c.showPage()
    c.save()
    return buf.getvalue()