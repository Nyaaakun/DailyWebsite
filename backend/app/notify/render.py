"""HTML layout for notification emails (inline styles, since mail clients ignore <style>)."""
from html import escape

FONT = "-apple-system,'Segoe UI','Noto Sans TC','Microsoft JhengHei',sans-serif"
MUTED = "#6b7280"
ACCENT = "#3b5b8c"


def e(s: str) -> str:
    return escape(s or "", quote=True)


def paragraphs(text: str, style: str = "") -> str:
    parts = [p.strip() for p in (text or "").split("\n\n") if p.strip()]
    return "".join(
        f'<p style="margin:0 0 12px;{style}">{e(p).replace(chr(10), "<br>")}</p>' for p in parts
    )


def link(url: str | None, label: str) -> str:
    if not url:
        return e(label)
    return f'<a href="{e(url)}" style="color:{ACCENT};text-decoration:none">{e(label)}</a>'


def page(title: str, subtitle: str, body: str, footer_url: str | None, footer_page: str) -> str:
    site = f'<a href="{e(footer_url)}" style="color:{MUTED}">打開網站</a>　' if footer_url else ""
    return f"""<!DOCTYPE html><html><body style="margin:0;padding:0;background:#f3f4f6">
<div style="max-width:640px;margin:0 auto;padding:24px 16px;font-family:{FONT};color:#1f2937;font-size:16px;line-height:1.8">
<div style="background:#ffffff;border-radius:8px;padding:28px 24px">
<h1 style="margin:0;font-size:22px;line-height:1.4">{e(title)}</h1>
<div style="margin:4px 0 8px;color:{MUTED};font-size:14px">{e(subtitle)}</div>
{body}
</div>
<div style="margin-top:16px;color:{MUTED};font-size:13px;line-height:1.6;text-align:center">
{site}不想再收到這封信：到網站的{e(footer_page)}頁按「已訂閱」取消訂閱。
</div>
</div></body></html>"""


def news_article(order: int, title: str, content: str, analysis: str,
                 sources: list[tuple[str, str]]) -> str:
    srcs = "、".join(link(url, name) for name, url in sources)
    return f"""<div style="border-top:1px solid #e5e7eb;padding-top:20px;margin-top:20px">
<h2 style="margin:0 0 8px;font-size:18px;line-height:1.5">{order}. {e(title)}</h2>
{paragraphs(content)}
<div style="background:#f5f7fb;border-left:3px solid {ACCENT};padding:12px 16px;margin:4px 0 12px;border-radius:0 6px 6px 0">
<div style="font-weight:600;color:{ACCENT};font-size:14px;margin-bottom:4px">觀點</div>
{paragraphs(analysis, "font-size:15px")}
</div>
<div style="color:{MUTED};font-size:13px">來源：{srcs}</div>
</div>"""


def anime_item(title: str, episode: str, platforms: list[tuple[str, str | None]]) -> str:
    plats = "、".join(link(url, name) for name, url in platforms) or "台灣平台未確認"
    return f"""<div style="border-top:1px solid #e5e7eb;padding:12px 0">
<div style="font-weight:600">{e(title)}</div>
<div style="font-size:14px"><span style="color:{ACCENT};font-weight:600">{e(episode)}</span>
<span style="color:{MUTED}">　{plats}</span></div>
</div>"""


def acg_item(when: str, title: str, meta: str, url: str | None) -> str:
    from urllib.parse import urlsplit

    domain = f'<div style="font-size:12px;color:{MUTED}">官網：{e(urlsplit(url).hostname or "")}</div>' if url else ""
    return f"""<div style="border-top:1px solid #e5e7eb;padding:12px 0">
<div style="font-size:14px;color:{ACCENT};font-weight:600">{e(when)}</div>
<div style="font-weight:600">{link(url, title)}</div>{domain}
<div style="font-size:14px;color:{MUTED}">{e(meta)}</div>
</div>"""
