import type { ReactNode } from "react";

/** The window's top bar: sits under the traffic lights and drags the window. */
export default function TitleBar({ title, subtitle, children }: { title: string; subtitle?: string; children?: ReactNode }) {
  return (
    <header className="titlebar" data-tauri-drag-region>
      <div className="titlebar-text" data-tauri-drag-region>
        <span className="titlebar-title">{title}</span>
        {subtitle && <span className="titlebar-sub">{subtitle}</span>}
      </div>
      <div className="titlebar-actions">
        <span className="badge" title="Early version: expect rough edges">Alpha</span>
        {children}
      </div>
    </header>
  );
}
