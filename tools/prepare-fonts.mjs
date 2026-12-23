// Run with the viewer root and the directory containing @fontsource.
import {readFileSync,writeFileSync} from 'node:fs';
const [, , web, fontModules] = process.argv;
let css='', notices=readFileSync(web+'/../LICENSE','utf8');
for (const lib of ['react','react-dom','scheduler','lucide-react','elkjs']){
  notices+='\n\n'+lib+'\n'+readFileSync(web+'/node_modules/'+lib+'/LICENSE'+(lib==='elkjs'?'.md':''),'utf8');
}
for (const type of ['mono','sans']){
  const family='IBM Plex '+(type==='mono'?'Mono':'Sans'),dir=fontModules+'/@fontsource/ibm-plex-'+type;
  notices+='\n\n'+family+'\n'+readFileSync(dir+'/LICENSE','utf8');
  for (const weight of (type==='mono'?[400,500,600]:[400,500,600,700])){
    const bytes=readFileSync(dir+'/files/ibm-plex-'+type+'-latin-'+weight+'-normal.woff2');
    css+="@font-face{font-family:'"+family+"';font-style:normal;font-weight:"+weight+";font-display:swap;src:url(data:font/woff2;base64,"+bytes.toString('base64')+") format('woff2')}\n";
  }
}
writeFileSync(web+'/public/plex.css',css);
writeFileSync(web+'/public/NOTICES.txt',notices);
