import { Settings2, RotateCcw, Lock } from 'lucide-react'

const FORMATS = ['.pdf', '.docx', '.pptx', '.txt', '.png', '.jpg', '.jpeg']

const RULES = [
  ['SA-001', 'AI tool metadata'],
  ['SA-002', 'Filename indicators'],
  ['SA-003', 'Restricted tool references'],
  ['SA-004', 'AI generation settings'],
  ['SA-005', 'AI declaration'],
  ['SA-006', 'Chatbot leftovers'],
]

const LEVELS = [
  ['low', 'Low', 'Restricted tool references only'],
  ['standard', 'Standard', 'All six policy rules'],
  ['custom', 'Custom', 'Select individual policy rules'],
]

export const defaultPreferences = {
  formats: FORMATS,
  sensitivity: 'standard',
  rules: RULES.map(([id]) => id),
  report_format: 'json',
}

const KEY = 'trustchain-scan-preferences'

export function loadPreferences() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY))
    if (!saved) return defaultPreferences

    const formats = FORMATS.filter(f => saved.formats?.includes(f))
    const rules = RULES.map(([id]) => id)
      .filter(id => saved.rules?.includes(id))

    return {
      formats: formats.length ? formats : FORMATS,
      sensitivity: LEVELS.some(([id]) => id === saved.sensitivity)
        ? saved.sensitivity : 'standard',
      rules: rules.length ? rules : defaultPreferences.rules,
      report_format: 'json',
    }
  } catch {
    return defaultPreferences
  }
}

export function savePreferences(value) {
  try {
    localStorage.setItem(KEY, JSON.stringify(value))
  } catch {
    // Settings remain available for the current session.
  }
}

export default function ScanSettings({ value, onChange, disabled, section = "policy" }) {
  const isCustom = value.sensitivity === 'custom'
  const activeRules = value.sensitivity === 'standard'
    ? RULES.map(([id]) => id)
    : value.sensitivity === 'low'
      ? ['SA-003']
      : value.rules

  function toggle(key, item) {
    const current = value[key]
    const next = current.includes(item)
      ? current.filter(entry => entry !== item)
      : [...current, item]

    if (next.length) onChange({ ...value, [key]: next })
  }

  if (section === "formats") {
    return (
      <section className="panel scan-settings scan-formats-panel">
      <div className="settings-group">
        <h4>Allowed file formats</h4>
        <div className="settings-formats">
          {FORMATS.map(format => (
            <label key={format}>
              <input type="checkbox"
                checked={value.formats.includes(format)}
                disabled={disabled ||
                  (value.formats.length === 1 && value.formats.includes(format))}
                onChange={() => toggle('formats', format)} />
              {format.slice(1).toUpperCase()}
            </label>
          ))}
        </div>
        <p className="muted settings-note">
          At least one format must remain selected.
        </p>
      </div>

      <div className="settings-group">
        <h4>Mandatory security checks</h4>
        <div className="settings-locked">
          {['Secure file validation', 'SHA-256 fingerprinting',
            'Metadata extraction'].map(name => (
            <div key={name}><Lock size={15} /> {name}</div>
          ))}
        </div>
        <p className="muted settings-note">
          These checks remain enabled for every audit.
        </p>
      </div>
      </section>
    )
  }

  return (
    <section className="panel scan-settings">
      <div className="settings-heading">
        <h3><Settings2 size={19} /> Scan configuration</h3>
        <button type="button" className="settings-reset"
          disabled={disabled}
          onClick={() => onChange(defaultPreferences)}>
          <RotateCcw size={15} /> Reset
        </button>
      </div>

      <h4>Policy sensitivity</h4>
      <p className="muted">Choose how Shadow-AI policy rules are applied.</p>

      <div className="choices">
        {LEVELS.map(([id, name, description]) => (
          <label key={id} className={value.sensitivity === id ? 'on' : ''}>
            <input type="radio" name="sensitivity"
              checked={value.sensitivity === id}
              disabled={disabled}
              onChange={() => onChange({ ...value, sensitivity: id })} />
            <span><b>{name}</b>{description}</span>
          </label>
        ))}
      </div>

      <div className="settings-group">
        <h4>Active policy rules ({activeRules.length}/6)</h4>
        <div className="settings-rules">
          {RULES.map(([id, name]) => (
            <label key={id}>
              <input type="checkbox"
                checked={activeRules.includes(id)}
                disabled={disabled || !isCustom ||
                  (activeRules.length === 1 && activeRules.includes(id))}
                onChange={() => toggle('rules', id)} />
              <span><b>{id}</b> {name}</span>
            </label>
          ))}
        </div>
        <p className="muted settings-note">
          {isCustom
            ? 'Select at least one policy rule.'
            : 'Rules are automatically selected for this sensitivity level.'}
        </p>
      </div>
    </section>
  )
}
