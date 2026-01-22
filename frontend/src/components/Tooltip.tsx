import { useState } from 'react'
import './Tooltip.css'

interface TooltipProps {
  content: string
  children: React.ReactNode
}

export default function Tooltip({ content, children }: TooltipProps) {
  const [show, setShow] = useState(false)

  return (
    <div className="tooltip-wrapper">
      <span
        onMouseEnter={() => setShow(true)}
        onMouseLeave={() => setShow(false)}
        className="tooltip-trigger"
      >
        {children}
      </span>
      {show && (
        <div className="tooltip-content">
          {content}
        </div>
      )}
    </div>
  )
}
