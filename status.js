'use strict';
(async()=>{
  const validCount=x=>Number.isSafeInteger(x)&&x>=0;
  const fallback=(text)=>{
    for(let i=1;i<=3;i++){
      const el=document.querySelector('[data-state="'+i+'"]');
      el.textContent='Status unavailable';delete el.dataset.health;
      document.querySelector('[data-count="'+i+'"]').textContent='Servers: —';
    }
    document.getElementById('unique-servers').textContent='Unique servers: —';
    document.getElementById('status-updated').textContent=text;
  };
  try{
    const r=await fetch('./status.json',{cache:'no-store'});
    if(!r.ok)throw Error();
    const d=await r.json();
    if(!d.updated_at){fallback('Status publisher not yet connected.');return;}
    const t=Date.parse(d.updated_at);
    if(!Number.isFinite(t)||t>Date.now()+300000||Date.now()-t>45*60000){
      fallback('Last report is stale. Current status is unknown.');return;
    }
    if(d.schema!==1||!Array.isArray(d.bots)||d.bots.length!==3)throw Error();
    for(let i=1;i<=3;i++){
      const records=d.bots.filter(b=>b.instance===i);
      if(records.length!==1)throw Error();
      const b=records[0];
      if(!['online','offline','starting','unknown'].includes(b.state))throw Error();
      if(b.servers!==null&&!validCount(b.servers))throw Error();
      if(b.state!=='online'&&b.servers!==null)throw Error();
      const el=document.querySelector('[data-state="'+i+'"]');
      el.textContent={online:'Online',offline:'Offline',starting:'Starting',unknown:'Unknown'}[b.state];
      el.dataset.health=b.state;
      document.querySelector('[data-count="'+i+'"]').textContent='Servers: '+(b.servers===null?'—':b.servers.toLocaleString());
    }
    const sum=d.bots.reduce((n,b)=>n+(b.servers||0),0);
    if(d.unique_servers!==null&&(!validCount(d.unique_servers)||d.unique_servers>sum||d.unique_servers<Math.max(...d.bots.map(b=>b.servers||0))||d.bots.some(b=>b.state!=='online')))throw Error();
    document.getElementById('unique-servers').textContent='Unique servers: '+(d.unique_servers===null?'—':d.unique_servers.toLocaleString());
    document.getElementById('status-updated').textContent='Updated '+new Date(t).toLocaleString()+' (periodic report)';
  }catch{fallback('Status unavailable.');}
})();
