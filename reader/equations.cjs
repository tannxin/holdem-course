// 仅分割 marked 已转义的纯文本，不删换行和缩进，复制时仍可得到原公式。
const operator = /^(.*?)([ \t]*(?:=|&gt;|>|≈|≥|≤|→)[ \t]*)(.*)$/;
const continuation = /^()([ \t]*[+−][ \t]+)(.*)$/;

module.exports = function align(html) {
  return html.replace(/(<pre><code(?: [^>]*)?>)([\s\S]*?)(<\/code><\/pre>)/g,
    (block, open, body, close) => {
      if (/[<├└│]|_{3,}/.test(body)) return block;
      const lines = body.split("\n");
      if (lines.at(-1) === "") lines.pop();
      const rows = lines.map(line => line.match(continuation) || line.match(operator));
      if (rows.filter(Boolean).length < 2) return block;

      const cells = rows.map((row, i) => {
        if (!row) return '<span class="eq-note">' + lines[i] + '</span>';
        const [, lhs, op, rhs] = row;
        return '<span class="eq-left">' + lhs + '</span>' +
               '<span class="eq-op">' + op + '</span>' +
               '<span class="eq-right">' + rhs + '</span>';
      });
      return open + '<span class="eq-grid">' + cells.join("\n") +
        (body.endsWith("\n") ? "\n" : "") + '</span>' + close;
    });
};
