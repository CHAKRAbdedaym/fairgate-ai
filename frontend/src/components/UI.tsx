import React, { useEffect, useRef } from 'react';
import { AlertCircle, Loader2 } from 'lucide-react';
export function Badge({ value }: { value: string }) {
  return <span className={'badge ' + value}>{value.replaceAll('_', ' ')}</span>;
}
export function PageHeader({
  label,
  title,
  description,
  actions,
}: {
  label?: string;
  title: string;
  description: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="enterprise-heading">
      <div>
        <div className="overline">{label || 'FAIRGATE GOVERNANCE'}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions && <div className="action-row">{actions}</div>}
    </div>
  );
}
export function Panel({
  title,
  description,
  children,
  actions,
}: {
  title?: string;
  description?: string;
  children: React.ReactNode;
  actions?: React.ReactNode;
}) {
  return (
    <section className="panel enterprise-panel">
      {title && (
        <div className="panel-heading">
          <div>
            <h2>{title}</h2>
            {description && <p>{description}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}
export function Alert({ error }: { error: string }) {
  return error ? (
    <div role="alert" className="error-banner">
      <AlertCircle size={19} />
      <span>{error}</span>
    </div>
  ) : null;
}
export function Loading() {
  return (
    <div className="empty" role="status">
      <Loader2 className="spin" />
      <p>Loading workspace data…</p>
    </div>
  );
}
export function useDialogFocus(active: boolean) {
  useEffect(() => {
    if (!active) return;
    const previous = document.activeElement as HTMLElement;
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]');
    const nodes = () =>
      Array.from(
        dialog?.querySelectorAll<HTMLElement>(
          'button:not(:disabled),input:not(:disabled),textarea,select,a[href]',
        ) || [],
      );
    nodes()[0]?.focus();
    function trap(e: KeyboardEvent) {
      if (e.key !== 'Tab') return;
      const list = nodes();
      const first = list[0],
        last = list[list.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last?.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first?.focus();
      }
    }
    document.addEventListener('keydown', trap);
    return () => {
      document.removeEventListener('keydown', trap);
      previous?.focus();
    };
  }, [active]);
}
