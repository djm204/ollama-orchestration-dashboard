import './Header.css'

interface HeaderProps {
  onCreate?: () => void
}

export default function Header({ onCreate }: HeaderProps) {
  return (
    <header className="header">
      <div className="header-content">
        <div className="header-title">
          <h1>Ollama Orchestrator</h1>
          <p>Manage your Ollama instances</p>
        </div>
        {onCreate && (
          <button className="btn-primary" onClick={onCreate}>
            + New Instance
          </button>
        )}
      </div>
    </header>
  )
}
