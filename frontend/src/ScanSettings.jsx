import { Settings2, Lock } from 'lucide-react'
import './ScanSettings.css'

const formats = ['pdf', 'docx', 'txt', 'png', 'jpg', 'jpeg']

const rules = [
  ['SA-001', 'AI tool metadata'],
  ['SA-002', 'Filename indicators'],
  ['SA-003', 'Restricted tool references'],
]

export const defaultPreferences = {
  formats: formats.map(format => `.${format}`),
  sensitivity: 'standard',
  rules: rules.map(([id]) => id),
  report_format: 'json',
}

export default function ScanSettings({ value, onChange }) {

  function toggle(key, item) {
    const current = value[key]

    const next = current.includes(item)
      ? current.filter(entry => entry !== item)
      : [...current, item]

    if (!next.length) return

    onChange({ ...value, [key]: next })
  }

  return (
    <details className="scan-settings">
      <summary>
        <Settings2 size={21} />
        <div>
          <strong>Scan Configuration</strong>
          <small>Customize your security assessment</small>
        </div>
      </summary>

      <div className="scan-settings-body">

        <div className="settings-group">
          <h4>Accepted File Formats</h4>

          <div className="format-options">
            {formats.map(format => (
              <label key={format}>
                <input
                  type="checkbox"
                  checked={value.formats.includes(`.${format}`)}
                  onChange={() => toggle('formats', `.${format}`)}
                />
                {format.toUpperCase()}
              </label>
            ))}
          </div>
        </div>

        <div className="settings-group">
          <h4>Shadow-AI Heuristic Sensitivity</h4>

          <select
            value={value.sensitivity}
            onChange={event => onChange({
              ...value,
              sensitivity: event.target.value
            })}
          >
            <option value="low">
              Low — Restricted tool references
            </option>

            <option value="standard">
              Standard — All policy rules
            </option>

            <option value="custom">
              Custom — Select policy rules
            </option>
          </select>

          <small>
            Sensitivity controls heuristic rule selection,
            not AI detection confidence.
          </small>

          {value.sensitivity === 'custom' && (
            <div className="rule-options">
              {rules.map(([id, label]) => (
                <label key={id}>
                  <input
                    type="checkbox"
                    checked={value.rules.includes(id)}
                    onChange={() => toggle('rules', id)}
                  />
                  {id} — {label}
                </label>
              ))}
            </div>
          )}
        </div>

        <div className="settings-group">
          <h4>Mandatory Security Checks</h4>

          {[
            'File validation',
            'SHA-256 fingerprinting',
            'Metadata extraction'
          ].map(check => (
            <div className="locked-check" key={check}>
              <span>{check}</span>
              <Lock size={15} />
            </div>
          ))}
        </div>

        <div className="settings-group">
          <h4>Provenance and Reporting</h4>

          <div className="locked-check">
            <span>C2PA verification</span>
            <small>Integration pending</small>
          </div>

          <div className="locked-check">
            <span>AI content detection</span>
            <small>Integration pending</small>
          </div>

          <div className="locked-check">
            <span>Report format</span>
            <small>JSON</small>
          </div>

          <div className="locked-check">
            <span>PDF report</span>
            <small>Integration pending</small>
          </div>
        </div>

        <button
          type="button"
          className="secondary-button"
          onClick={() => onChange({
            ...defaultPreferences,
            formats: [...defaultPreferences.formats],
            rules: [...defaultPreferences.rules]
          })}
        >
          Restore Default Settings
        </button>

      </div>
    </details>
  )
}