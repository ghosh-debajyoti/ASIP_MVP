import React from 'react'
import { Link } from 'react-router-dom'
import {
  Shield,
  Lock,
  Cloud,
  Eye,
  Database,
  Key,
  Trash2,
  FileText,
  Mail,
  AlertTriangle,
  CheckCircle2,
  ArrowLeft,
  ExternalLink,
  Cpu,
  Layers,
  HelpCircle,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { Badge } from '../components/ui/Badge'

export const PrivacyPolicy: React.FC = () => {
  const { isAuthenticated } = useAuth()

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-900 font-sans flex flex-col">
      {/* Top Public Header */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur-md border-b border-slate-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3 group">
            <div className="w-9 h-9 rounded-xl bg-cws-navy flex items-center justify-center shadow-subtle group-hover:scale-105 transition-transform">
              <svg viewBox="0 0 24 24" className="w-5 h-5 text-white fill-current">
                <circle cx="12" cy="6.2" r="2.6" />
                <circle cx="17" cy="9.1" r="2.6" />
                <circle cx="17" cy="14.9" r="2.6" />
                <circle cx="12" cy="17.8" r="2.6" />
                <circle cx="7" cy="14.9" r="2.6" />
                <circle cx="7" cy="9.1" r="2.6" />
                <circle cx="12" cy="12" r="2" fill="#F2C94C" />
              </svg>
            </div>
            <div>
              <div className="text-sm font-bold text-slate-900 tracking-tight flex items-center gap-2">
                <span>CWS SMART ARCHIVE</span>
                <span className="hidden sm:inline-block text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                  Privacy Policy
                </span>
              </div>
              <div className="text-[11px] text-slate-500 font-medium">Centre for Wildlife Studies</div>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-medium hover:bg-slate-800 transition-colors shadow-xs"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Back to Dashboard</span>
              </Link>
            ) : (
              <Link
                to="/login"
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-medium hover:bg-slate-800 transition-colors shadow-xs"
              >
                <span>Sign In</span>
              </Link>
            )}
          </div>
        </div>
      </header>

      {/* Hero Banner */}
      <section className="bg-white border-b border-slate-200 py-10 sm:py-12">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-4">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 text-xs font-medium border border-slate-200">
            <Shield className="w-3.5 h-3.5 text-cws-navy" />
            <span>Official Transparency & Privacy Disclosure</span>
          </div>

          <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 tracking-tight">
            Privacy Policy
          </h1>

          <p className="text-sm sm:text-base text-slate-600 leading-relaxed max-w-3xl">
            This document discloses how the <strong>CWS SMART ARCHIVE</strong> platform collects, processes,
            encrypts, stores, and protects user account information, Google Drive media files, and computer
            vision analysis records.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2 text-xs text-slate-500">
            <span className="flex items-center gap-1 font-medium text-slate-700">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              Effective Date: November 2026
            </span>
            <span>·</span>
            <span>Platform Version: 1.0 (Production)</span>
            <span>·</span>
            <span>Operated by: Centre for Wildlife Studies (CWS)</span>
          </div>
        </div>
      </section>

      {/* Main Content Body */}
      <main className="flex-1 max-w-4xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 sm:py-10 space-y-10">
        {/* Table of Contents Navigation Card */}
        <div className="p-4 sm:p-5 rounded-2xl bg-white border border-slate-200 shadow-card space-y-3">
          <div className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5 text-cws-navy" />
            <span>Table of Contents</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1.5 text-xs text-slate-600">
            <a href="#section-1" className="hover:text-cws-navy transition-colors">1. Purpose & Application Scope</a>
            <a href="#section-2" className="hover:text-cws-navy transition-colors">2. Firebase Authentication & Account Data</a>
            <a href="#section-3" className="hover:text-cws-navy transition-colors">3. Google Drive OAuth 2.0 Integration</a>
            <a href="#section-4" className="hover:text-cws-navy transition-colors">4. Media File & Metadata Processing</a>
            <a href="#section-5" className="hover:text-cws-navy transition-colors">5. Google Cloud Vision & AI Analysis</a>
            <a href="#section-6" className="hover:text-cws-navy transition-colors">6. Database Architecture & Cloud Security</a>
            <a href="#section-7" className="hover:text-cws-navy transition-colors">7. Token Encryption & Refresh Lifecycle</a>
            <a href="#section-8" className="hover:text-cws-navy transition-colors">8. Retention, Deletion & Disconnection</a>
            <a href="#section-9" className="hover:text-cws-navy transition-colors">9. Cookies & Client-Side Storage</a>
            <a href="#section-10" className="hover:text-cws-navy transition-colors">10. User Rights & Permissions</a>
            <a href="#section-11" className="hover:text-cws-navy transition-colors">11. Operational Confirmations Required</a>
            <a href="#section-12" className="hover:text-cws-navy transition-colors">12. Contact & Administrative Inquiries</a>
          </div>
        </div>

        {/* Section 1 */}
        <section id="section-1" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Layers className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              1. Purpose & Application Scope
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-3">
            <p>
              CWS SMART ARCHIVE is an intelligent wildlife media and metadata discovery platform developed
              for the <strong>Centre for Wildlife Studies (CWS)</strong>. The system facilitates the cataloging,
              scientific verification, and computer-vision-assisted species recognition of camera trap photography
              and conservation field imagery.
            </p>
            <p>
              This Privacy Policy applies to all users accessing the web application hosted at Vercel and
              the backend API hosted on Render. We process data strictly for organizational, scientific,
              and archive management purposes. We do not sell user data, engage in commercial behavioral tracking,
              or display third-party advertisements.
            </p>
          </div>
        </section>

        {/* Section 2 */}
        <section id="section-2" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Lock className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              2. Firebase Authentication & User Account Data
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-4">
            <p>
              User authentication is powered by <strong>Google Firebase Authentication</strong>. When an
              authorized user creates an account, signs in with email/password, or links their Google identity,
              the following data points are processed:
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
                    <th className="py-2.5 px-3 font-semibold">Data Attribute</th>
                    <th className="py-2.5 px-3 font-semibold">Storage Location</th>
                    <th className="py-2.5 px-3 font-semibold">Purpose</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  <tr>
                    <td className="py-2 px-3 font-mono text-slate-800">Email Address</td>
                    <td className="py-2 px-3">Firebase Auth & Neon PostgreSQL</td>
                    <td className="py-2 px-3">User login identity and communication.</td>
                  </tr>
                  <tr>
                    <td className="py-2 px-3 font-mono text-slate-800">Full Name</td>
                    <td className="py-2 px-3">Neon PostgreSQL (<code className="text-slate-700">users</code>)</td>
                    <td className="py-2 px-3">Display in audit logs, metadata attribution, and reviews.</td>
                  </tr>
                  <tr>
                    <td className="py-2 px-3 font-mono text-slate-800">Firebase UID</td>
                    <td className="py-2 px-3">Firebase Auth & Neon PostgreSQL</td>
                    <td className="py-2 px-3">Cryptographic identity linking and JWT session verification.</td>
                  </tr>
                  <tr>
                    <td className="py-2 px-3 font-mono text-slate-800">Role & Organization</td>
                    <td className="py-2 px-3">Neon PostgreSQL</td>
                    <td className="py-2 px-3">Role-based access control (Admin, Reviewer, Editor, Viewer).</td>
                  </tr>
                  <tr>
                    <td className="py-2 px-3 font-mono text-slate-800">Password</td>
                    <td className="py-2 px-3 text-emerald-700 font-medium">Firebase Auth Cloud Only</td>
                    <td className="py-2 px-3">Hashed securely by Google Firebase. Never received or stored by our PostgreSQL database.</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex items-start gap-2.5 text-xs">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
              <div>
                <strong>Zero Password Custody:</strong> Neither the FastAPI backend nor the Neon PostgreSQL
                database ever has access to plaintext user passwords. Authentication tokens (JWTs) are issued
                by Firebase upon successful credentials verification and sent in encrypted HTTP request headers.
              </div>
            </div>
          </div>
        </section>

        {/* Section 3 */}
        <section id="section-3" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Cloud className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              3. Google Drive OAuth 2.0 Integration & Permissions
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-4">
            <p>
              Users may voluntarily link their personal or organizational Google Drive account to import
              camera trap photos into the CWS Smart Archive.
            </p>
            <div>
              <div className="font-semibold text-slate-800 mb-1">Requested Google OAuth Scopes:</div>
              <ul className="list-disc pl-5 space-y-1 text-xs">
                <li><code className="text-slate-800 font-mono">https://www.googleapis.com/auth/drive.readonly</code>: Read-only access to browse files and retrieve image data for cataloging.</li>
                <li><code className="text-slate-800 font-mono">https://www.googleapis.com/auth/userinfo.email</code>: To associate the Drive connection with the user’s email address.</li>
                <li><code className="text-slate-800 font-mono">https://www.googleapis.com/auth/userinfo.profile</code>: To display account profile picture and user name in connection settings.</li>
                <li><code className="text-slate-800 font-mono">openid</code>: For standard OAuth 2.0 token exchange verification.</li>
              </ul>
            </div>
            <div className="p-3.5 bg-blue-50/70 border border-blue-200 rounded-xl text-xs space-y-1.5 text-slate-700">
              <div className="font-semibold text-cws-navy flex items-center gap-1.5">
                <Shield className="w-4 h-4 text-cws-navy" />
                <span>Zero File Modification Guarantee</span>
              </div>
              <p>
                Our integration operates exclusively on a <strong>read-only</strong> basis. CWS SMART ARCHIVE
                does not request and does not possess permission to upload, write, rename, move, delete, or
                modify any files, folders, or permissions in your Google Drive. Your original files remain
                in their original Drive folders untouched.
              </p>
            </div>
          </div>
        </section>

        {/* Section 4 */}
        <section id="section-4" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Eye className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              4. Media File & Metadata Processing
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-3">
            <p>
              When a user imports an image or indexes a Google Drive folder:
            </p>
            <ul className="list-disc pl-5 space-y-1 text-xs">
              <li><strong>Metadata Recorded:</strong> Drive file ID, file name, MIME type, byte size, Google web view URL, thumbnail URL, and creation/modification timestamps.</li>
              <li><strong>Field Attribution:</strong> Optional metadata provided by researchers, including photographer name, geographic reserve/sanctuary location, and conservation programme.</li>
              <li><strong>Transient Memory Streaming:</strong> When an image is analyzed by AI, the raw image bytes are streamed into backend server memory for transmission to Google Cloud Vision API and are immediately discarded from memory once analysis concludes. Images are not stored on local backend disk.</li>
            </ul>
          </div>
        </section>

        {/* Section 5 */}
        <section id="section-5" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Cpu className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              5. Google Cloud Vision & AI Processing
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-3">
            <p>
              CWS SMART ARCHIVE uses <strong>Google Cloud Vision API v1</strong> (and optional Google Gemini models)
              to automate wildlife identification.
            </p>
            <ul className="list-disc pl-5 space-y-1.5 text-xs">
              <li><strong>Analysis Features:</strong> Label detection, localized object bounds, and preliminary species suggestions (e.g. Tiger, Leopard, Asian Elephant, Hornbill).</li>
              <li><strong>Human-in-the-Loop Verification:</strong> AI-generated tags are marked as <code className="text-amber-800 bg-amber-50 px-1 py-0.5 rounded">pending</code> until human wildlife biologists (Editors, Reviewers, or Admins) manually approve, revise, or reject the classifications.</li>
              <li><strong>Sensitive Location Redaction:</strong> Assets flagged as restricted (<code className="text-rose-800 bg-rose-50 px-1 py-0.5 rounded">is_restricted = True</code>) are automatically blocked from transmission to external AI services to prevent exposure of sensitive endangered species locations or anti-poaching operations.</li>
              <li><strong>Budget Quota Controls:</strong> The system enforces an automated monthly request ceiling to prevent unauthorized high-frequency API usage.</li>
            </ul>
          </div>
        </section>

        {/* Section 6 */}
        <section id="section-6" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Database className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              6. Database Architecture & Cloud Infrastructure Security
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-4">
            <p>
              The application uses an enterprise-grade cloud architecture:
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
                <div className="font-semibold text-slate-800">Frontend Layer</div>
                <div className="text-slate-500 mt-1">Hosted on Vercel. Static React Single Page Application delivered over HTTPS with strict TLS encryption.</div>
              </div>
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
                <div className="font-semibold text-slate-800">Backend API</div>
                <div className="text-slate-500 mt-1">Hosted on Render. FastAPI service operating behind managed reverse proxy with automated SSL/TLS certificates.</div>
              </div>
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
                <div className="font-semibold text-slate-800">Database Layer</div>
                <div className="text-slate-500 mt-1">Hosted on Neon Serverless PostgreSQL with mandatory SSL connection parameters (<code className="font-mono">sslmode=require</code>).</div>
              </div>
            </div>
            <p className="text-xs text-slate-500">
              Network boundaries, CORS headers, and cross-origin controls restrict API access solely to the
              verified frontend domain.
            </p>
          </div>
        </section>

        {/* Section 7 */}
        <section id="section-7" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Key className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              7. OAuth Token Security, Encryption & Refresh Lifecycle
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-3">
            <p>
              Google OAuth credentials received by the backend undergo strict cryptographic safeguarding:
            </p>
            <ul className="list-disc pl-5 space-y-1.5 text-xs">
              <li><strong>Fernet Symmetric Encryption at Rest:</strong> All Google Drive OAuth access tokens and refresh tokens are encrypted at rest using Fernet (AES-128-CBC with HMAC-SHA256 authentication) before writing to the <code className="font-mono text-slate-800">drive_connections</code> database table.</li>
              <li><strong>Key Custody:</strong> Encryption keys (<code className="font-mono text-slate-800">ENCRYPTION_KEY</code> and <code className="font-mono text-slate-800">APP_SECRET_KEY</code>) are managed exclusively through secure backend server environment variables and are never committed to version control or accessible to client browsers.</li>
              <li><strong>Automated Token Refresh:</strong> Expired access tokens are refreshed by exchanging the encrypted refresh token directly with Google’s token endpoint. New tokens are re-encrypted and persisted back to PostgreSQL.</li>
              <li><strong>OAuth State Validation:</strong> Authorization flows utilize an HMAC-SHA256 signed state parameter with a 1-hour expiration window to prevent CSRF and account association tampering.</li>
            </ul>
          </div>
        </section>

        {/* Section 8 */}
        <section id="section-8" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Trash2 className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              8. Data Retention, Disconnection & Deletion
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-3">
            <p>
              Users retain full control over their connected third-party integrations:
            </p>
            <ul className="list-disc pl-5 space-y-1.5 text-xs">
              <li><strong>Account Disconnection:</strong> When a user clicks <em>Disconnect</em> in Settings, the backend actively revokes the token at <code className="font-mono text-slate-800">https://oauth2.googleapis.com/revoke</code> on Google’s identity servers and completely deletes the encrypted tokens from the database.</li>
              <li><strong>Retention of Indexed Metadata:</strong> Indexed wildlife metadata records, species tags, and verified facts remain preserved in the institutional archive database for continuous scientific research unless explicitly removed by an Administrator.</li>
              <li><strong>Account Deactivation:</strong> Administrators can deactivate or remove user access through the administrative interface without impacting existing verified wildlife records.</li>
            </ul>
          </div>
        </section>

        {/* Section 9 */}
        <section id="section-9" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              9. Cookies, Local Storage & Session State
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-3">
            <p>
              CWS SMART ARCHIVE does not employ advertising, affiliate, or third-party behavioral tracking cookies.
            </p>
            <ul className="list-disc pl-5 space-y-1 text-xs">
              <li><strong>Browser LocalStorage:</strong> Used exclusively to persist user layout preferences (e.g. <code className="font-mono text-slate-800">cws_pref_media_view</code>: grid vs. list view).</li>
              <li><strong>Firebase Session Tokens:</strong> Managed securely by the Google Firebase client SDK in local browser storage to keep authorized sessions active across page refreshes.</li>
            </ul>
          </div>
        </section>

        {/* Section 10 */}
        <section id="section-10" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              10. User Rights & Data Permissions
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-2">
            <p>
              Subject to applicable institutional and data protection guidelines, users and researchers have the right to:
            </p>
            <ul className="list-disc pl-5 space-y-1 text-xs">
              <li>Access and review account profile details and role assignments.</li>
              <li>Disconnect external cloud storage integrations at any time.</li>
              <li>Request correction of inaccurate personal or attribution records.</li>
              <li>Request the revocation of access permissions.</li>
            </ul>
          </div>
        </section>

        {/* Section 11 - Owner Confirmation Callout */}
        <section id="section-11" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <HelpCircle className="w-5 h-5 text-amber-600 shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              11. Operational Practices Requiring Owner Confirmation
            </h2>
          </div>
          <div className="bg-amber-50/60 border border-amber-200 rounded-2xl p-5 sm:p-6 text-xs sm:text-sm text-amber-900 leading-relaxed space-y-3">
            <div className="flex items-center gap-2 font-semibold text-amber-950">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
              <span>Items for Institutional Policy Ratification</span>
            </div>
            <p className="text-xs text-amber-800">
              In accordance with ethical disclosure guidelines, the technical team has identified the following
              organizational policies that require formal ratification by the Project Owner / Centre for Wildlife Studies leadership:
            </p>
            <ul className="list-disc pl-5 space-y-1.5 text-xs text-amber-850">
              <li><strong>Formal Statutory Framework:</strong> Confirmation of whether the platform is registered under India’s Digital Personal Data Protection (DPDP) Act 2023 or European GDPR for international research collaborators.</li>
              <li><strong>Long-Term Scientific Data Retention Schedule:</strong> Formal definition of whether raw camera trap metadata is retained indefinitely for scientific longitudinal ecological studies or subject to periodic purging.</li>
              <li><strong>Formal Data Protection Officer (DPO) Designation:</strong> Designation of a formal institutional legal contact if different from the technical administrator.</li>
            </ul>
          </div>
        </section>

        {/* Section 12 */}
        <section id="section-12" className="space-y-3 scroll-mt-20">
          <div className="flex items-center gap-2">
            <Mail className="w-5 h-5 text-cws-navy shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              12. Contact & Administrative Inquiries
            </h2>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 text-xs sm:text-sm text-slate-600 leading-relaxed space-y-3">
            <p>
              For privacy inquiries, data access requests, or questions regarding our Google Drive and Cloud Vision
              integrations, please contact the project administrator:
            </p>
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1 text-xs">
              <div className="font-semibold text-slate-900">Project Administrator & Technical Contact</div>
              <div>Debajyoti Ghosh</div>
              <div className="flex items-center gap-1.5 text-cws-navy font-medium mt-1">
                <Mail className="w-3.5 h-3.5" />
                <a href="mailto:debajyoti0607@gmail.com" className="hover:underline">
                  debajyoti0607@gmail.com
                </a>
              </div>
              <div className="text-slate-500 pt-1">
                Centre for Wildlife Studies (CWS), Bengaluru, Karnataka, India.
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Public Footer */}
      <footer className="bg-white border-t border-slate-200 py-8 text-xs text-slate-500">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-lg bg-cws-navy flex items-center justify-center">
              <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 text-white fill-current">
                <circle cx="12" cy="6.2" r="2.6" />
                <circle cx="17" cy="9.1" r="2.6" />
                <circle cx="17" cy="14.9" r="2.6" />
                <circle cx="12" cy="17.8" r="2.6" />
                <circle cx="7" cy="14.9" r="2.6" />
                <circle cx="7" cy="9.1" r="2.6" />
                <circle cx="12" cy="12" r="2" fill="#F2C94C" />
              </svg>
            </div>
            <span>© {new Date().getFullYear()} Centre for Wildlife Studies (CWS). All rights reserved.</span>
          </div>

          <div className="flex items-center gap-4">
            <Link to="/privacy-policy" className="font-medium text-slate-900 hover:text-cws-navy">
              Privacy Policy
            </Link>
            <span>·</span>
            {isAuthenticated ? (
              <Link to="/dashboard" className="text-slate-500 hover:text-slate-900">
                Dashboard
              </Link>
            ) : (
              <Link to="/login" className="text-slate-500 hover:text-slate-900">
                Sign In
              </Link>
            )}
          </div>
        </div>
      </footer>
    </div>
  )
}
