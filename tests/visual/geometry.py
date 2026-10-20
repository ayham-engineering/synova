"""Geometry and accessibility checks on a rendered page, in place of most pixel references.

Each check reads the page as a browser lays it out and returns what it found wrong, so a failure names the element.
They replace whole-page and section screenshots (ui-redesign, 2026-10-20): a screenshot fails on any sub-pixel
shift and costs megabytes of git history per regeneration, while these fail only on a defect a reader would meet.

- overflow: the page never scrolls sideways, and no element pokes out of the viewport unless it sits inside its own
  scrolling region (tables and the heatmap scroll inside a wrapper).
- clipped: no text box hides part of its own text (overflow hidden with content larger than the box).
- targets: every control is at least 24x24 CSS px (WCAG 2.5.8), counting the label a checkbox or radio sits in;
  a link inside a sentence is exempt, as the rule allows.
- focus: tabbing reaches each control with an outline at least 2px wide whose colour holds 3:1 against what is
  behind it (WCAG 2.4.7 and 1.4.11).
- contrast: every element that holds text has a colour holding 4.5:1 against its effective background (3:1 for
  large text), WCAG 1.4.3.
"""

from __future__ import annotations

from typing import Any

# Shared colour maths, injected into each script that needs it.
_COLOUR = """
const parse = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return [0,0,0,0];
  const p = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
const over = (top, under) => { const a = top[3]; return [0,1,2].map(i => top[i]*a + under[i]*(1-a)).concat([1]); };
const surface = el => { const stack = []; for (let n = el; n; n = n.parentElement) stack.push(parse(getComputedStyle(n).backgroundColor));
  let c = parse(getComputedStyle(document.documentElement).backgroundColor); if (c[3] === 0) c = [255,255,255,1];
  for (let i = stack.length - 1; i >= 0; i--) c = over(stack[i], c); return c; };
const lum = rgb => { const l = rgb.slice(0,3).map(v => { v /= 255; return v <= 0.03928 ? v/12.92 : ((v+0.055)/1.055) ** 2.4; });
  return 0.2126*l[0] + 0.7152*l[1] + 0.0722*l[2]; };
const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05); };
"""

_OVERFLOW = """() => {
  const view = document.documentElement.clientWidth;
  const scrolls = el => { for (let a = el.parentElement; a; a = a.parentElement) {
      const o = getComputedStyle(a).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden' || o === 'clip') return true; } return false; };
  const out = [...document.querySelectorAll('body *')].filter(el => {
      if (el.closest('.sr-only')) return false;
      const r = el.getBoundingClientRect(); if (!r.width || !r.height) return false;
      return (r.right > view + 1 || r.left < -1) && !scrolls(el); })
    .slice(0, 8).map(el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + '.' + String(el.className).split(' ')[0]);
  return {page: document.documentElement.scrollWidth - view, out};
}"""

_CLIPPED = """() => [...document.querySelectorAll('h1,h2,h3,h4,p,li,td,th,dt,dd,label,button,a,span,figcaption,legend,summary')]
  .filter(el => { if (el.closest('.sr-only, svg') || el.classList.contains('w')) return false; const s = getComputedStyle(el);
    if (s.display === 'none' || s.visibility === 'hidden') return false;
    const hides = ['hidden','clip'].includes(s.overflowX) || ['hidden','clip'].includes(s.overflowY);
    return hides && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1); })
  .slice(0, 8).map(el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + ' "' + el.textContent.trim().slice(0, 30) + '"')"""

_TARGETS = """() => {
  const found = [];
  for (const el of document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[tabindex]:not([tabindex="-1"])')) {
    const s = getComputedStyle(el), r = el.getBoundingClientRect();
    if (!r.width || !r.height || s.visibility === 'hidden' || el.closest('.sr-only')) continue;
    if (s.opacity === '0' || (r.width <= 1 && r.height <= 1)) continue;  // a visually hidden input; its label is the target
    let w = r.width, h = r.height;
    const label = el.closest('label') || (el.id ? document.querySelector('label[for="' + el.id + '"]') : null);
    if (label) { const l = label.getBoundingClientRect(); w = Math.max(w, l.width); h = Math.max(h, l.height); }
    if (w >= 24 && h >= 24) continue;
    const parent = el.parentElement;
    const inSentence = el.tagName === 'A' && s.display === 'inline' && parent && parent.textContent.trim().length > el.textContent.trim().length;
    if (inSentence) continue;
    found.push(el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + '.' + String(el.className).split(' ')[0] + ' ' + w.toFixed(1) + 'x' + h.toFixed(1));
  }
  return found.slice(0, 8);
}"""

_FOCUSED = "() => {" + _COLOUR + """
  const el = document.activeElement; if (!el || el === document.body) return null;
  // A visually hidden input shows its focus on the box that stands for it: its choice, segment, drop zone or tab label.
  const hidden = el.tagName === 'INPUT' && (getComputedStyle(el).opacity === '0' || el.getBoundingClientRect().width <= 1);
  const host = hidden ? (el.closest('.choice, .seg, .dropzone') || document.querySelector('label[for="' + el.id + '"]') || el) : el;
  const s = getComputedStyle(host);
  const name = el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + '.' + String(el.className).split(' ')[0];
  if (s.outlineStyle === 'none' || parseFloat(s.outlineWidth) < 2) return {name, ok: false, why: 'no outline'};
  const r = ratio(parse(s.outlineColor), surface(host.parentElement || host));
  return {name, ok: r >= 3, why: 'outline ' + r.toFixed(2) + ':1'};
}"""

_CONTRAST = "() => {" + _COLOUR + """
  const bad = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('svg, .sr-only, [hidden], [aria-hidden="true"]') || ['SCRIPT','STYLE','OPTION'].includes(el.tagName)) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const s = getComputedStyle(el); const r = el.getBoundingClientRect();
    if (!r.width || !r.height || s.visibility === 'hidden' || parseFloat(s.opacity) < 1) continue;
    if (el.closest('input:disabled, button:disabled, .btn[aria-disabled="true"]')) continue;  // inactive controls are exempt (1.4.3)
    const size = parseFloat(s.fontSize), bold = parseInt(s.fontWeight, 10) >= 700;
    const need = (size >= 24 || (bold && size >= 18.66)) ? 3 : 4.5;
    const c = ratio(over(parse(s.color), surface(el)), surface(el));
    if (c < need) bad.push(el.tagName.toLowerCase() + '.' + String(el.className).split(' ')[0] + ' "' + el.textContent.trim().slice(0, 24) + '" ' + c.toFixed(2) + ':1');
  }
  return bad.slice(0, 8);
}"""


def overflow(page: Any) -> dict[str, Any]:
    return page.evaluate(_OVERFLOW)


def clipped(page: Any) -> list[str]:
    return page.evaluate(_CLIPPED)


def small_targets(page: Any) -> list[str]:
    return page.evaluate(_TARGETS)


def unfocused_stops(page: Any, stops: int = 60) -> list[str]:
    """Tab through the page from the top; every stop must show a focus outline that holds 3:1."""
    page.evaluate("document.activeElement && document.activeElement.blur()")
    failures: list[str] = []
    for _ in range(stops):
        page.keyboard.press("Tab")
        focused = page.evaluate(_FOCUSED)
        if focused and not focused["ok"]:
            failures.append(f"{focused['name']}: {focused['why']}")
    return sorted(set(failures))[:8]


def low_contrast_text(page: Any) -> list[str]:
    return page.evaluate(_CONTRAST)
