import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import annotationStyles from "../AnnotatedCodeBlock/styles.module.css";
import styles from "./styles.module.css";

const KINDS = [
  [/\.(py|pyi)$/, "python"],
  [/\.dart$/, "dart"],
  [
    /\.(toml|ya?ml|json|lock|cfg|ini|gradle|kts|properties|plist|xml)$|^\.|^Taskfile/,
    "config",
  ],
  [/\.(md|mdx|txt|rst)$|^(README|LICENSE|CHANGELOG)/, "text"],
  [/\.(png|jpe?g|gif|svg|webp|ico|icns|mp3|wav|ogg|mp4|ttf|otf)$/, "asset"],
  [/\.(js|ts|jsx|tsx|css|html)$/, "web"],
];

function kindOf(row) {
  if (row.folder) return "folder";
  const base = row.name.split("/").pop();
  const match = KINDS.find(([re]) => re.test(base));
  return match ? match[1] : "file";
}

function Icon({ kind }) {
  const common = {
    width: 16,
    height: 16,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": true,
  };
  if (kind === "folder") {
    return (
      <svg {...common}>
        <path d="M3 7.5A2.5 2.5 0 0 1 5.5 5h3.2l2 2h7.8A2.5 2.5 0 0 1 21 9.5v7a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 16.5z" />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <path d="M14 3H7.5A2.5 2.5 0 0 0 5 5.5v13A2.5 2.5 0 0 0 7.5 21h9a2.5 2.5 0 0 0 2.5-2.5V8z" />
      <path d="M14 3v5h5" />
    </svg>
  );
}

/** Renders `text`, with `backticked` parts as inline code. */
function Note({ text }) {
  return text
    .split(/(`[^`]+`)/)
    .map((part, i) =>
      part.startsWith("`") && part.endsWith("`") && part.length > 1 ? (
        <code key={i}>{part.slice(1, -1)}</code>
      ) : (
        part
      ),
    );
}

function Marker({ num, open, onToggle }) {
  return (
    <button
      type="button"
      className={`${annotationStyles.marker} ${styles.marker}`}
      aria-label={`Note ${num}`}
      aria-expanded={open}
      onClick={(e) => {
        e.stopPropagation();
        onToggle(num, e.currentTarget);
      }}
    >
      <svg width="8" height="8" viewBox="0 0 10 10" aria-hidden="true">
        <path
          d="M5 1v8M1 5h8"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </svg>
    </button>
  );
}

export default function FileTree({ rows: rowsJson, title }) {
  const rows =
    typeof rowsJson === "string" ? JSON.parse(rowsJson) : rowsJson || [];
  const wrapperRef = useRef(null);
  const tooltipRef = useRef(null);
  const markerRef = useRef(null);
  const [active, setActive] = useState(null);
  const [position, setPosition] = useState({});

  const toggle = (num, marker) => {
    if (active === num) {
      setActive(null);
      return;
    }
    const wrapper = wrapperRef.current.getBoundingClientRect();
    const rect = marker.getBoundingClientRect();
    markerRef.current = marker;
    setPosition({
      top: rect.bottom - wrapper.top + 6,
      left: rect.left - wrapper.left,
      maxWidth: Math.min(420, wrapper.width),
    });
    setActive(num);
  };

  // Keeps the pop-up inside the tree's width.
  useLayoutEffect(() => {
    const tooltip = tooltipRef.current;
    if (!tooltip) return;
    const room = wrapperRef.current.clientWidth - tooltip.offsetWidth;
    const left = Math.max(0, Math.min(position.left, room));
    if (left !== position.left) setPosition({ ...position, left });
  }, [active, position]);

  // Closes the pop-up on a click outside it, or on Escape.
  useEffect(() => {
    if (active === null) return undefined;
    const onClick = (e) => {
      if (!tooltipRef.current?.contains(e.target)) setActive(null);
    };
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      setActive(null);
      markerRef.current?.focus();
    };
    document.addEventListener("click", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("click", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [active]);

  const activeRow =
    active === null ? null : rows.find((row) => row.annotation === active);

  return (
    <div ref={wrapperRef} className={styles.wrapper}>
      <figure className={styles.figure}>
        {title && <figcaption className={styles.title}>{title}</figcaption>}
        <div className={styles.scroller}>
          <div
            className={styles.tree}
            role="list"
            aria-label={title || "File tree"}
          >
            {rows.map((row, i) => {
              const kind = kindOf(row);
              return (
                <div
                  key={i}
                  role="listitem"
                  aria-level={row.depth + 1}
                  className={styles.row}
                >
                  <span className={styles.entry}>
                    {row.guides.map((continues, g) => (
                      <span
                        key={g}
                        className={continues ? styles.guideLine : styles.guide}
                      />
                    ))}
                    {row.depth > 0 && (
                      <span
                        className={row.last ? styles.elbowLast : styles.elbow}
                      />
                    )}
                    <span className={styles.content}>
                      <span className={styles.label}>
                        <span className={styles.icon} data-kind={kind}>
                          <Icon kind={kind} />
                        </span>
                        <span
                          className={
                            kind === "folder" ? styles.folderName : styles.name
                          }
                        >
                          {row.name}
                        </span>
                        {row.annotation && (
                          <Marker
                            num={row.annotation}
                            open={active === row.annotation}
                            onToggle={toggle}
                          />
                        )}
                      </span>
                      {row.note && (
                        <span className={styles.noteInline}>
                          <Note text={row.note} />
                        </span>
                      )}
                    </span>
                  </span>
                  {row.note ? (
                    <span className={styles.note}>
                      <Note text={row.note} />
                    </span>
                  ) : (
                    <span />
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </figure>
      {activeRow && (
        <div
          ref={tooltipRef}
          role="note"
          className={annotationStyles.tooltip}
          style={position}
          dangerouslySetInnerHTML={{ __html: activeRow.annotationHtml }}
        />
      )}
    </div>
  );
}
