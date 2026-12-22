const $=id=>document.getElementById(id);
const notes={
 'bench.py':'The command line chooses a board, locates KiCad and writes HTML and JSON. The exit code lets another program decide whether to continue.',
 'demo.py':'Three controlled changes are made on temporary Atlas copies. Each copy tests a different reason a board can fail.',
 'test_suite.py':'Regression tests check the checker itself. Each one has an expected result, including cases where a test must refuse to pass.',
 'vel/core.py':'Combines project requirements, KiCad findings and model output into one report.',
 'vel/kicad.py':'Keeps layout and schematic checks separate from the logical simulator. This is where a missing physical track becomes visible.',
 'vel/logic.py':'Drives specific experiments, including a UART link and two SPI transactions with uninterrupted device state.',
 'vel/report.py':'Renders the collected evidence into a portable HTML report.',
 'vjtag/runner.py':'Builds scan tests from a profile and returns measured values, errors and vectors.',
 'vjtag/models.py':'Models ideal digital wiring, injected faults and a limited W5500 peripheral.',
 'vjtag/tap.py':'Advances the virtual scan controller one clock at a time. It shifts data through boundary cells and commits new pin levels.',
 'vjtag/importer.py':'Reads logical pad assignments from KiCad or XML. Physical copper is outside the parser’s scope.',
 'vjtag/formats.py':'Converts the supported subset of BSDL descriptions and SVF vectors into executable operations.',
 verify:'The coordinator reads the board plan, runs independent checks, and preserves the evidence. A failure wins over uncertainty. A missing required check prevents a clean pass.',
 inventory:'Compares the parts list with PCB references, values and footprints. It treats unconnected mechanical holes separately so they do not look like missing components.',
 parts:'Collects footprint references and values. It flags blank or duplicate identifiers before matching against the parts list.',
 inspect:'Runs KiCad on a temporary project copy. It separates design-rule errors, unconnected copper and schematic discrepancies, keeping warnings and ignored rules visible.',
 serial:'Builds a stream of bits and samples them at the receiving clock’s midpoint. A clock mismatch can change the decoded bytes even when the wires are correct.',
 two_frames:'Repeats the version read without releasing EXTEST. This preserves device state so a stuck chip-select signal can spoil the second transaction.',
 campaign:'Runs one injected fault at a time and records the failures that escaped detection.',
 link_test:'Assigns a distinctive sequence of highs and lows to each wire. Reading the remote ends reveals swaps and stuck signals.',
 version_test:'Uses boundary cells to send an SPI register request, then assembles the returned MISO bits into a byte.',
 run:'Checks JTAG access, selects the appropriate scan experiment and collects failures and clock counts.',
 read_spec:'Binds the expected device descriptions to the pad assignments on the board being tested.',
 update:'The W5500 model counts clock edges and recognizes one SPI header. It supplies the version byte only for the modeled read.',
 drives:'Returns the boundary outputs actively driven under EXTEST.',
 resolve:'Combines drivers on a net, applies stuck faults and reports contention. Undriven pins use the configured pull or zero.',
 settle:'Resolves host outputs, allows peripherals to respond, then samples the combined pin levels.',
 scan:'Enters the chosen shift state, clocks bits through the chain and updates the register. The operation is also logged as an SVF command.',
 tick:'Advances one clock. Each tap shifts its bit into the next device, with capture and update governed by the current controller state.',
 reset:'Restores the scan controller or device to its starting state.',
 select:'Packs the instruction bits for all taps, then shifts them through the instruction register.',
 cells:'Orders the boundary cells the way they appear at the serial output.',
 bsdl:'Reads instructions, identity and boundary cells from a restricted device description.',
 replay:'Executes a sequence of scan vectors and compares only the bits selected by each mask.',
 load:'Extracts the net name attached to each reference and pad. Conflicting assignments are rejected.',
 parse:'Turns nested KiCad expressions into lists that the importer can walk.',
 children:'Finds direct child expressions with the requested KiCad keyword.',
 main:'Translates command-line choices into a verification run and saves results.',
 find_cli:'Locates the KiCad command line on the current computer.',
 cases:'Creates the wrong-value, copper-break and UART timing experiments in disposable project copies.',
 page:'Builds the HTML review page with expandable evidence for every check.',
 badge:'Labels a verdict so readers can see the status at a glance.',
 detail:'Escapes diagnostic data and displays it inside an expandable report row.',
 test_copper_break:'Removes a real MISO segment and confirms that the logical net map stays unchanged while KiCad fails continuity.',
 test_uart_mismatch:'Halves the receiving baud rate and checks that the pin assignments still pass while the transmitted message fails.',
 test_wrong_value_even_if_bom_agrees:'Confirms that a matching parts list and board can still disagree with an independently maintained requirement.'
};
const start='fn:vel/core.py::verify';
let data, byId, current;
function button(n,tag,cls=''){
 const b=document.createElement('button');b.className=cls;
 b.textContent=n.kind==='file'?n.filePath:n.id.split('::').pop().replace('pkg:','');
 if(tag){const s=document.createElement('small');s.textContent=tag;b.append(s)}
 b.onclick=()=>go(n.id);return b;
}
function go(id){
 if(id===current)render(id);else location.hash=id;
}
function list(){
 const q=$('search').value.toLowerCase(),area=$('list');area.replaceChildren();
 for(const f of data.nodes.filter(n=>n.kind==='file')){
  const group=data.nodes.filter(n=>n.filePath===f.filePath);
  const matches=group.filter(n=>n.id.toLowerCase().includes(q));
  if(!matches.length)continue;
  for(const n of [f,...matches.filter(n=>n!==f)]){
   const b=button(n,'',(n===f?'file ':'')+(n.id===current?'sel':''));
   if(n!==f)b.style.paddingLeft='19px';
   area.append(b);
  }
 }
}
function lines(){
 const area=$('graph'),focus=area.querySelector('.focus'),svg=area.querySelector('svg');
 if(!focus||!svg)return;
 const w=area.clientWidth,h=area.scrollHeight;
 svg.setAttribute('width',w);svg.setAttribute('height',h);svg.style.height=h+'px';
 svg.innerHTML='<defs><marker id="arrow" markerWidth="6" markerHeight="6" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#73b5a0"/></marker></defs>';
 function edge(a,b){
  const x=a.offsetLeft+a.offsetWidth,y=a.offsetTop+a.offsetHeight/2,u=b.offsetLeft,v=b.offsetTop+b.offsetHeight/2,m=(x+u)/2;
  const p=document.createElementNS(svg.namespaceURI,'path');
  p.setAttribute('d','M'+x+' '+y+' C'+m+' '+y+' '+m+' '+v+' '+u+' '+v);
  p.setAttribute('stroke','#73b5a0');p.setAttribute('fill','none');p.setAttribute('marker-end','url(#arrow)');svg.append(p);
 }
 area.querySelectorAll('.left').forEach(b=>edge(b,focus));area.querySelectorAll('.right').forEach(b=>edge(focus,b));
}
function render(id){
 const n=byId.get(id)||byId.get(start);current=n.id;list();
 $('circuit').value='';$('up').disabled=!n.parentId;$('up').onclick=()=>go(n.parentId);
 const g=$('graph');g.replaceChildren();g.scrollTop=0;
 const file=n.kind==='file',folder=['workspace','package'].includes(n.kind);
 const box=$('explain');box.replaceChildren();
 const title=document.createElement('h2');title.textContent=n.qualifiedName||n.name;
 const desc=document.createElement('p');
 desc.textContent=(file?notes[n.filePath]:notes[n.name])||n.docstring||(
  n.name.startsWith('test_')?'Regression test for '+n.name.slice(5).replaceAll('_',' ')+'. Open the source to inspect its assertions.':
  notes[n.filePath]||'Select a child to explore the implementation and its dependencies.');
 box.append(title,desc);
 if(folder){
  $('heading').textContent='Select a file';
  const group=document.createElement('div');group.className='group';
  for(const f of data.nodes.filter(x=>x.kind==='file'&&(n.kind==='workspace'||x.parentId===n.id)))group.append(button(f,f.metrics.loc+' lines'));
  g.append(group);
 }else{
  const input=new Map(),output=new Map();
  const lift=k=>file?'file:'+byId.get(k).filePath:k;
  for(const e of data.edges){
    const a=lift(e.source),b=lift(e.target);
    if(a===b||!byId.has(a)||!byId.has(b))continue;
    if(b===n.id)input.set(a,e.kind);
    if(a===n.id)output.set(b,e.kind);
  }
  $('heading').textContent=input.size+' incoming → selected → '+output.size+' outgoing';
  for(const [side,entries] of [['left',input],['focus',new Map([[n.id,n.kind]])],['right',output]]){
   const col=document.createElement('div');
   for(const [k,tag] of entries)col.append(button(byId.get(k),tag,side));
   if(!entries.size)col.textContent='—';
   g.append(col);
  }
  g.append(document.createElementNS('http://www.w3.org/2000/svg','svg'));requestAnimationFrame(lines);
 }
 const links=document.createElement('div');links.className='links';
 for(const k of n.childrenIds||[])links.append(button(byId.get(k)));
 box.append(links);
 if(n.filePath&&n.span){
  const a=document.createElement('a');a.textContent=n.filePath+' · lines '+n.span.startLine+'–'+n.span.endLine+' ↗';
  a.href='https://github.com/CorelliaLab/vel/blob/main/'+n.filePath+'#L'+n.span.startLine+'-L'+n.span.endLine;
  const det=document.createElement('details');det.innerHTML='<summary>Read source here</summary><pre></pre>';
  det.querySelector('pre').textContent=data.sources[n.filePath].split('\n').slice(n.span.startLine-1,n.span.endLine).join('\n');
  box.append(a,det);
 }
}
fetch('vel.xray.json').then(r=>r.json()).then(d=>{
 data=d;byId=new Map(d.nodes.map(n=>[n.id,n]));
 const m=d.meta.stats;
 $('stats').textContent=m.files+' Python files · '+m.nodes+' nodes · '+m.edges+' relationships · '+m.circuits+' circuits. Choose a block to see its neighbors, explanation and source.';
 $('search').oninput=list;
 $('files').onclick=()=>go(d.rootId);$('start').onclick=()=>go(start);
 $('circuit').add(new Option('Explore a circuit…',''));
 d.circuits.forEach((c,i)=>$('circuit').add(new Option(c.name,String(i))));
 $('circuit').onchange=()=>{
   if(!$('circuit').value){render(current);return}
   const c=d.circuits[Number($('circuit').value)];
   $('heading').textContent=c.name+' / reading order';$('graph').innerHTML='<div class="group"></div>';
   c.readingOrderIds.forEach((id,i)=>$('graph').firstChild.append(button(byId.get(id),String(i+1))));
   $('explain').innerHTML='<h2>Follow the circuit</h2><p>Read from supporting functions toward the entry point. Select a step to inspect its direct connections.</p>';
   $('up').disabled=false;$('up').onclick=()=>render(current);
 };
 const refresh=()=>render(decodeURIComponent(location.hash.slice(1)));
 window.addEventListener('hashchange',refresh);window.addEventListener('resize',lines);refresh();
}).catch(e=>{$('stats').textContent='Could not load the graph. Serve docs over HTTP. '+e.message});
