const $=id=>document.getElementById(id);
const names=['atlas','parts','copper','uart','orbit'];
const labels=['Healthy Atlas','01 · Resistors','02 · Copper','03 · UART','Orbit 144'];
const explanations=[
 'All configured checks passed. The two-read sequence exposed a stuck chip-select line missed by a single read. Three injected faults still escaped.',
 'Both CC resistors changed from 5.1 kΩ to 6.8 kΩ in the schematic, board and BOM. Those files agree with one another. The separately specified values catch the mistake.',
 'One MISO track segment was removed. Its endpoints still carry the same net name, so the ideal SPI model passes. KiCad finds a gap in the copper and the board fails.',
 'The transmitter stayed at 115,200 baud. A receiver at 57,600 baud sampled the wrong bits despite correct wiring. Try both speeds in the live sandbox.',
 'Two virtual fixtures drove complementary patterns across 144 paths. All paths matched. The board is a passive breakout, so application behavior remains unverified.'
];
const targets=['vel/core.py::verify','vel/core.py::verify','vel/kicad.py::inspect','vel/logic.py::serial','vjtag/runner.py::link_test'];
let reports;
function draw(){
 const i=Math.max(0,names.indexOf(location.hash.slice(1))), r=reports[i];
 $('cases').innerHTML=names.map((n,j)=>'<a class="btn '+(i===j?'active':'')+'" href="#'+n+'">'+labels[j]+'</a>').join('');
 $('result').innerHTML='<div class="panel"><div class="row"><h2>'+r.name+'</h2><b class="'+r.status+'">'+r.status+'</b></div><p>'+explanations[i]+'</p><div class="links"><a href="../xray/#fn:'+targets[i]+'">Trace the implementation →</a><a href="'+(i===0?'atlas':i===4?'orbit':'defects')+'.json">Report JSON ↗</a></div></div><div class="grid"></div>';
 const grid=$('result').querySelector('.grid');
 ['Design basics','Connectivity','Behavior'].forEach((name,j)=>{
  const box=document.createElement('section');box.className='panel';
  box.innerHTML='<small>0'+(j+1)+'</small><h2>'+name+'</h2>';
  for(const test of r.checks.filter(t=>t.layer===j+1)){
    const el=document.createElement('details');
    el.open=test.status==='FAIL';
    el.innerHTML='<summary><span class="'+test.status+'">'+test.status+'</span>'+test.name+'</summary><pre></pre>';
    el.querySelector('pre').textContent=JSON.stringify(test.evidence,null,2);box.append(el);
  } grid.append(box);
 });
 $('baud').value=i===3?'57600':'115200';wave();
}
function wave(){
 const ratio=115200/Number($('baud').value), val=Number($('value').value);
 const bits=[0,...Array.from({length:8},(_,i)=>(val>>i)&1),1];
 const at=t=>bits[Math.floor(t)]??1;
 const dx=910/Math.max(10,ratio*10),x=t=>20+t*dx,y=b=>b?35:103;
 let path='M0 35',captured=0,dots='';
 for(let i=0;i<10;i++)path+=' H'+x(i)+' V'+y(bits[i]);
 for(let j=0;j<8;j++){
   const t=(j+1.5)*ratio,bit=at(t);
   captured|=bit<<j;
   dots+='<circle cx="'+x(t)+'" cy="'+y(bit)+'" r="7" fill="'+(bit===bits[j+1]?'#83f2bd':'#ff977c')+'"/>';
 }
 const frame=at(9.5*ratio),ok=frame&&captured===val;
 $('scope').innerHTML='<svg viewBox="0 0 950 140" role="img" aria-label="UART samples"><path d="'+path+' H950" fill="none" stroke="#8ebad6" stroke-width="3"/>'+dots+'</svg><h3 class="'+(ok?'PASS':'FAIL')+'">Captured 0x'+captured.toString(16).toUpperCase().padStart(2,'0')+' · '+(!frame?'Stop bit low':ok?'Byte matches':'Byte mismatch')+'</h3>';
}
$('value').onchange=$('baud').onchange=wave;
$('fix').onclick=()=>{$('baud').value='115200';wave()};wave();
Promise.all(['atlas','defects','orbit'].map(n=>fetch(n+'.json').then(r=>r.json()))).then(([a,d,o])=>{
 reports=[a,...d,o];draw();window.addEventListener('hashchange',draw);
}).catch(()=>{$('result').textContent='Cannot load reports. Serve docs over HTTP or open the saved baseline reports.'});
