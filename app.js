const stages = [
  ["YouTube Ad", "Click-to-WhatsApp CTA to the AskEva nurse number", "#db5862"],
  ["AskEva DIY Bot Intake", "Capture name, phone, city and nursing skills", "#18a058"],
  ["Inbound Webhook", "Real-time AskEva event trigger", "#059669"],
  ["Attribute Mapping", "Normalize contact data and apply role, area and skill tags", "#315efb"],
  ["Contact DB + Sheet", "Mirror contact records to AskEva and Google Sheets", "#d8a21a"],
  ["Shared Team Inbox", "Lead stages, owner assignment and conversation context", "#0284c7"],
  ["Broadcast & Drip", "Template follow-ups and no-reply reminders", "#10b981"],
  ["WA Form + Media", "Certificate uploads and media URL capture", "#15803d"],
  ["Tag Checklist", "Consent, availability, geography and background status", "#0d9488"],
  ["Customer Bot Intake", "Care type, hours and priority from family leads", "#22c55e"],
  ["Webhook to Match API", "Rank candidates and write top matches as tags", "#7c3aed"],
  ["Live Agent Handoff", "Recruiter screening, references and AI notes", "#d97706"],
  ["Template Confirmation", "Lock assigned case and notify nurse and family", "#16a34a"],
  ["Shift Sheet + Alerts", "Roster shifts and fallback alerts", "#059669"],
  ["Check-in & Escalation", "Daily check-ins, CSAT and incident routing", "#db5862"],
  ["KB + Sidecar APIs", "SOP knowledge and optional ambulance, lab, Rx and doctor services", "#9333ea"]
];

const navItems = ["Overview", "Nurses", "Cases", "WhatsApp Inbox", "Schedules", "Reports", "WhatsApp"];

const viewData = {
  Nurses: {
    title: "Nurse directory",
    description: "Review nurse availability, verification status and assigned cases.",
    columns: ["Nurse", "Skills", "Area", "Availability", "Status"],
    rows: [
      ["Priya Menon", "ICU, post-op", "South", "Full-time", "Verified"],
      ["Anita Sharma", "Elder care", "Central", "Weekdays", "Verified"],
      ["Farah Khan", "Pediatrics", "West", "On call", "Review"],
      ["Deepa Iyer", "Wound care", "East", "Part-time", "Verified"]
    ]
  },
  Cases: {
    title: "Care cases",
    description: "Track open care requests from intake through assignment.",
    columns: ["Case", "Patient", "Care needs", "Owner", "Status"],
    rows: [
      ["HC-1048", "R. Krishnan", "ICU nursing", "Priya M.", "Matching"],
      ["HC-1049", "Meera Joshi", "Post-op care", "Support", "Intake"],
      ["HC-1050", "Fatima Khan", "Elder care", "Operations", "Confirmed"],
      ["HC-1051", "V. Rao", "Night nursing", "Priya M.", "Urgent"]
    ]
  },
  "WhatsApp Inbox": {
    title: "WhatsApp conversations",
    description: "Monitor leads and conversations across the AskEva intake journey.",
    columns: ["Contact", "Topic", "Owner", "Last update", "Status"],
    rows: [
      ["Anita Sharma", "Nurse registration", "Priya M.", "2 min ago", "Verified"],
      ["R. Krishnan", "Care for father", "Support", "8 min ago", "Matching"],
      ["Meera Joshi", "Post-op support", "Priya M.", "24 min ago", "Review"],
      ["Fatima Khan", "Night shift", "Operations", "1 hr ago", "Confirmed"]
    ]
  },
  Schedules: {
    title: "Shift schedule",
    description: "Review upcoming assignments and coverage across active cases.",
    columns: ["Date", "Shift", "Case", "Nurse", "Coverage"],
    rows: [
      ["20 Dec", "08:00-20:00", "HC-1048", "Priya Menon", "Confirmed"],
      ["20 Dec", "20:00-08:00", "HC-1050", "Deepa Iyer", "Confirmed"],
      ["21 Dec", "08:00-20:00", "HC-1051", "Unassigned", "Urgent"],
      ["21 Dec", "20:00-08:00", "HC-1049", "Farah Khan", "Pending"]
    ]
  },
  Reports: {
    title: "Operations reports",
    description: "Use the latest operational metrics to monitor service performance.",
    columns: ["Report", "Period", "Owner", "Updated", "Status"],
    rows: [
      ["Nurse fulfilment", "This week", "Operations", "Today", "Ready"],
      ["Care case ageing", "This month", "Support", "Today", "Ready"],
      ["WhatsApp conversion", "This week", "Growth", "Yesterday", "Ready"],
      ["Incident summary", "This month", "Quality", "Yesterday", "Review"]
    ]
  }
};

