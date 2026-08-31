import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {extname,join} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('.',import.meta.url));
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8'};

createServer(async(req,res)=>{
  const pathname=new URL(req.url,'http://localhost').pathname;
  const relativePath=pathname==='/'?'public/workspace.html':`public${pathname}`;
  if(relativePath.includes('..'))return res.writeHead(400).end('Bad request');
  try{
    const body=await readFile(join(root,relativePath));
    res.writeHead(200,{'Content-Type':types[extname(relativePath)]||'application/octet-stream','Cache-Control':'no-store'});
    res.end(body);
  }catch(error){
    if(!res.headersSent)res.writeHead(404,{'Content-Type':'text/plain; charset=utf-8'});
    res.end('Not found');
  }
}).listen(process.env.PORT||8080,()=>console.log(`EqualizeED listening on :${process.env.PORT||8080}`));
