import type { ButtonHTMLAttributes, ReactNode } from 'react'

export function FloatingDock(props: { children: ReactNode; className?: string; ariaLabel?: string }) {
  return (
    <div className={`oa-floating-dock ${props.className || ''}`} role="toolbar" aria-label={props.ariaLabel}>
      {props.children}
    </div>
  )
}

export function FloatingDockCapsule(props: { children: ReactNode; className?: string }) {
  return <div className={`oa-dock-capsule ${props.className || ''}`}>{props.children}</div>
}

export function FloatingDockButton({
  active,
  className,
  children,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { active?: boolean }) {
  return (
    <button
      type="button"
      className={`oa-dock-btn ${active ? 'active' : ''} ${className || ''}`}
      {...rest}
    >
      {children}
    </button>
  )
}
