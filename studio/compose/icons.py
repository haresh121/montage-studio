"""Flat 'sticker' icons drawn in SVG: thick ink outlines, flat fills, hard offset shadow (set in CSS).
All on a 100x100 viewBox. Colours use CSS vars so every style playbook recolours them.
"""
S = 'stroke="var(--ink-line,#111)" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"'
Y, O, W, R, G, B = "var(--icon-yellow,#ffc533)", "var(--accent)", "var(--icon-paper,#fbfaf6)", "var(--icon-red,#ff4a3d)", "var(--icon-green,#3ccf6e)", "var(--icon-blue,#3d7bff)"

ICONS = {
    "folder": f'<path d="M8 28h30l8 9h46v45H8z" fill="{Y}" {S}/><path d="M8 40h84" fill="none" {S}/>',
    "file": f'<path d="M24 8h36l18 18v66H24z" fill="{W}" {S}/><path d="M60 8v18h18M34 46h32M34 58h32M34 70h20" fill="none" {S}/>',
    "laptop": f'<rect x="18" y="20" width="64" height="44" rx="4" fill="{W}" {S}/><rect x="25" y="27" width="50" height="30" fill="{B}" {S}/><path d="M8 72h84l-6 10H14z" fill="{W}" {S}/>',
    "monitor": f'<rect x="10" y="14" width="80" height="54" rx="4" fill="{W}" {S}/><rect x="17" y="21" width="66" height="40" fill="{B}" {S}/><path d="M42 68l-4 14h24l-4-14M32 84h36" fill="none" {S}/>',
    "phone": f'<rect x="28" y="6" width="44" height="88" rx="8" fill="{W}" {S}/><rect x="34" y="16" width="32" height="60" fill="{B}" {S}/><circle cx="50" cy="85" r="3" fill="#111"/>',
    "cursor": f'<path d="M26 10l52 40-24 4 14 28-12 6-14-28-16 16z" fill="{W}" {S}/>',
    "bolt": f'<path d="M58 6L22 56h24l-8 38 40-54H54z" fill="{O}" {S}/>',
    "lock": f'<rect x="20" y="44" width="60" height="46" rx="6" fill="{Y}" {S}/><path d="M32 44V30a18 18 0 0136 0v14" fill="none" {S}/><circle cx="50" cy="64" r="6" fill="#111"/>',
    "star": f'<path d="M50 8l12 26 28 3-21 19 6 28-25-14-25 14 6-28-21-19 28-3z" fill="{Y}" {S}/>',
    "check": f'<circle cx="50" cy="50" r="40" fill="{G}" {S}/><path d="M30 52l14 14 26-30" fill="none" stroke="#111" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>',
    "cross": f'<circle cx="50" cy="50" r="40" fill="{R}" {S}/><path d="M34 34l32 32M66 34L34 66" fill="none" stroke="#111" stroke-width="9" stroke-linecap="round"/>',
    "warning": f'<path d="M50 10l42 76H8z" fill="{Y}" {S}/><path d="M50 38v22" fill="none" stroke="#111" stroke-width="8" stroke-linecap="round"/><circle cx="50" cy="72" r="5" fill="#111"/>',
    "play": f'<rect x="8" y="18" width="84" height="64" rx="8" fill="{O}" {S}/><path d="M42 36l24 14-24 14z" fill="{W}" {S}/>',
    "zip": f'<path d="M8 28h30l8 9h46v45H8z" fill="{Y}" {S}/><path d="M50 40v42" fill="none" {S}/><path d="M46 46h8M46 54h8M46 62h8M46 70h8" stroke="#111" stroke-width="4"/>',
    "cloud": f'<path d="M28 76h46a18 18 0 002-36 24 24 0 00-46-6 20 20 0 00-2 42z" fill="{W}" {S}/>',
    "chip": f'<rect x="24" y="24" width="52" height="52" rx="6" fill="{G}" {S}/><rect x="38" y="38" width="24" height="24" fill="#111"/>'
            + "".join(f'<path d="M{v} 10v14M{v} 76v14M10 {v}h14M76 {v}h14" {S} fill="none"/>' for v in (36, 50, 64)),
    "server": f'<rect x="16" y="12" width="68" height="22" rx="4" fill="{W}" {S}/><rect x="16" y="39" width="68" height="22" rx="4" fill="{W}" {S}/><rect x="16" y="66" width="68" height="22" rx="4" fill="{W}" {S}/>'
              + "".join(f'<circle cx="28" cy="{y}" r="4" fill="{G}"/>' for y in (23, 50, 77)),
    "battery": f'<rect x="10" y="30" width="74" height="40" rx="6" fill="{W}" {S}/><rect x="84" y="42" width="8" height="16" fill="#111"/><rect x="17" y="37" width="40" height="26" fill="{G}"/>',
    "wifi": f'<path d="M14 40a52 52 0 0172 0M26 54a34 34 0 0148 0M38 68a16 16 0 0124 0" fill="none" stroke="#111" stroke-width="8" stroke-linecap="round"/><circle cx="50" cy="80" r="6" fill="#111"/>',
    "gear": f'<path d="M44 8h12l3 12 10 4 10-7 9 9-7 10 4 10 12 3v12l-12 3-4 10 7 10-9 9-10-7-10 4-3 12H44l-3-12-10-4-10 7-9-9 7-10-4-10-12-3V44l12-3 4-10-7-10 9-9 10 7 10-4z" fill="{O}" {S}/><circle cx="50" cy="50" r="13" fill="{W}" {S}/>',
    "code": f'<rect x="8" y="16" width="84" height="68" rx="8" fill="#14161c" {S}/><path d="M36 38L24 50l12 12M64 38l12 12-12 12M56 34L44 66" fill="none" stroke="{G}" stroke-width="6" stroke-linecap="round"/>',
    "search": f'<circle cx="42" cy="42" r="26" fill="{W}" {S}/><path d="M62 62l24 24" stroke="#111" stroke-width="12" stroke-linecap="round"/>',
    "mail": f'<rect x="10" y="22" width="80" height="56" rx="6" fill="{W}" {S}/><path d="M12 26l38 28 38-28" fill="none" {S}/>',
    "user": f'<circle cx="50" cy="34" r="18" fill="{Y}" {S}/><path d="M16 90a34 34 0 0168 0z" fill="{B}" {S}/>',
    "chart": f'<path d="M12 88h76" {S} fill="none"/><rect x="20" y="52" width="14" height="36" fill="{B}" {S}/><rect x="43" y="32" width="14" height="56" fill="{O}" {S}/><rect x="66" y="14" width="14" height="74" fill="{G}" {S}/>',
    "globe": f'<circle cx="50" cy="50" r="40" fill="{B}" {S}/><path d="M10 50h80M50 10a60 60 0 010 80M50 10a60 60 0 000 80" fill="none" {S}/>',
    "money": f'<rect x="8" y="26" width="84" height="48" rx="6" fill="{G}" {S}/><circle cx="50" cy="50" r="13" fill="{W}" {S}/>',
    "heart": f'<path d="M50 86L14 50a20 20 0 0136-24 20 20 0 0136 24z" fill="{R}" {S}/>',
    "clock": f'<circle cx="50" cy="50" r="40" fill="{W}" {S}/><path d="M50 26v24l16 10" fill="none" stroke="#111" stroke-width="7" stroke-linecap="round"/>',
    "rocket": f'<path d="M50 6c18 14 24 38 18 62H32C26 44 32 20 50 6z" fill="{W}" {S}/><circle cx="50" cy="38" r="9" fill="{B}" {S}/><path d="M32 60L18 76l16-2M68 60l14 16-16-2M40 70l10 22 10-22z" fill="{O}" {S}/>',
}


def svg(name, color=None):
    body = ICONS.get(name)
    if body is None:
        raise KeyError(f"icon '{name}' not in the set: {', '.join(sorted(ICONS))}")
    style = f' style="--accent:{color}"' if color else ""
    return f'<svg viewBox="0 0 100 100" class="ico"{style}>{body}</svg>'
