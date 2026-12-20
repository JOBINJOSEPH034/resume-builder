const BLOCKED = new Set([
  'SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'EMBED', 'APPLET',
  'FORM', 'INPUT', 'BUTTON', 'LINK', 'META', 'BASE',
  'SVG', 'MATH', 'TEMPLATE', 'NOSCRIPT',
]);
const URL_ATTRS = new Set(['href', 'src', 'xlink:href', 'formaction', 'action']);
const UNSAFE_SCHEME = /^(?:javascript|vbscript|data):/i;
const UNSAFE_STYLE = /expression\s*\(|javascript:|vbscript:|url\s*\(/i;

export function sanitizeResumeHtml(value = '') {
  if (typeof window === 'undefined' || !value) return '';
  const doc = new DOMParser().parseFromString(String(value), 'text/html');
  doc.body.querySelectorAll('*').forEach(node => {
    if (BLOCKED.has(node.tagName)) {
      node.remove();
      return;
    }
    [...node.attributes].forEach(attribute => {
      const name = attribute.name.toLowerCase();
      const content = attribute.value.replace(/\s+/g, '');
      if (
        name.startsWith('on') ||
        name === 'srcdoc' ||
        name === 'srcset' ||
        (URL_ATTRS.has(name) && UNSAFE_SCHEME.test(content)) ||
        (name === 'style' && UNSAFE_STYLE.test(attribute.value))
      ) {
        node.removeAttribute(attribute.name);
      }
    });
  });
  return doc.body.innerHTML;
}