function App() {
  const [activeView, setActiveView] = React.useState("Overview");

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">+</div><span>CareFlow</span></div>
        <nav className="nav" aria-label="Primary navigation">
          {navItems.map(item => (
            <button
              key={item}
              type="button"
              onClick={() => setActiveView(item)}
              className={"nav-item "+(activeView === item ? "active" : "")}
              aria-current={activeView === item ? "page" : undefined}
            >
              {item}
            </button>
          ))}
        </nav>
        <div className="sidebar-foot"><div className="avatar">AM</div><span>Admin Manager</span></div>
      </aside>
      <main className="main">
        <header className="topbar">
          <h1>{activeView === "Overview" ? "Home Care Operations" : activeView}</h1>
          <div className="top-actions"><span className="status">AskEva source of record</span><span>⌕</span><span>•••</span></div>
        </header>
        {activeView === "Overview" ? (
          <Overview />
        ) : activeView === "WhatsApp" ? (
          <WhatsAppChannel />
        ) : (
          <DataView view={activeView} />
        )}
      </main>
    </div>
  );
}

function WhatsAppChannel() {
  const [askevaStatus, setAskevaStatus] = React.useState(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState("");
  const [step, setStep] = React.useState(0);
  const [method, setMethod] = React.useState("Official AskEva API");
  const [accountName, setAccountName] = React.useState("");
  const [tenantId, setTenantId] = React.useState("");
  const [environment, setEnvironment] = React.useState("Production");
  const [wabaId, setWabaId] = React.useState("");
  const [phoneNumber, setPhoneNumber] = React.useState("");
  const [apiBaseUrl, setApiBaseUrl] = React.useState("");
  const [authMethod, setAuthMethod] = React.useState("Bearer token");
  const [secretRef, setSecretRef] = React.useState("");
  const [secretConfigured, setSecretConfigured] = React.useState(false);
  const [verified, setVerified] = React.useState([]);
  const steps = ["Method","Account","Channel","API / webhook","Verify","Finish"];

  const loadStatus = React.useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/api/askeva/status");
      setAskevaStatus(await response.json());
    } catch (requestError) {
      setError("Could not load the AskEva integration status.");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => { loadStatus(); }, [loadStatus]);

  return (
    <div className="content">
      <section className="section-heading">
        <div>
          <h2>WhatsApp</h2>
          <p>Configure AskEva without creating a second WhatsApp provider.</p>
        </div>
      </section>
      <section className="wizard panel">
        <div className="wizard-status">
          <strong>AskEva setup wizard</strong>
          <span className="channel-status">{loading ? "Checking" : askevaStatus ? askevaStatus.status.replaceAll("_"," ") : "Unknown"}</span>
        </div>
        <div className="wizard-progress">
          {steps.map((label,index) => (
            <button type="button" key={label} onClick={() => setStep(index)} className={"wizard-step "+(index === step ? "active ":"")+ (index < step ? "complete":"")}>
              <span>{index + 1}</span>{label}
            </button>
          ))}
        </div>
        {error && <div className="channel-error" role="alert">{error}</div>}

        {step === 0 && <div className="wizard-page">
          <h3>Connection method</h3>
          {["Official AskEva API","AskEva outgoing webhook","Approved automation/export"].map(option => (
            <label className="wizard-radio" key={option}>
              <input type="radio" checked={method === option} onChange={() => setMethod(option)} />
              <span>{option}</span>
            </label>
          ))}
          <div className="wizard-help"><strong>AskEva menu to check:</strong> left sidebar → <b>Settings</b> or <b>Integration</b>, then Developer/API, Webhooks, Automation or Export. This location is <b>not yet confirmed</b> as an account-visible external API menu. The visible <b>Integration</b> cards are provider integrations (for example Exotel) and are not proof of a general WhatsApp CRM API.</div>
        </div>}

        {step === 1 && <div className="wizard-page">
          <h3>AskEva account</h3>
          <div className="wizard-fields">
            <label>Account/workspace name<input value={accountName} onChange={event => setAccountName(event.target.value)} /></label>
            <label>Tenant/organization ID, if documented<input value={tenantId} onChange={event => setTenantId(event.target.value)} /></label>
            <label>Environment<select value={environment} onChange={event => setEnvironment(event.target.value)}><option>Production</option><option>Sandbox</option></select></label>
          </div>
          <div className="wizard-help"><strong>AskEva menus/submenus:</strong><br/>• Account/workspace name and organization details: AskEva <b>Settings → Account/Profile/Organization</b>, if these items exist.<br/>• Plan/environment entitlement: AskEva <b>Subscription</b> (the provided screenshot confirms plan details, not API entitlement).<br/>• External API tenant/workspace ID: official AskEva <b>Developer/API activation</b> screen or AskEva support; not found in the public documentation/screens provided yet.</div>
        </div>}

        {step === 2 && <div className="wizard-page">
          <h3>WhatsApp channel</h3>
          <div className="wizard-fields">
            <label>WABA/channel ID, if supplied by AskEva or Meta<input value={wabaId} onChange={event => setWabaId(event.target.value)} /></label>
            <label>AskEva/WhatsApp display number<input value={phoneNumber} onChange={event => setPhoneNumber(event.target.value)} placeholder="+91..." /></label>
          </div>
          <div className="wizard-help"><strong>AskEva menus/submenus:</strong><br/>• Display number and live status: AskEva <b>Dashboard</b> header (the screenshot shows WABA 916381388636 and Status: Live).<br/>• WABA/phone/channel mapping: AskEva <b>Settings → WhatsApp Channel</b> or AskEva support, if these screens are available.<br/>• Meta WABA/phone-number ID: Meta WhatsApp Manager, only if your AskEva account owner has authorized access. Do not collect QR/session exports or passwords.</div>
        </div>}

        {step === 3 && <div className="wizard-page">
          <h3>{method === "Official AskEva API" ? "API details" : "Webhook / automation details"}</h3>
          {method === "Official AskEva API" ? <div className="wizard-fields">
            <label>Official send API base URL<input value={apiBaseUrl} onChange={event => setApiBaseUrl(event.target.value)} placeholder="https://backend.askeva.io/v1/message/send-message" /></label>
            <label>Authentication<select value={authMethod} onChange={event => setAuthMethod(event.target.value)}><option>Query parameter token</option><option>Bearer token</option><option>API key header</option><option>OAuth 2.0</option></select></label>
            <label>Secret name/reference (not the secret)<input value={secretRef} onChange={event => setSecretRef(event.target.value)} placeholder="ASKEVA_API_TOKEN" /></label>
            <label className="wizard-check"><input type="checkbox" checked={secretConfigured} onChange={event => setSecretConfigured(event.target.checked)} /> Secret is stored in the server secret manager/.env, not the browser.</label>
          </div> : <div className="wizard-fields">
            <label>CareFlow public HTTPS callback URL<input placeholder="https://careflow.example/api/askeva/webhook" /></label>
            <label>AskEva verify/signature secret reference<input value={secretRef} onChange={event => setSecretRef(event.target.value)} placeholder="ASKEVA_WEBHOOK_SECRET" /></label>
          </div>}
          <div className="wizard-help"><strong>What the provided PDF confirms:</strong><br/>• Send endpoint: <b>POST https://backend.askeva.io/v1/message/send-message?token=…</b><br/>• Authentication: token as the <b>token</b> query parameter<br/>• Header: <b>Content-Type: application/json</b><br/>• Template names/variables: AskEva <b>Manage Template</b><br/>• CRM/contact/lead read APIs and inbound/status webhook contracts are <b>not documented in the provided PDF</b>. AskEva <b>Settings → API Settings → Webhook Message Configurations / Webhook Report Configurations</b> may be relevant, but exact payload/signature contracts must be confirmed.</div>
        </div>}

        {step === 4 && <div className="wizard-page">
          <h3>Verification</h3>
          {["AskEva contract confirmed","Authentication/tenant tested","Read contact/lead lookup tested","Conversation/message history tested","Webhook verification tested"].map(item => (
            <label className="wizard-check" key={item}><input type="checkbox" checked={verified.includes(item)} onChange={event => setVerified(current => event.target.checked ? [...current,item] : current.filter(value => value !== item))} />{item}</label>
          ))}
          <div className="wizard-help"><strong>AskEva menus/submenus for test data:</strong> use <b>Chat → Live Chat/History</b> for a fictional conversation; <b>Contacts/Customers/Leads</b> for read/CRM fields; <b>Reports</b> for available exports/metrics; and AskEva official API/webhook test tools if enabled. Do not use real patient/health data for setup tests.</div>
        </div>}

        {step === 5 && <div className="wizard-page">
          <h3>Setup summary</h3>
          <dl className="wizard-summary"><dt>Method</dt><dd>{method}</dd><dt>Account</dt><dd>{accountName || "Not entered"}</dd><dt>Environment</dt><dd>{environment}</dd><dt>Channel number</dt><dd>{phoneNumber || "Not entered"}</dd><dt>Status</dt><dd>{askevaStatus ? askevaStatus.status : "Unknown"}</dd></dl>
          {verified.length < 5 && <div className="wizard-warning">Draft: complete official verification before live use.</div>}
        </div>}

        <div className="wizard-actions">
          <button type="button" className="secondary-button" onClick={() => setStep(value => Math.max(0,value-1))} disabled={step === 0}>Back</button>
          {step < steps.length-1 ? <button type="button" className="primary-button" onClick={() => setStep(value => Math.min(steps.length-1,value+1))}>Continue</button> : <button type="button" className="primary-button" disabled={verified.length < 5}>Save verified setup</button>}
        </div>
      </section>
    </div>
  );
}

