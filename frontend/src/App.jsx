import { motion, MotionConfig } from 'framer-motion'
import {
  ShieldCheck,
  Fingerprint,
  ScanLine,
  ArrowUpRight,
  FileSearch,
  Layers3,
  LockKeyhole,
  Cpu,
  ArrowRight,
} from 'lucide-react'
import './App.css'
import AuditWorkspace from './AuditWorkspace'
import '@fontsource-variable/space-grotesk'
import '@fontsource-variable/inter'
import '@fontsource-variable/jetbrains-mono'
import './Crimson.css'

const features = [
  {
    icon: Fingerprint,
    number: '01',
    title: 'File Integrity',
    description:
      'Generate SHA-256 fingerprints and verify files against trusted references.',
  },
  {
    icon: FileSearch,
    number: '02',
    title: 'Metadata Intelligence',
    description:
      'Explore embedded file information and investigate digital content origins.',
  },
  {
    icon: ScanLine,
    number: '03',
    title: 'Shadow-AI Assessment',
    description:
      'Identify potential AI-related indicators using configurable security policies.',
  },
]

function App() {
  return (
    <MotionConfig reducedMotion="user">
    <div className="trustchain">
      <div className="ambient-glow" />

      <header className="navbar">
        <a className="brand" href="#">
          <ShieldCheck size={32} />
          <span>TRUST<span className="gradient-text">CHAIN</span></span>
        </a>

        <nav>
          <a href="#">Home</a>
          <a href="#capabilities">Capabilities</a>
          <a href="#architecture">Architecture</a>
        </nav>

        <a className="nav-button" href="#workspace">
          Audit Workspace <ArrowUpRight size={16} />
        </a>
      </header>

      <main>
        <section className="hero">
          <motion.div
            className="hero-content"
            initial={{ opacity: 0, y: 25 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
          >
            <div className="eyebrow">
              <span className="status-dot" />
              CONTENT SECURITY INTELLIGENCE
            </div>

            <h1>
              Trust the<br />
              <span className="gradient-text">evidence.</span>
              <br />
              Not just the content.
            </h1>

            <p className="hero-description">
              Investigate digital content provenance,
              verify file integrity and uncover potential
              Shadow-AI policy indicators through
              evidence-driven security analysis.
            </p>

            <div className="hero-actions">
              <a className="primary-button" href="#workspace">
                Launch Security Audit
                <ArrowRight size={19} />
              </a>

              <a className="secondary-button" href="#capabilities">
                Explore capabilities
              </a>
            </div>

            <div className="security-note">
              <LockKeyhole size={15} />
              Local-first architecture | Evidence-driven analysis
            </div>
          </motion.div>

          <div className="hero-visual" aria-hidden="true">
            <div className="visual-grid" />
            <div className="orb-glow" />
            <div className="orbit orbit-one" />
            <div className="orbit orbit-two" />
            <div className="orbit orbit-three" />

            <motion.div
              className="security-orb"
              animate={{ y: [0, -12, 0] }}
              transition={{
                duration: 6,
                repeat: Infinity,
                ease: 'easeInOut',
              }}
            >
              <ShieldCheck size={100} strokeWidth={1} />
            </motion.div>

            <div className="floating-label label-one">
              <Fingerprint size={18} />
              SHA-256
            </div>

            <div className="floating-label label-two">
              <Layers3 size={18} />
              PROVENANCE
            </div>

            <div className="floating-label label-three">
              <Cpu size={18} />
              POLICY ENGINE
            </div>
          </div>
        </section>

        <section className="technology-strip">
          <span>SHA-256 CRYPTOGRAPHY</span>
          <span>METADATA FORENSICS</span>
          <span>SECURE INGESTION</span>
          <span>POLICY ANALYSIS</span>
        </section>

        <section id="capabilities" className="section">
          <div className="section-label">01 / CAPABILITIES</div>

          <h2>
            Beyond conventional
            <span className="gradient-text"> file analysis.</span>
          </h2>

          <p className="section-description">
            A unified approach to investigating digital
            content and its security evidence.
          </p>

          <div className="feature-grid">
            {features.map((feature) => (
              <motion.article
                className="feature-card"
                key={feature.number}
                initial={{ opacity: 0, y: 24 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.2 }}
                transition={{
                  duration: 0.55,
                  delay: (Number(feature.number) - 1) * 0.1
                }}
                whileHover={{ y: -6 }}
              >
                <div className="feature-top">
                  <feature.icon size={30} />
                  <span>{feature.number}</span>
                </div>

                <h3>{feature.title}</h3>
                <p>{feature.description}</p>
              </motion.article>
            ))}
          </div>
        </section>

        <section id="architecture" className="section">
          <div className="section-label">02 / ARCHITECTURE</div>
          <h2>Built around <span className="gradient-text">evidence.</span></h2>

          <div className="architecture-flow">
            {[
              'Secure Ingestion',
              'Hash & Metadata',
              'Policy Assessment',
              'Audit Evidence',
            ].map((item, index) => (
              <div className="flow-item" key={item}>
                <span>0{index + 1}</span>
                <strong>{item}</strong>
              </div>
            ))}
          </div>
        </section>

      <AuditWorkspace />
      </main>

      <footer>
        <span>TRUSTCHAIN | Information Security</span>
        <span>Maira Tehreem & Noor Fatima</span>
      </footer>
    </div>
    </MotionConfig>
  )
}

export default App