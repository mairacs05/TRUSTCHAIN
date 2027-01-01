import { Check, X } from 'lucide-react'
import { ONLINE } from '../audit.js'
import { Reveal } from '../parts.jsx'
import Accuracy from './Accuracy.jsx'
import LiveScan from './LiveScan.jsx'
import Steps from './Steps.jsx'

const PARTS = [
  ['Origin and integrity', 45, 'Signature or trusted hash'],
  ['AI content', 30, 'What the AI models say'],
  ['AI tool traces', 25, 'What the six rules find'],
]

const CAN = [
  'Show who signed a file',
  'Find out if a signed file changed later',
  'Estimate how likely AI made it',
  'Find names and settings left by AI tools',
]

const CANNOT = [
  'Prove that the content is true',
  'Prove that AI made it. The result is an estimate',
  'Show where a file came from if it has no signature',
  'Find all AI text, especially if it was changed to sound human',
  'Check Urdu text, or English text under 60 words',
]

export default function HowItWorks() {
  return (
    <div className="wrap page">
      <div className="page-head">
        <h1>How it works</h1>
        <p className="muted">{ONLINE ? 'Six steps for every file.' : 'Six steps, all on your own computer.'}</p>
      </div>
      <Steps />

      <LiveScan />

      <section className="section">
        <div className="section-head">
          <h2>How the score is made</h2>
          <p>A check that could not run is left out. It never counts as zero.</p>
        </div>
        <Reveal className="weights">
          {PARTS.map(([name, weight, text]) => (
            <div key={name} style={{ flexGrow: weight }}>
              <b>{weight}%</b><h3>{name}</h3><p>{text}</p>
            </div>
          ))}
        </Reveal>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>How often is the AI check right?</h2>
          <p>Each tile is one test file the models had never seen. Raised red tiles are mistakes.</p>
        </div>
        <Accuracy />
        <p className="muted note">The AI pictures come from five generators and the AI text from ChatGPT (2023). Newer tools may be harder to spot.</p>
      </section>

      <section className="section">
        <div className="section-head"><h2>What it can and cannot do</h2></div>
        <Reveal className="limits">
          <div>
            <h3>It can</h3>
            <ul>{CAN.map(text => <li key={text}><Check size={20} aria-hidden="true" />{text}</li>)}</ul>
          </div>
          <div className="cannot">
            <h3>It cannot</h3>
            <ul>{CANNOT.map(text => <li key={text}><X size={20} aria-hidden="true" />{text}</li>)}</ul>
          </div>
        </Reveal>
      </section>
    </div>
  )
}