function Overview() {
  const [selected, setSelected] = React.useState(10);
  const [filter, setFilter] = React.useState("All stages");
  const visible = stages.map((s, i) => ({ name:s[0], detail:s[1], color:s[2], id:i+1 }))
    .filter(s => filter === "All stages" || (filter === "Automation" ? [2,3,7,11,14,15,16].includes(s.id) : s.id === 16));
  const active = stages[selected];

  return (
    <div className="content">
      <section className="welcome">
        <div><h2>Operations overview</h2><p>Monitor the AskEva home-care lifecycle.</p></div>
        <span style={{color:"#687083",fontSize:13}}>Updated just now</span>
      </section>
      <section className="kpis">
        <Kpi label="Active nurses" value="248" trend="+12 this month" />
        <Kpi label="Open cases" value="36" trend="8 urgent" />
        <Kpi label="WhatsApp leads" value="184" trend="+18 today" />
        <Kpi label="Assigned this week" value="42" trend="91% fulfilment" />
      </section>
      <section className="panel">
        <div className="panel-head">
          <h3>AskEva lifecycle</h3>
          <div className="tabs">
            {["All stages","Automation","Sidecars"].map(t => <button key={t} onClick={() => setFilter(t)} className={"tab "+(filter===t?"active":"")}>{t}</button>)}
          </div>
        </div>
        <div className="flow">
          {visible.map(s => (
            <article key={s.id} onClick={() => setSelected(s.id-1)} className={"stage "+(selected===s.id-1?"selected":"")+(s.id===16?" optional":"")} style={{"--stage":s.color}}>
              <div className="stage-number">{String(s.id).padStart(2,"0")}</div>
              <h4>{s.name}</h4><p>{s.detail}</p>
            </article>
          ))}
        </div>
      </section>
      <section className="lower">
        <div className="panel">
          <div className="panel-head"><h3>Recent activity</h3><button className="tab">View all</button></div>
          <div className="table-wrap"><table><thead><tr><th>Contact</th><th>Stage</th><th>Owner</th><th>Status</th></tr></thead>
            <tbody>
              <tr><td>Anita Sharma</td><td>Nurse intake</td><td>Priya M.</td><td><span className="pill">Verified</span></td></tr>
              <tr><td>R. Krishnan</td><td>Customer intake</td><td>Support</td><td><span className="pill">Matching</span></td></tr>
              <tr><td>Meera Joshi</td><td>Tag checklist</td><td>Priya M.</td><td><span className="pill">Review</span></td></tr>
              <tr><td>Fatima Khan</td><td>Shift assigned</td><td>Operations</td><td><span className="pill">Confirmed</span></td></tr>
            </tbody>
          </table></div>
        </div>
        <aside className="panel detail">
          <div className="stage-number" style={{"--stage":active[2]}}>{String(selected+1).padStart(2,"0")}</div>
          <h3>{active[0]}</h3>
          <p>{active[1]}</p>
          <div className="detail-meta">
            <div><span>System</span><br />AskEva + Home Care sidecar</div>
            <div><span>Execution</span><br />{selected === 15 ? "Optional external service" : "Primary lifecycle flow"}</div>
          </div>
        </aside>
      </section>
    </div>
  );
}

