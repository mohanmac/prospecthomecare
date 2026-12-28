const navItems = [
  ["Today", "grid"], ["Inbox", "chat"], ["Enquiries", "pipeline"], ["Cases", "cases"],
  ["Nurses", "nurses"], ["Schedule", "calendar"], ["Payments", "payments"],
  ["Issues", "issues"], ["Campaigns", "campaign"], ["Insights", "insights"],
  ["Agent", "agent"], ["Settings", "settings"]
];

const iconMap = {
  grid:"▦", chat:"◫", pipeline:"⇥", cases:"▤", nurses:"♙", calendar:"▣",
  payments:"₹", issues:"!", campaign:"⌁", insights:"▥", agent:"✦", settings:"⚙"
};

const enquiries = [
  { stage:"New enquiry", count:18, names:["Mrs. Rao","Mr. Iyer","Unknown 98…"] },
  { stage:"Needs assessment", count:7, names:["Mr. Kumar","Mrs. Devi"] },
  { stage:"Quote sent", count:5, names:["Mrs. Rao","Mr. Shah"] },
  { stage:"Active care", count:3, names:["Fatima Khan"] },
  { stage:"Renewal due", count:2, names:["Mr. Rao"] },
];

function App() {
  const [active, setActive] = React.useState("Today");
  const [mobileOpen, setMobileOpen] = React.useState(false);
  return (
    <div className="app-shell">
      <aside className={"sidebar " + (mobileOpen ? "open":"")}>
        <div className="brand"><div className="brand-mark">+</div><div><strong>CareFlow</strong><span>Prospect Home Care</span></div></div>
        <nav aria-label="Primary navigation">
          {navItems.map(([label,key]) => (
            <button key={label} className={"nav-item " + (active === label ? "active":"")} onClick={() => {setActive(label); setMobileOpen(false);}}>
              <span className="nav-icon">{iconMap[key]}</span><span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-user"><div className="avatar">AM</div><div><strong>Admin Manager</strong><span>Coordinator</span></div></div>
      </aside>
      {mobileOpen && <button className="backdrop" aria-label="Close menu" onClick={() => setMobileOpen(false)} />}
      <main className="main">
        <header className="topbar">
          <button className="menu-button" onClick={() => setMobileOpen(true)}>☰</button>
          <div><h1>{active}</h1><p>{active === "Today" ? "Monday, 27 December" : "Prospect Home Care Services"}</p></div>
          <div className="top-actions"><button className="icon-button" aria-label="Search">⌕</button><button className="icon-button" aria-label="Notifications">♢</button><div className="top-avatar">AM</div></div>
        </header>
        {active === "Today" && <Today />}
        {active === "Inbox" && <Inbox />}
        {active === "Enquiries" && <EnquiryPipeline />}
        {active === "Cases" && <SimplePage title="Cases" description="Complete patient, family, care plan and service history." />}
        {active === "Nurses" && <SimplePage title="Nurses" description="Roster, skills, availability and performance." />}
        {active === "Schedule" && <SimplePage title="Schedule" description="Visit calendar, matching and reminders." />}
        {active === "Payments" && <SimplePage title="Payments" description="Invoices, payment links and overdue accounts." />}
        {active === "Issues" && <SimplePage title="Issues" description="Complaints and tickets requiring coordinator attention." />}
        {active === "Campaigns" && <SimplePage title="Campaigns" description="Audience planning and AskEva broadcast cost checks." />}
        {active === "Insights" && <Insights />}
        {active === "Agent" && <Agent />}
        {active === "Settings" && <AskEvaSettings />}
      </main>
    </div>
  );
}

function AccountHealth() {
  return (
    <section className="account-health">
      <span><i className="live-dot"></i>AskEva <strong>Live</strong></span>
      <span>Quality <strong className="green">GREEN</strong></span>
      <span>Tier <strong>0</strong></span>
      <span>Today <strong>0/250</strong></span>
      <span>Wallet <strong className="warning">₹9 LOW</strong></span>
    </section>
  );
}

function Today() {
  return (
    <div className="content">
      <AccountHealth />
      <div className="dashboard-grid">
        <section className="panel approvals">
          <PanelHead title="Needs your approval" badge="5" action="Approve safe" />
          <ApprovalItem title="Reply to Mrs. Rao" meta="Quote · High value" />
          <ApprovalItem title="Visit reminder" meta="4 visits tomorrow" />
          <ApprovalItem title="Payment chase" meta="2 overdue accounts" />
          <button className="text-button">Review all approvals →</button>
        </section>
        <section className="panel visits">
          <PanelHead title="Today's visits" badge="12" action="View schedule" />
          <Visit time="09:00" nurse="Priya" patient="Mr. Kumar" status="checked" />
          <Visit time="11:00" nurse="Anil" patient="Mrs. Devi" status="late" />
          <Visit time="14:00" nurse="Unassigned" patient="New case" status="match" />
        </section>
        <section className="panel alerts">
          <PanelHead title="Alerts" />
          <Alert tone="red" title="3 enquiries unanswered" detail="Older than 2 hours" />
          <Alert tone="amber" title="Complaint: late nurse" detail="Second occurrence" />
          <Alert tone="amber" title="Wallet may not cover campaign" detail="₹9 remaining" />
        </section>
        <section className="panel week">
          <PanelHead title="This week" action="View insights" />
          <div className="funnel"><span>Enquiries <strong>18</strong></span><b>→</b><span>Assessments <strong>7</strong></span><b>→</b><span>Signed <strong>3</strong></span></div>
          <div className="week-metrics"><div><strong>₹1.2L</strong><span>Collected</span></div><div><strong>₹38k</strong><span>Overdue</span></div><div><strong>6 min</strong><span>Avg. first reply</span></div></div>
        </section>
      </div>
    </div>
  );
}

function PanelHead({title,badge,action}) {
  return <div className="panel-head"><h2>{title}{badge && <span className="count">{badge}</span>}</h2>{action && <button className="text-button">{action}</button>}</div>;
}
function ApprovalItem({title,meta}) { return <div className="approval-item"><div><strong>{title}</strong><span>{meta}</span></div><div className="row-actions"><button className="approve">Approve</button><button>Review</button></div></div>; }
function Visit({time,nurse,patient,status}) { return <div className="visit"><time>{time}</time><div><strong>{nurse}</strong><span>→ {patient}</span></div><b className={"visit-status "+status}>{status === "checked" ? "✓ checked":status === "late"?"⚠ late":"✦ match"}</b></div>; }
function Alert({tone,title,detail}) { return <div className="alert"><i className={tone}></i><div><strong>{title}</strong><span>{detail}</span></div></div>; }

function Inbox() {
  const [messages,setMessages]=React.useState([]);
  const [selected,setSelected]=React.useState(null);
  React.useEffect(() => {
    let active=true;
    const load=()=>fetch("/api/askeva/messages").then(r=>r.ok?r.json():{messages:[]}).then(p=>{if(active)setMessages(p.messages||[])}).catch(()=>{});
    load(); const timer=setInterval(load,5000); return()=>{active=false;clearInterval(timer)};
  },[]);
  const chats = messages.length ? messages : [
    {provider_id:"demo1",name:"Mrs. Rao",phone:"+91 98…",text:"Night nurse for my father?",received_at:"Just now",direction:"inbound"},
    {provider_id:"demo2",name:"Mr. Iyer",phone:"+91 99…",text:"Need post-op care",received_at:"18 min",direction:"inbound"}
  ];
  const current=selected || chats[0];
  return (
    <div className="inbox-layout">
      <aside className="chat-list">
        <div className="list-head"><h2>Chats</h2><button>＋</button></div>
        <div className="filters"><button className="active">All</button><button>Urgent</button><button>New</button></div>
        {chats.map(chat=><button key={chat.provider_id} className={"chat-row "+(current.provider_id===chat.provider_id?"active":"")} onClick={()=>setSelected(chat)}>
          <span className="chat-avatar">{(chat.name||chat.phone||"?").charAt(0)}</span>
          <span><strong>{chat.name||chat.phone||"Unknown"}</strong><small>{chat.text||"[message]"}</small></span>
          <time>{chat.received_at||"now"}</time>
        </button>)}
      </aside>
      <section className="conversation">
        <header><div><h2>{current.name||current.phone||"Unknown contact"}</h2><p>{current.phone||""}</p></div><button>•••</button></header>
        <div className="ai-summary"><strong>AI summary</strong><p>{current.text ? "Care enquiry received: "+current.text : "No live AskEva message received yet."}</p><span>Intent: Booking</span><span>Mood: Anxious</span></div>
        <div className="messages"><div className="bubble inbound">{current.text||"Waiting for AskEva webhook messages."}</div></div>
        <div className="suggested"><div><strong>Suggested reply</strong><small>Approval required</small></div><p>Thank you for contacting us. Could you share the patient’s location and preferred start date?</p><div><button className="primary">Approve & send</button><button>Edit</button><button>Reject</button></div></div>
      </section>
      <aside className="linked">
        <h2>Linked case</h2><div className="case-card"><strong>{current.name||"Unknown family"}</strong><p>Care need from conversation</p><dl><dt>Stage</dt><dd>Needs assessment</dd><dt>24h window</dt><dd>19h left</dd></dl></div>
        <button className="primary wide">Create visit</button><button className="wide">Open case</button>
      </aside>
    </div>
  );
}

function EnquiryPipeline() {
  return <div className="content"><section className="page-heading"><div><h2>Enquiries</h2><p>From first AskEva message to signed care.</p></div><button className="primary">New enquiry</button></section><div className="pipeline">{enquiries.map(col=><section key={col.stage} className="pipeline-column"><header><h3>{col.stage}</h3><span>{col.count}</span></header>{col.names.map((n,i)=><article key={i}><strong>{n}</strong><p>{i%2?"Follow-up due":"Needs coordinator review"}</p></article>)}</section>)}</div></div>;
}

function SimplePage({title,description}) {
  return <div className="content"><section className="page-heading"><div><h2>{title}</h2><p>{description}</p></div></section><section className="empty-state"><div>＋</div><h3>{title} workspace</h3><p>This screen is ready for CareFlow operational records. No live source is connected for this module yet.</p></section></div>;
}

function Insights() {
  return <div className="content"><section className="page-heading"><div><h2>Insights</h2><p>Ask CareFlow questions across chats, cases, visits and payments.</p></div></section><section className="ask-panel"><h3>Ask CareFlow</h3><div><input placeholder="What changed in demand this week?" /><button className="primary">Ask</button></div><p>AskEva and CareFlow source data must be connected before answers are reliable.</p></section></div>;
}

function Agent() {
  const actions=[["Triage: Mrs. Rao","Draft reply","Awaiting approval"],["Follow-up: Mr. Iyer","Draft reminder","Awaiting approval"],["Issue: nurse late","Open priority issue","Internal"]];
  return <div className="content"><section className="page-heading"><div><h2>Agent</h2><p>Proposed actions, approval rules and audit activity.</p></div></section><section className="panel"><PanelHead title="Action queue" /><table className="agent-table"><tbody>{actions.map((a,i)=><tr key={i}><td>{a[0]}</td><td>{a[1]}</td><td><span className="status-chip">{a[2]}</span></td><td><button>Review</button></td></tr>)}</tbody></table></section></div>;
}

function AskEvaSettings() {
  const [status,setStatus]=React.useState(null);
  React.useEffect(()=>{fetch("/api/askeva/status").then(r=>r.json()).then(setStatus).catch(()=>setStatus(null))},[]);
  return <div className="content"><section className="page-heading"><div><h2>Settings → WhatsApp (AskEva)</h2><p>Connection, webhook health and template mapping.</p></div></section>
    <div className="settings-grid"><section className="panel settings-card"><h3>AskEva connection</h3><dl><dt>Status</dt><dd>{status?.status || "Unknown"}</dd><dt>Provider</dt><dd>AskEva only</dd><dt>Webhook secret</dt><dd>{status?.webhook_secret_configured?"Configured":"Not configured"}</dd></dl></section>
    <section className="panel settings-card"><h3>Webhook health</h3><dl><dt>Messages endpoint</dt><dd>/api/askeva/webhook</dd><dt>Last event</dt><dd>Check AskEva test delivery</dd><dt>Replay</dt><dd><button disabled>Replay raw events</button></dd></dl></section>
    <section className="panel settings-card wide"><h3>AskEva setup</h3><ol><li>Use one permanent HTTPS public URL.</li><li>Configure webhook message and report endpoints with AskEva support.</li><li>Store the API token only in environment configuration.</li><li>Capture real payload samples before building the normaliser.</li></ol></section></div></div>;
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
