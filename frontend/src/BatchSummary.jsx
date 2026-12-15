import { Copy, FileCheck, TriangleAlert } from 'lucide-react'

export default function BatchSummary({ batch }) {
  const summary = batch.summary

  const rejected = [
    ...batch.rejected,
    ...batch.results
      .filter(r => r.scan_status === 'rejected')
      .map(r => ({
        filename: r.filename,
        reason: r.warnings?.join(' ') || 'File rejected',
      })),
  ]

  const metrics = [
    ['Total files', summary.total_files],
    ['Accepted', summary.accepted_files],
    ['Rejected', summary.rejected_files],
    ['Partial audits', summary.partial_files],
    ['Flagged files', summary.flagged_files],
    ['Duplicate groups', summary.duplicate_groups],
    ['Duplicate copies', summary.duplicate_copies],
    ['Integrity mismatches', summary.integrity_mismatches],
  ]

  return (
    <section className="panel batch-summary">
      <h3><FileCheck size={20} /> Batch audit summary</h3>
      <p className="muted">Audit status: {batch.status}</p>

      <div className="batch-metrics">
        {metrics.map(([label, value]) => (
          <div key={label}>
            <b>{value}</b>
            <span>{label}</span>
          </div>
        ))}
      </div>

      {batch.duplicates.length > 0 && (
        <div className="settings-group">
          <h3><Copy size={18} /> Exact duplicate files</h3>

          {batch.duplicates.map(group => (
            <div className="batch-evidence" key={group.sha256}>
              <b>{group.count} identical files</b>
              {group.files.map(file => (
                <p key={file.file_id}>{file.filename}</p>
              ))}
              <code>{group.sha256}</code>
            </div>
          ))}
        </div>
      )}

      {rejected.length > 0 && (
        <div className="settings-group">
          <h3><TriangleAlert size={18} /> Rejected files</h3>
          {rejected.map((file, i) => (
            <div className="batch-evidence" key={i}>
              <b>{file.filename}</b>
              <p className="muted">{file.reason}</p>
            </div>
          ))}
        </div>
      )}

      {batch.warnings.length > 0 && (
        <div className="settings-group">
          <h4>Audit warnings</h4>
          {batch.warnings.map((warning, i) => (
            <p className="muted" key={i}>{warning}</p>
          ))}
        </div>
      )}

      <button type="button" className="btn small"
        onClick={() => {
          const url = URL.createObjectURL(new Blob(
            [JSON.stringify(batch, null, 2)],
            { type: 'application/json' }
          ))
          const link = document.createElement('a')
          link.href = url
          link.download = 'trustchain-batch-report.json'
          link.click()
          setTimeout(() => URL.revokeObjectURL(url), 2000)
        }}>
        Download batch JSON
      </button>
    </section>
  )
}