function DataView({ view }) {
  const [query, setQuery] = React.useState("");
  const [liveMessages, setLiveMessages] = React.useState([]);
  const data = viewData[view];
  React.useEffect(() => {
    if (view !== "WhatsApp Inbox") return;
    let active = true;
    const read = url => fetch(url)
      .then(response => response.ok ? response.json() : Promise.reject(new Error(url)))
      .then(payload => payload.messages || []);
    const load = () => Promise.all([read("/api/askeva/messages"), read("/api/whatsapp/messages")])
      .then(lists => {
        if (active) setLiveMessages(lists.flat().sort((a, b) => b.received_at.localeCompare(a.received_at)));
      })
      .catch(() => {});
    load();
    const timer = setInterval(load, 5000);
    return () => { active = false; clearInterval(timer); };
  }, [view]);

  const rows = view === "WhatsApp Inbox"
    ? liveMessages.map(message => [
        message.name || message.phone || "Unknown",
        message.text || `[${message.message_type || "message"}]`,
        message.direction,
        message.status,
        new Date(message.received_at.replace(" ", "T") + "Z").toLocaleString()
      ])
    : data.rows;
  const columns = view === "WhatsApp Inbox"
    ? ["Contact", "Message", "Direction", "Status", "Updated"]
    : data.columns;
  const filteredRows = rows.filter(row => row.join(" ").toLowerCase().includes(query.toLowerCase()));

  return (
    <div className="content">
      <section className="section-heading">
        <div><h2>{data.title}</h2><p>{data.description}</p></div>
        <label className="search-field">
          <span className="sr-only">Search {view}</span>
          <input value={query} onChange={event => setQuery(event.target.value)} placeholder={`Search ${view.toLowerCase()}...`} />
        </label>
      </section>
      <section className="panel data-panel">
        <div className="table-wrap">
          <table>
            <thead><tr>{columns.map(column => <th key={column}>{column}</th>)}</tr></thead>
            <tbody>
              {filteredRows.map((row, rowIndex) => (
                <tr key={rowIndex}>{row.map((cell, cellIndex) => <td key={cellIndex}>{cellIndex === columns.length - 1 ? <span className="pill">{cell}</span> : cell}</td>)}</tr>
              ))}
              {filteredRows.length === 0 && <tr><td className="empty-row" colSpan={columns.length}>{view === "WhatsApp Inbox" ? "No live WhatsApp messages received yet." : "No matching records."}</td></tr>}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

function Kpi({label,value,trend}) {
  return <div className="kpi"><div className="kpi-label">{label}</div><div className="kpi-row"><strong className="kpi-value">{value}</strong><span className="trend">{trend}</span></div></div>;
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
