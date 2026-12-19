"""Append to a small native Word document without starting Word or a background service."""
import os,re,tempfile,threading,zipfile
from html import escape
from datetime import datetime
from xml.etree import ElementTree as ET
from utils.paths import DATA

BOOK=DATA/"Elara Notes.docx"
LOCK=threading.Lock()
NS="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DOC="word/document.xml"
HEADER='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
TYPES=HEADER+'''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'''
RELS=HEADER+'''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'''

def para(text,size=24,heading=False):
    content='<w:br/>'.join('<w:t xml:space="preserve">'+escape(line)+'</w:t>' for line in text.split('\n'))
    before=180 if heading else 0
    keep='<w:keepNext/>' if heading else ''
    bold='<w:b/>' if heading else ''
    return f'''<w:p><w:pPr>{keep}<w:spacing w:before="{before}" w:after="120" w:line="264" w:lineRule="auto"/></w:pPr>
<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>{bold}<w:sz w:val="{size}"/></w:rPr>{content}</w:r></w:p>'''

def append(text,folder=None):
    target=BOOK if folder is None else folder/BOOK.name
    text=text.strip()
    if not text or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]",text):
        raise ValueError("Enter a note without control characters.")
    stamp=datetime.now().astimezone().strftime("%d %B %Y, %I:%M:%S %p")
    entry=para(stamp,30,True)+para(text)
    with LOCK:
        if target.is_symlink():
            raise ValueError("Linked notebook blocked.")
        old=target.stat() if target.exists() else None
        with tempfile.NamedTemporaryFile(dir=target.parent,suffix=".tmp",delete=False) as f:
            temp=f.name
        try:
            with zipfile.ZipFile(temp,"w",zipfile.ZIP_DEFLATED) as out:
                if old:
                    with zipfile.ZipFile(target) as original:
                        xml=original.read(DOC).decode("utf-8")
                        for part in original.infolist():
                            if part.filename!=DOC:
                                out.writestr(part,original.read(part))
                    if "xmlns:w=" not in xml or "</w:body>" not in xml:
                        raise ValueError("Unexpected Word format. Your notebook is unchanged.")
                    end=xml.rfind("</w:body>")
                    section=xml.rfind("<w:sectPr",0,end)
                    if section>xml.rfind("</w:p>",0,end):
                        end=section
                    xml=xml[:end]+entry+xml[end:]
                else:
                    out.writestr("[Content_Types].xml",TYPES)
                    out.writestr("_rels/.rels",RELS)
                    xml=HEADER+f'<w:document xmlns:w="{NS}"><w:body>'+para("Elara Notes",36,True)+entry+'''<w:sectPr>
<w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:bottom="1440" w:left="1440" w:right="1440"/></w:sectPr></w:body></w:document>'''
                ET.fromstring(xml)
                out.writestr(DOC,xml)
            if old:
                if target.stat().st_mtime_ns!=old.st_mtime_ns:
                    raise ValueError("Notebook changed. Please retry.")
                os.replace(temp,target)
            else:
                os.rename(temp,target)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
    return stamp
