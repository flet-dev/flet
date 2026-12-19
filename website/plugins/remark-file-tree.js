/**
 * Remark plugin that renders ```tree code blocks as a <FileTree> MDX component.
 *
 * The block holds a plain-text tree, as `tree` prints it, so it stays readable
 * on GitHub:
 *
 *     my_app/
 *     ├── pyproject.toml   # the app's settings (1)!
 *     └── src/
 *         └── main.py      # the app
 *
 *     1. A longer note, with [links](../publish/index.md).
 *
 * Each level is indented by 4 characters (`├── `, `│   ` or spaces). Text after
 * ` # ` is a note, shown next to the entry. A note may end with `(N)!`, or be
 * only that: the entry then gets a marker that opens item N of the numbered
 * list after the tree, as in annotated code blocks. That list is removed from
 * the page. An entry is a folder when its name ends with `/` or when entries are
 * nested under it.
 *
 * Runs before `remark-code-annotations`, which would otherwise take the `(N)!`
 * markers of a tree as code annotations.
 */

const { renderListItem, isBoundary } = require("./remark-code-annotations");

const PREFIX_RE = /^[│├└─|`\s]*/;
const NOTE_RE = /^(.*?)\s+#\s?(.*)$/;
const ANNOTATION_RE = /\s*\((\d+)\)!$/;

function parseTree(code) {
  const rows = [];
  for (const line of code.split("\n")) {
    if (!line.trim()) continue;
    const prefix = line.match(PREFIX_RE)[0];
    const rest = line.slice(prefix.length).trimEnd();
    const match = NOTE_RE.exec(rest);
    const name = (match ? match[1] : rest).trim();
    let note = match ? match[2].trim() : "";
    const row = { depth: Math.floor(prefix.length / 4), name };
    const annotation = ANNOTATION_RE.exec(note);
    if (annotation) {
      row.annotation = parseInt(annotation[1], 10);
      note = note.slice(0, annotation.index).trim();
    }
    row.note = note;
    rows.push(row);
  }

  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    const next = rows[i + 1];
    row.folder = row.name.endsWith("/") || (next !== undefined && next.depth > row.depth);
    row.name = row.name.replace(/\/$/, "");
    row.last = !hasNextSibling(rows, i, row.depth);
    // For each ancestor level 1..depth-1, whether its line continues past this row.
    row.guides = [];
    for (let level = 1; level < row.depth; level++) {
      row.guides.push(hasNextSibling(rows, i, level));
    }
  }
  return rows;
}

/** Whether a row at `depth` follows row `i` before the tree leaves that level. */
function hasNextSibling(rows, i, depth) {
  for (let j = i + 1; j < rows.length; j++) {
    if (rows[j].depth < depth) return false;
    if (rows[j].depth === depth) return true;
  }
  return false;
}

/**
 * Fills `annotationHtml` of the rows with an annotation from the numbered lists
 * that follow `siblings[start - 1]`, up to the next heading, code block or rule.
 * Returns the indexes of the lists it used.
 */
function collectAnnotations(rows, siblings, start) {
  const needed = new Map(rows.filter((r) => r.annotation).map((r) => [r.annotation, r]));
  const used = new Set();
  for (let j = start; j < siblings.length && needed.size > 0; j++) {
    const sibling = siblings[j];
    if (isBoundary(sibling)) break;
    if (sibling.type !== "list" || !sibling.ordered) continue;
    const first = sibling.start || 1;
    sibling.children.forEach((item, k) => {
      const row = needed.get(first + k);
      if (!row) return;
      row.annotationHtml = renderListItem(item);
      needed.delete(first + k);
      used.add(j);
    });
  }
  for (const row of needed.values()) delete row.annotation;
  return used;
}

function parseTitle(meta) {
  const match = meta && meta.match(/title="([^"]+)"/);
  return match ? match[1] : null;
}

function transform(parent) {
  if (!Array.isArray(parent.children)) return;
  const consumed = new Set();
  parent.children = parent.children.map((node, i) => {
    if (node.type !== "code" || node.lang !== "tree") return node;
    const rows = parseTree(node.value);
    collectAnnotations(rows, parent.children, i + 1).forEach((j) => consumed.add(j));
    const attributes = [{ type: "mdxJsxAttribute", name: "rows", value: JSON.stringify(rows) }];
    const title = parseTitle(node.meta);
    if (title) attributes.push({ type: "mdxJsxAttribute", name: "title", value: title });
    return { type: "mdxJsxFlowElement", name: "FileTree", attributes, children: [] };
  });
  parent.children = parent.children.filter((_, i) => !consumed.has(i));
  parent.children.forEach(transform);
}

module.exports = function remarkFileTree() {
  return transform;
};

module.exports.parseTree = parseTree;
